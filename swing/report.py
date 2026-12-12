"""Write the watchlist to Excel and optionally email it."""
import os
import smtplib
from email.message import EmailMessage
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

COLOURS = {"BUY": "C6EFCE", "SELL": "FFC7CE"}


def write_excel(path, sheets):
    book = Workbook()
    book.remove(book.active)
    for name, rows in sheets.items():
        sheet = book.create_sheet(name)
        if not rows:
            sheet.append(["Nothing to show"])
            continue
        sheet.append(list(rows[0]))
        for cell in sheet[1]:
            cell.font = Font(bold=True)
        for row in rows:
            sheet.append(list(row.values()))
            colour = COLOURS.get(row.get("action"))
            if colour:
                for cell in sheet[sheet.max_row]:
                    cell.fill = PatternFill("solid", fgColor=colour)
        for column in sheet.columns:
            sheet.column_dimensions[column[0].column_letter].width = 16
        sheet.freeze_panes = "A2"
    book.save(path)


def send_email(path, text):
    """Uses SMTP_USER and SMTP_APP_PASSWORD from the environment."""
    user = os.environ["SMTP_USER"]
    message = EmailMessage()
    message["Subject"] = "Swing watchlist"
    message["From"] = user
    message["To"] = os.environ.get("MAIL_TO", user)
    message.set_content(text)
    message.add_attachment(
        Path(path).read_bytes(), maintype="application",
        subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=Path(path).name)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(user, os.environ["SMTP_APP_PASSWORD"])
        server.send_message(message)
