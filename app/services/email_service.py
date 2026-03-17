from typing import Optional

from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType
from pydantic import EmailStr

from app.config import settings
import logging


logger = logging.getLogger(__name__)

conf = ConnectionConfig(
    MAIL_USERNAME=settings.mail_username,
    MAIL_PASSWORD=settings.mail_password,
    MAIL_FROM=settings.mail_from,
    MAIL_PORT=settings.mail_port,
    MAIL_SERVER=settings.mail_server,
    MAIL_FROM_NAME=settings.mail_from_name,
    MAIL_STARTTLS=settings.mail_starttls,
    MAIL_SSL_TLS=settings.mail_ssl_tls,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True,
)


async def send_contact_notification(
    first_name: str,
    last_name: str,
    email: EmailStr,
    phone: Optional[str],
    subject: str,
    budget_range: Optional[str],
    message: str,
    ip_address: Optional[str],
) -> bool:
    """Send notification email to admin when a new contact form is submitted."""
    if not settings.admin_email:
        logger.warning("Admin email is not configured; skipping contact notification.")
        return False

    html_content = f"""<!DOCTYPE html>
<html>
<head>
  <style>
    body {{ font-family: Arial, sans-serif; background: #0f172a;
           color: #e2e8f0; margin: 0; padding: 20px; }}
    .container {{ max-width: 600px; margin: 0 auto;
                 background: #1e293b; border-radius: 12px;
                 overflow: hidden; }}
    .header {{ background: linear-gradient(135deg, #2563eb, #7c3aed);
              padding: 30px; text-align: center; }}
    .header h1 {{ color: white; margin: 0; font-size: 24px; }}
    .header p {{ color: #bfdbfe; margin: 8px 0 0; }}
    .body {{ padding: 30px; }}
    .field {{ margin-bottom: 20px; border-bottom: 1px solid #334155;
             padding-bottom: 16px; }}
    .label {{ color: #94a3b8; font-size: 12px;
              text-transform: uppercase; letter-spacing: 1px;
              margin-bottom: 6px; }}
    .value {{ color: #f1f5f9; font-size: 16px; font-weight: 500; }}
    .message-box {{ background: #0f172a; border-radius: 8px;
                   padding: 16px; color: #cbd5e1; line-height: 1.6;
                   border-left: 4px solid #2563eb; }}
    .badge {{ display: inline-block; padding: 4px 12px;
             border-radius: 20px; font-size: 12px; font-weight: 600; }}
    .badge-blue {{ background: #1d4ed8; color: #bfdbfe; }}
    .badge-green {{ background: #15803d; color: #bbf7d0; }}
    .footer {{ background: #0f172a; padding: 20px 30px;
              text-align: center; color: #475569; font-size: 13px; }}
    .footer a {{ color: #2563eb; text-decoration: none; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>New Contact Message</h1>
      <p>Someone reached out through your portfolio</p>
    </div>
    <div class="body">
      <div class="field">
        <div class="label">From</div>
        <div class="value">{first_name} {last_name}</div>
      </div>
      <div class="field">
        <div class="label">Email</div>
        <div class="value">
          <a href="mailto:{email}" style="color:#60a5fa">{email}</a>
        </div>
      </div>
      <div class="field">
        <div class="label">Phone</div>
        <div class="value">{phone or "Not provided"}</div>
      </div>
      <div class="field">
        <div class="label">Subject</div>
        <div class="value">
          <span class="badge badge-blue">{subject}</span>
        </div>
      </div>
      <div class="field">
        <div class="label">Budget Range</div>
        <div class="value">
          <span class="badge badge-green">
            {budget_range or "Not specified"}
          </span>
        </div>
      </div>
      <div class="field">
        <div class="label">Message</div>
        <div class="message-box">{message}</div>
      </div>
      <div class="field" style="border:none;margin:0;padding:0">
        <div class="label">IP Address</div>
        <div class="value" style="color:#64748b;font-size:13px">
          {ip_address or "Unknown"}
        </div>
      </div>
    </div>
    <div class="footer">
      <p>This message was sent from your portfolio contact form</p>
      <p>
        <a href="mailto:{email}">Reply to {first_name}</a> ·
        <a href="#">View Dashboard</a>
      </p>
    </div>
  </div>
</body>
</html>"""

    message_schema = MessageSchema(
      subject=f"New Contact Form: {subject} — {first_name} {last_name}",
      recipients=[settings.admin_email],
      body=html_content,
      subtype=MessageType.html,
    )

    fast_mail = FastMail(conf)
    try:
        await fast_mail.send_message(message_schema)
        logger.info("Contact notification email sent to admin for %s %s", first_name, last_name)
        return True
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to send contact notification email: %s", exc, exc_info=True)
        return False


