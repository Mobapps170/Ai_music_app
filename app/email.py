# app/email.py
"""
Thin SMTP email helper using smtplib + Gmail App Password.
No third-party email library needed.
"""
import smtplib
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.config import settings

logger = logging.getLogger(__name__)


def _build_message(to_email: str, subject: str, html_body: str, text_body: str) -> MIMEMultipart:
    """Assemble a MIME multipart/alternative email (plain text + HTML fallback)."""
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = f"{settings.EMAIL_FROM_NAME} <{settings.EMAIL_HOST_USER}>"
    msg["To"]      = to_email
    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html",  "utf-8"))
    return msg


def send_email(to_email: str, subject: str, html_body: str, text_body: str = "") -> None:
    """
    Send an email via Gmail SMTP (TLS on port 587).
    Raises RuntimeError on failure so callers can decide how to handle it.
    """
    if not text_body:
        # Strip basic HTML tags for plain-text fallback
        import re
        text_body = re.sub(r"<[^>]+>", "", html_body)

    msg = _build_message(to_email, subject, html_body, text_body)

    try:
        with smtplib.SMTP(settings.EMAIL_HOST, settings.EMAIL_PORT, timeout=15) as smtp:
            smtp.ehlo()
            smtp.starttls()          # Upgrade to TLS
            smtp.ehlo()
            smtp.login(settings.EMAIL_HOST_USER, settings.EMAIL_HOST_PASSWORD)
            smtp.sendmail(settings.EMAIL_HOST_USER, [to_email], msg.as_string())
        logger.info("Email sent to %s — subject: %s", to_email, subject)
    except smtplib.SMTPAuthenticationError:
        logger.error("SMTP authentication failed. Check EMAIL_HOST_USER / EMAIL_HOST_PASSWORD.")
        raise RuntimeError("Email authentication failed. Contact support.")
    except smtplib.SMTPException as exc:
        logger.error("SMTP error: %s", exc)
        raise RuntimeError(f"Failed to send email: {exc}")
    except OSError as exc:
        logger.error("Network error while sending email: %s", exc)
        raise RuntimeError(f"Network error: {exc}")


# ── Email templates ───────────────────────────────────────────────────────────

def send_password_reset_email(to_email: str, reset_link: str, expires_minutes: int) -> None:
    """Send the forgot-password reset link email."""
    subject = "🔑 Reset Your AI Music Password"

    html_body = f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8"/>
  <style>
    body  {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
             background:#f4f6fb; margin:0; padding:0; }}
    .wrap {{ max-width:520px; margin:40px auto; background:#fff;
             border-radius:12px; box-shadow:0 4px 20px rgba(0,0,0,.08);
             overflow:hidden; }}
    .header {{ background:#6c47ff; padding:28px 32px; text-align:center; }}
    .header h1 {{ color:#fff; margin:0; font-size:1.4rem; }}
    .body {{ padding:32px; color:#1e293b; line-height:1.6; }}
    .body p  {{ margin:0 0 16px; }}
    .btn-wrap {{ text-align:center; margin:28px 0; }}
    .btn {{ display:inline-block; background:#6c47ff; color:#fff;
            text-decoration:none; padding:14px 36px; border-radius:8px;
            font-weight:700; font-size:1rem; letter-spacing:.01em; }}
    .note {{ font-size:.82rem; color:#64748b; margin-top:24px; }}
    .footer {{ background:#f4f6fb; padding:16px 32px; text-align:center;
               font-size:.78rem; color:#94a3b8; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="header"><h1>🎵 AI Music — Password Reset</h1></div>
    <div class="body">
      <p>Hi there,</p>
      <p>We received a request to reset the password for your AI Music admin account.
         Click the button below to choose a new password:</p>
      <div class="btn-wrap">
        <a href="{reset_link}" class="btn">Reset My Password</a>
      </div>
      <p class="note">
        ⏱ This link expires in <strong>{expires_minutes} minutes</strong>.<br/>
        If you did not request a password reset, you can safely ignore this email —
        your password will not change.
      </p>
      <p class="note">Or copy and paste this URL into your browser:<br/>
        <a href="{reset_link}" style="color:#6c47ff;word-break:break-all">{reset_link}</a>
      </p>
    </div>
    <div class="footer">AI Music Streaming Platform &nbsp;•&nbsp; This is an automated message.</div>
  </div>
</body>
</html>
"""
    text_body = (
        f"AI Music — Password Reset\n\n"
        f"Reset your password here (expires in {expires_minutes} min):\n{reset_link}\n\n"
        f"If you did not request this, ignore this email."
    )
    send_email(to_email, subject, html_body, text_body)

