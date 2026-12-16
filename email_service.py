import os
import smtplib
from email.message import EmailMessage


def send_verification_email(email, code):

    sender = os.environ.get("CAMPUSFLOW_EMAIL")
    password = os.environ.get("CAMPUSFLOW_EMAIL_PASSWORD")

    if not sender or not password:
        raise RuntimeError("Email configuration is missing.")

    message = EmailMessage()

    message["Subject"] = "CampusFlow Email Verification"
    message["From"] = sender
    message["To"] = email

    message.set_content(f"""
Welcome to CampusFlow!

Your verification code is:

{code}

This code expires in 10 minutes.

Thank you for joining CampusFlow!
""")

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(sender, password)
        smtp.send_message(message)