async def send_confirmation_email(email: EmailStr, first_name: str) -> bool:
    """Send confirmation email to the person who submitted the contact form."""
    html_content = f"""<!DOCTYPE html>
<html>
<head>
  <style>
    body {{ font-family: Arial, sans-serif; background: #0f172a;
           color: #e2e8f0; margin: 0; padding: 20px; }}
    .container {{ max-width: 600px; margin: 0 auto;
                 background: #1e293b; border-radius: 12px;
                 overflow: hidden; }}
    .header {{ background: linear-gradient(135deg, #2563eb, #7c3aed);
              padding: 30px; text-align: center; }}
    .header h1 {{ color: white; margin: 0; font-size: 24px; }}
    .header p {{ color: #bfdbfe; margin: 8px 0 0; }}
    .body {{ padding: 30px; }}
    .section-title {{ font-size: 14px; font-weight: 600; color: #e5e7eb;
                     text-transform: uppercase; letter-spacing: 1px;
                     margin-bottom: 8px; }}
    .text-muted {{ color: #cbd5e1; font-size: 14px; line-height: 1.7; }}
    .list {{ margin: 12px 0 18px; padding-left: 18px; color: #e2e8f0; }}
    .list li {{ margin-bottom: 6px; }}
    .check {{ color: #4ade80; margin-right: 6px; }}
    .social-row {{ display: flex; justify-content: space-between;
                   flex-wrap: wrap; gap: 8px; margin: 18px 0 6px; }}
    .social-link {{ font-size: 13px; color: #bfdbfe; text-decoration: none;
                   padding: 8px 12px; border-radius: 999px;
                   background: #0f172a; border: 1px solid #1e293b; }}
    .signature {{ margin-top: 24px; display: flex; align-items: center; gap: 14px; }}
    .avatar {{ width: 52px; height: 52px; border-radius: 999px;
               background: linear-gradient(135deg,#2563eb,#7c3aed);
               display: flex; align-items: center; justify-content: center;
               font-weight: 700; font-size: 18px; color: white; }}
    .sig-text-main {{ font-weight: 600; color: #f9fafb; }}
    .sig-text-sub {{ font-size: 13px; color: #cbd5e1; }}
    .footer {{ background: #0f172a; padding: 16px 26px;
              text-align: center; color: #64748b; font-size: 12px; }}
    .footer a {{ color: #2563eb; text-decoration: none; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>Thank you, {first_name}!</h1>
      <p>I have received your message</p>
    </div>
    <div class="body">
      <p class="text-muted">
        Hi {first_name},<br /><br />
        Thank you for reaching out through my portfolio. Your message is important to me
        and I truly appreciate your interest in collaborating or connecting.
      </p>

      <div style="margin-top: 20px;">
        <div class="section-title">What happens next?</div>
        <ul class="list">
          <li><span class="check">✓</span>You'll receive a <strong>personal response</strong> (not an automated reply).</li>
          <li><span class="check">✓</span>I typically respond via email within <strong>24 hours</strong>.</li>
          <li><span class="check">✓</span>If your request is urgent, you can reach me directly via email or LinkedIn.</li>
        </ul>
      </div>

      <div style="margin-top: 16px;">
        <div class="section-title">Connect with me</div>
        <div class="social-row">
          <a href="{settings.frontend_url or '#'}" class="social-link">Portfolio</a>
          <a href="https://github.com/yourusername" class="social-link">GitHub</a>
          <a href="https://www.linkedin.com/in/your-profile" class="social-link">LinkedIn</a>
          <a href="https://youtube.com/@yourchannel" class="social-link">YouTube</a>
        </div>
      </div>

      <div class="signature">
        <div class="avatar">MS</div>
        <div>
          <div class="sig-text-main">Muhammad Summar Usman Nasir</div>
          <div class="sig-text-sub">
            Software Engineer &amp; Educator<br />
            Pakistan 🇵🇰
          </div>
        </div>
      </div>
    </div>
    <div class="footer">
      <p>
        You are receiving this email because you contacted me through my portfolio website.
        If this wasn't you, you can safely ignore this email.
      </p>
    </div>
  </div>
</body>
</html>"""

    message_schema = MessageSchema(
        subject=f"Thank you {first_name}! I received your message",
        recipients=[str(email)],
        body=html_content,
        subtype=MessageType.html,
    )

    fast_mail = FastMail(conf)
    try:
        await fast_mail.send_message(message_schema)
        logger.info("Confirmation email sent to %s", email)
        return True
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to send confirmation email: %s", exc, exc_info=True)
        return False

