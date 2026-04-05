import html as html_module
import smtplib
from datetime import UTC, datetime
from email.message import EmailMessage

from app.core.config import get_settings
from app.db.mongo import db


settings = get_settings()


def append_email_signature(
    main_body: str,
    *,
    sender_name: str,
    sender_email: str,
    phone: str | None,
    linkedin_url: str | None,
) -> tuple[str, str]:
    """Build full plain-text and HTML bodies with a closing signature."""
    display_name = (sender_name or "").strip() or sender_email
    name_esc = html_module.escape(display_name)
    email_esc = html_module.escape(sender_email)
    mailto_href = html_module.escape(f"mailto:{sender_email}", quote=True)

    has_phone = bool(phone and str(phone).strip())
    has_linkedin = bool(linkedin_url and str(linkedin_url).strip())
    include_contact_block = has_phone or has_linkedin

    sig_plain: list[str] = ["", "Warm regards,", "", display_name]
    if include_contact_block:
        sig_plain.extend(["", sender_email])
        if has_phone:
            sig_plain.append(str(phone).strip())
        if has_linkedin:
            sig_plain.append(str(linkedin_url).strip())
    plain = main_body.rstrip() + "\n\n" + "\n".join(sig_plain)

    body_html = (
        '<div style="font-family:Arial,Helvetica,sans-serif;font-size:14px;color:#111;line-height:1.45;">'
        + html_module.escape(main_body).replace("\n", "<br>\n")
        + "</div>"
    )
    parts: list[str] = [
        '<div style="margin-top:1.25em;font-family:Arial,Helvetica,sans-serif;'
        'font-size:14px;color:#111;line-height:1.5;">',
        '<p style="margin:0 0 6px;">Warm regards,</p>',
        f'<p style="margin:0 0 10px;font-weight:600;">{name_esc}</p>',
    ]
    if include_contact_block:
        parts.append(
            f'<p style="margin:6px 0;">&#128231; <a href="{mailto_href}" '
            f'style="color:#1a73e8;text-decoration:underline;">{email_esc}</a></p>'
        )
        if has_phone:
            ph = html_module.escape(str(phone).strip())
            parts.append(f'<p style="margin:6px 0;">&#128222; {ph}</p>')
        if has_linkedin:
            href = str(linkedin_url).strip()
            if not href.startswith(("http://", "https://")):
                href = "https://" + href
            href_attr = html_module.escape(href, quote=True)
            parts.append(
                f'<p style="margin:6px 0;">'
                f'<a href="{href_attr}" style="color:#1a73e8;text-decoration:underline;">LinkedIn</a>'
                f"</p>"
            )
    parts.append("</div>")
    html = body_html + "".join(parts)
    return plain, html


def send_email_smtp(
    to_email: str,
    subject: str,
    plain_body: str,
    smtp_email: str,
    smtp_app_password: str,
    html_body: str | None = None,
) -> None:
    message = EmailMessage()
    message["From"] = smtp_email
    message["To"] = to_email
    message["Subject"] = subject
    if html_body:
        message.set_content(plain_body, subtype="plain", charset="utf-8")
        message.add_alternative(html_body, subtype="html", charset="utf-8")
    else:
        message.set_content(plain_body, charset="utf-8")

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
        server.starttls()
        server.login(smtp_email, smtp_app_password)
        server.send_message(message)


async def create_email_record(user_id: str, recipient: str, content: str, status: str) -> dict:
    doc = {
        "user_id": user_id,
        "recipient": recipient,
        "content": content,
        "status": status,
        "timestamp": datetime.now(UTC),
    }
    result = await db.emails_sent.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc
