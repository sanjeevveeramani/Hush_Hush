import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import time

MAILTRAP_HOST = "sandbox.smtp.mailtrap.io"
MAILTRAP_PORT = 2525
MAILTRAP_USERNAME = ""   # replace with your Mailtrap username
MAILTRAP_PASSWORD = ""   # replace with your Mailtrap password

sender_email = "hushhush.recruiters@example.com"

candidates = [
    {"name": "adamwiggins", "email": "datamain1234@gmail.com", "repos": 30},
    {"name": "bkeepers", "email": "subinshrestha4568@gmail.com", "repos": 30},
    {"name": "ryanb", "email": "ryanb381@yahoo.com", "repos": 30},
    {"name": "rubyist", "email": "rubyist504@yahoo.com", "repos": 30},
    {"name": "mtodd", "email": "mtodd680@yahoo.com", "repos": 30},
]

# Connect to Mailtrap
server = smtplib.SMTP(MAILTRAP_HOST, MAILTRAP_PORT)
server.starttls()
server.login(MAILTRAP_USERNAME, MAILTRAP_PASSWORD)

# Send personalized emails
for candidate in candidates:
    receiver_email = candidate["email"]
    username = candidate["name"]
    repo_count = candidate["repos"]

    msg = MIMEMultipart()
    msg["From"] = "Hush Hush Recruiters <hushhush.recruiters@example.com>"
    msg["To"] = receiver_email
    msg["Subject"] = "Hush Hush Recruiters: Your profile has been shortlisted for a Data Analyst role 🎉"

    body = f"""
Dear {username},

We are reaching out from **Hush Hush Recruiters**, a team dedicated to discovering outstanding talent for exciting career opportunities. 

After reviewing your GitHub profile, we were highly impressed by your contributions and the {repo_count} repositories you maintain. Your work reflects the skills and passion we are looking for in a **Data Analyst**.

We are delighted to inform you that you have been **shortlisted for the next stage of our recruitment process**. 

Our team will be sharing further details regarding the next steps shortly. Meanwhile, please feel free to reach out if you have any questions.

We look forward to the possibility of working together.  

Warm regards,  
**The Hush Hush Recruiters Team**
"""

    msg.attach(MIMEText(body, "plain"))

    try:
        server.sendmail(sender_email, receiver_email, msg.as_string())
        print(f"Email sent to {username} ({receiver_email})")
    except Exception as e:
        print(f"Failed to send email to {username}: {e}")

    time.sleep(12)

server.quit()