async def send_suggestion_notification(
    name: str,
    email: EmailStr,
    type: str,
    title: str,
    description: str,
    priority: str,
) -> bool:
    """Send notification email to admin when a new suggestion is submitted."""
    if not settings.admin_email:
        logger.warning("Admin email is not configured; skipping suggestion notification.")
        return False

    type_display = {
        "course_topic": "Course Topic",
        "blog_topic": "Blog Topic",
        "project_idea": "Project Idea",
        "general_feedback": "General Feedback",
        "bug_report": "Bug Report",
    }.get(type, type.capitalize())

    type_color = {
        "course_topic": "#2563eb",
        "blog_topic": "#7c3aed",
        "project_idea": "#059669",
        "general_feedback": "#d97706",
        "bug_report": "#dc2626",
    }.get(type, "#475569")

    priority_color = {
        "low": "#64748b",
        "normal": "#2563eb",
        "high": "#dc2626",
    }.get(priority, "#2563eb")

    html_content = f"""<!DOCTYPE html>
<html>
<head>
  <style>
    body {{ font-family: Arial, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 20px; }}
    .container {{ max-width: 600px; margin: 0 auto; background: #1e293b; border-radius: 12px; overflow: hidden; }}
    .header {{ background: linear-gradient(135deg, {type_color}, #0f172a); padding: 30px; text-align: center; }}
    .header h1 {{ color: white; margin: 0; font-size: 24px; }}
    .header p {{ color: #bfdbfe; margin: 8px 0 0; }}
    .body {{ padding: 30px; }}
    .field {{ margin-bottom: 20px; border-bottom: 1px solid #334155; padding-bottom: 16px; }}
    .label {{ color: #94a3b8; font-size: 12px; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 6px; }}
    .value {{ color: #f1f5f9; font-size: 16px; font-weight: 500; }}
    .message-box {{ background: #0f172a; border-radius: 8px; padding: 16px; color: #cbd5e1; line-height: 1.6; border-left: 4px solid {type_color}; }}
    .badge {{ display: inline-block; padding: 4px 12px; border-radius: 20px; font-size: 12px; font-weight: 600; color: white; }}
    .footer {{ background: #0f172a; padding: 20px 30px; text-align: center; color: #475569; font-size: 13px; }}
    .footer a {{ color: #2563eb; text-decoration: none; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>New Suggestion Received</h1>
      <p>Someone shared an idea on your portfolio</p>
    </div>
    <div class="body">
      <div class="field">
        <div class="label">From</div>
        <div class="value">{name} ({email})</div>
      </div>
      <div class="field">
        <div class="label">Type</div>
        <div class="value">
          <span class="badge" style="background: {type_color}">{type_display}</span>
        </div>
      </div>
      <div class="field">
        <div class="label">Priority</div>
        <div class="value">
          <span class="badge" style="background: {priority_color}">{priority.upper()}</span>
        </div>
      </div>
      <div class="field">
        <div class="label">Title</div>
        <div class="value" style="font-weight: 700; color: white;">{title}</div>
      </div>
      <div class="field">
        <div class="label">Description</div>
        <div class="message-box">{description}</div>
      </div>
    </div>
    <div class="footer">
      <p>This suggestion was sent from your portfolio suggestions page</p>
      <p>
        <a href="{settings.frontend_url}/admin/suggestions">Go to Admin Panel</a>
      </p>
    </div>
  </div>
</body>
</html>"""

    message_schema = MessageSchema(
      subject=f"New Suggestion [{type.upper()}]: {title}",
      recipients=[settings.admin_email],
      body=html_content,
      subtype=MessageType.html,
    )

    fast_mail = FastMail(conf)
    try:
        await fast_mail.send_message(message_schema)
        logger.info("Suggestion notification email sent to admin for %s", name)
        return True
    except Exception as exc:
        logger.error("Failed to send suggestion notification email: %s", exc, exc_info=True)
        return False


