import os
import sqlite3
from datetime import datetime, timezone, timedelta
import discord
from discord import app_commands
from discord.ext import commands, tasks
from dotenv import load_dotenv
import db
import pdf_generator

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
JST = timezone(timedelta(hours=9))

class YachoBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        db.init_db()
        await self.tree.sync()
        self.check_reminders.start()

    async def on_ready(self):
        print(f"✅ {self.user} としてログインしました！")

    @tasks.loop(minutes=1)
    async def check_reminders(self):
        now_str = datetime.now(JST).strftime("%Y-%m-%d %H:%M")
        conn = sqlite3.connect(db.DB_NAME)
        c = conn.cursor()
        c.execute(
            "SELECT id, user_id, channel_id, remind_time, site_name, detail FROM schedules WHERE is_notified = 0 AND remind_time IS NOT NULL AND remind_time <= ?",
            (now_str,)
        )
        rows = c.fetchall()
        for r_id, user_id, channel_id, r_time, site, detail in rows:
            channel = self.get_channel(channel_id)
            if channel:
                msg = f"⏰ <@{user_id}> 予定の時間です！\n**[{r_time}] {site}**"
                if detail:
                    msg += f"\n{detail}"
                await channel.send(msg)
            c.execute("UPDATE schedules SET is_notified = 1 WHERE id = ?", (r_id,))
        conn.commit()
        conn.close()

    @check_reminders.before_loop
    async def before_check(self):
        await self.wait_until_ready()

bot = YachoBot()

@bot.tree.command(name="add", description="予定を登録します")
@app_commands.describe(
    date="日付 (例: 2026-11-23)",
    site="現場名・タイトル",
    detail="作業詳細（任意）",
    remind="通知日時 (例: 2026-11-23 08:00 / 任意)"
)
async def add_cmd(interaction: discord.Interaction, date: str, site: str, detail: str = "", remind: str = None):
    try:
        datetime.strptime(date, "%Y-%m-%d")
        if remind:
            datetime.strptime(remind, "%Y-%m-%d %H:%M")
    except ValueError:
        await interaction.response.send_message("❌ 日付形式を確認してください（日付: `YYYY-MM-DD` / 通知: `YYYY-MM-DD HH:MM`）", ephemeral=True)
        return

    db.add_schedule(interaction.user.id, interaction.channel_id, date, site, detail, remind)
    await interaction.response.send_message(f"✅ 登録完了: **{date}** | {site}\n{detail}")

@bot.tree.command(name="memo", description="週メモを登録・更新します")
@app_commands.describe(week_start="週の開始日(月曜) 例: 2026-11-23", text="メモ内容")
async def memo_cmd(interaction: discord.Interaction, week_start: str, text: str):
    db.set_week_memo(week_start, text)
    await interaction.response.send_message(f"📝 **{week_start}** 週のメモを保存しました。")

@bot.tree.command(name="print", description="野帳・A5用の週間予定PDFを出力します")
@app_commands.describe(
    week_start="週の開始日(月曜) 例: 2026-11-23",
    size="用紙サイズ",
    layout="レイアウト形式"
)
@app_commands.choices(
    size=[
        app_commands.Choice(name="野帳サイズ (91x160mm 見開き)", value="yacho"),
        app_commands.Choice(name="A5サイズ (148x210mm 見開き)", value="a5")
    ],
    layout=[
        app_commands.Choice(name="見開き分割型 (月〜木 / 金〜日＋メモ)", value="split")
    ]
)
async def print_cmd(interaction: discord.Interaction, week_start: str, size: str = "yacho", layout: str = "split"):
    await interaction.response.defer()
    try:
        pdf_path = pdf_generator.generate_weekly_pdf(week_start, size=size, layout=layout)
        await interaction.followup.send(
            content=f"🖨️ **{week_start}** 週のPDF（{size} / {layout}）を生成しました！（A4横・100%原寸で印刷してください）",
            file=discord.File(pdf_path)
        )
    except Exception as e:
        await interaction.followup.send(f"❌ PDF生成エラー: {e}")

if __name__ == "__main__":
    if not TOKEN:
        raise ValueError(".env に DISCORD_TOKEN が設定されていません。")
    bot.run(TOKEN)
