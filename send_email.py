import smtplib
from email.message import EmailMessage
import os

EMAIL_HOST = "smtp.gmail.com"
EMAIL_PORT = 587
EMAIL_HOST_USER = "mohib4125@gmail.com"
EMAIL_HOST_PASSWORD = "xyyu oyoy ohto kkhd"  # Not your main Gmail password!
# EMAIL_RECEIVER = "furrukhbashir@yahoo.com"
EMAIL_RECEIVERS = ["iescoami3328@gmail.com", "furrukhbashir@yahoo.com"]
def send_email_with_attachment(subject, body, to_emails, file_path):
    from_email = EMAIL_HOST_USER

    if not os.path.exists(file_path):
        print(f"❌ Attachment file not found: {file_path}")
        return

    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = from_email
    # Accept both a single email or a list of emails
    if isinstance(to_emails, list):
        msg['To'] = ', '.join(to_emails)
    else:
        msg['To'] = to_emails
    msg.set_content(body)

    # Attach the file
    with open(file_path, 'rb') as f:
        file_data = f.read()
        file_name = os.path.basename(file_path)
    msg.add_attachment(file_data, maintype='application', subtype='octet-stream', filename=file_name)

    try:
        with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT) as smtp:
            smtp.starttls()
            smtp.login(EMAIL_HOST_USER, EMAIL_HOST_PASSWORD)
            smtp.send_message(msg)
        print(f"✅ Email sent to {msg['To']} with attachment {file_name}")
    except Exception as e:
        print(f"❌ Failed to send email: {e}")

# Send email
from datetime import datetime
timestamp = "2025060506"
subject = f"IESCO Weather Data - {timestamp}"
body = f"Attached is the IESCO processed weather data for timestamp: {timestamp}"

# Define the path to the attachment file
iesco_file_path = os.path.join("data", "IESCO_Data", "20250605", f"{timestamp}.csv")  # Update this path as needed

# send_email_with_attachment(subject, body, EMAIL_RECEIVERS, iesco_file_path)
