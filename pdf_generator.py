import os
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML
import db

env = Environment(loader=FileSystemLoader("templates"))

def generate_weekly_pdf(start_date: str, size: str = "yacho", orientation: str = "portrait", layout: str = "split") -> str:
    days, week_memo, end_short = db.get_week_data(start_date)
    start_short = start_date[5:].replace("-", "/")
    title = f"週間予定 {start_date[:4]}/{start_short}〜{end_short}"

    template_name = f"weekly_{layout}.html"
    template = env.get_template(template_name)

    html_content = template.render(
        title=title,
        days=days,
        week_memo=week_memo,
        size=size,
        orientation=orientation
    )

    os.makedirs("output", exist_ok=True)
    pdf_path = f"output/weekly_{start_date}_{size}_{orientation}_{layout}.pdf"
    HTML(string=html_content, base_url="templates").write_pdf(pdf_path)
    return pdf_path