async def send_suggestion_confirmation(email: EmailStr, name: str, title: str) -> bool:
    """Send confirmation email to the person who submitted a suggestion."""
    html_content = f"""<!DOCTYPE html>
<html>
<head>
  <style>
    body {{ font-family: Arial, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 20px; }}
    .container {{ max-width: 600px; margin: 0 auto; background: #1e293b; border-radius: 12px; overflow: hidden; }}
    .header {{ background: linear-gradient(135deg, #2563eb, #7c3aed); padding: 30px; text-align: center; }}
    .header h1 {{ color: white; margin: 0; font-size: 24px; }}
    .header p {{ color: #bfdbfe; margin: 8px 0 0; }}
    .body {{ padding: 30px; }}
    .section-title {{ font-size: 14px; font-weight: 600; color: #e5e7eb; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 8px; }}
    .text-muted {{ color: #cbd5e1; font-size: 14px; line-height: 1.7; }}
    .quote-box {{ background: #0f172a; border-radius: 8px; padding: 16px; color: #cbd5e1; margin: 16px 0; border-left: 4px solid #2563eb; font-style: italic; }}
    .footer {{ background: #0f172a; padding: 16px 26px; text-align: center; color: #64748b; font-size: 12px; }}
    .footer a {{ color: #2563eb; text-decoration: none; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>Thanks for your suggestion, {name}!</h1>
      <p>I have received your idea</p>
    </div>
    <div class="body">
      <p class="text-muted">
        Hi {name},<br /><br />
        Thank you for sharing your suggestion with me! I truly appreciate your input. It helps me create better content and projects for the community.
      </p>

      <div class="quote-box">"{title}"</div>

      <p class="text-muted">
        I review all suggestions personally and the best ones get implemented! Here is my typical process:
      </p>

      <div style="margin: 20px 0;">
        <div class="section-title">The Roadmap</div>
        <p class="text-muted">
          <strong>Pending</strong> → <strong>Reviewing</strong> → <strong>Accepted</strong> → <strong>Implemented</strong>
        </p>
      </div>

      <p class="text-muted">
        You can check the progress and see what others are suggesting on the community page.
      </p>

      <div style="margin-top: 24px; text-align: center;">
        <a href="{settings.frontend_url}/suggestions" style="background: #2563eb; color: white; padding: 12px 24px; border-radius: 8px; text-decoration: none; font-weight: 600;">View Community Suggestions</a>
      </div>
    </div>
    <div class="footer">
      <p>
        You are receiving this email because you submitted a suggestion to MS Portfolio.
      </p>
    </div>
  </div>
</body>
</html>"""

    message_schema = MessageSchema(
        subject=f"Thanks for your suggestion, {name}!",
        recipients=[str(email)],
        body=html_content,
        subtype=MessageType.html,
    )

    fast_mail = FastMail(conf)
    try:
        await fast_mail.send_message(message_schema)
        logger.info("Suggestion confirmation email sent to %s", email)
        return True
    except Exception as exc:
        logger.error("Failed to send suggestion confirmation email: %s", exc, exc_info=True)
        return False
