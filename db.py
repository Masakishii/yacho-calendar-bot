import sqlite3
from datetime import datetime, timedelta

DB_NAME = "schedules.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # 予定テーブル
    c.execute('''
        CREATE TABLE IF NOT EXISTS schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            channel_id INTEGER NOT NULL,
            target_date TEXT NOT NULL,
            remind_time TEXT,
            site_name TEXT NOT NULL,
            detail TEXT DEFAULT '',
            is_notified INTEGER DEFAULT 0
        )
    ''')
    # 週メモテーブル
    c.execute('''
        CREATE TABLE IF NOT EXISTS weekly_memos (
            week_start TEXT PRIMARY KEY,
            memo TEXT DEFAULT ''
        )
    ''')
    conn.commit()
    conn.close()

def add_schedule(user_id: int, channel_id: int, target_date: str, site_name: str, detail: str = "", remind_time: str = None):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute(
        "INSERT INTO schedules (user_id, channel_id, target_date, remind_time, site_name, detail) VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, channel_id, target_date, remind_time, site_name, detail)
    )
    conn.commit()
    conn.close()

def get_week_data(start_date_str: str):
    start_dt = datetime.strptime(start_date_str, "%Y-%m-%d")
    end_dt = start_dt + timedelta(days=6)
    end_date_str = end_dt.strftime("%Y-%m-%d")

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute(
        "SELECT target_date, site_name, detail FROM schedules WHERE target_date BETWEEN ? AND ? ORDER BY target_date ASC, id ASC",
        (start_date_str, end_date_str)
    )
    rows = c.fetchall()

    c.execute("SELECT memo FROM weekly_memos WHERE week_start = ?", (start_date_str,))
    memo_row = c.fetchone()
    week_memo = memo_row[0] if memo_row else ""
    conn.close()

    weekdays = ["月", "火", "水", "木", "金", "土", "日"]
    days = []
    for i in range(7):
        cur_dt = start_dt + timedelta(days=i)
        d_str = cur_dt.strftime("%Y-%m-%d")
        items = [r for r in rows if r[0] == d_str]
        days.append({
            "date_short": cur_dt.strftime("%m/%d"),
            "weekday": weekdays[i],
            "is_sat": (i == 5),
            "is_sun": (i == 6),
            "items": items
        })
    return days, week_memo, end_dt.strftime("%m/%d")

def set_week_memo(week_start: str, memo: str):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO weekly_memos (week_start, memo) VALUES (?, ?)", (week_start, memo))
    conn.commit()
    conn.close()
