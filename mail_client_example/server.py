"""
Greenmail Email Client - FastAPI server with IMAP integration.
"""

import email
from email.header import decode_header
from email.utils import parsedate_to_datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from imapclient import IMAPClient
from pydantic import BaseModel

app = FastAPI(title="Greenmail Email Client")

# Greenmail IMAP settings
IMAP_HOST = "localhost"
IMAP_PORT = 3143

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")


def decode_mime_header(header_value: str) -> str:
    """Decode MIME-encoded header to string."""
    if header_value is None:
        return ""
    decoded_parts = decode_header(header_value)
    result = []
    for part, charset in decoded_parts:
        if isinstance(part, bytes):
            result.append(part.decode(charset or "utf-8", errors="replace"))
        else:
            result.append(part)
    return "".join(result)


def get_email_body(msg: email.message.Message) -> str:
    """Extract plain text body from email message."""
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            if content_type == "text/plain":
                payload = part.get_payload(decode=True)
                charset = part.get_content_charset() or "utf-8"
                return payload.decode(charset, errors="replace")
        # Fallback to HTML if no plain text
        for part in msg.walk():
            content_type = part.get_content_type()
            if content_type == "text/html":
                payload = part.get_payload(decode=True)
                charset = part.get_content_charset() or "utf-8"
                return payload.decode(charset, errors="replace")
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            charset = msg.get_content_charset() or "utf-8"
            return payload.decode(charset, errors="replace")
    return ""


def get_email_body_html(msg: email.message.Message) -> str:
    """Extract HTML body from email message, prioritizing text/html."""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/html":
                payload = part.get_payload(decode=True)
                charset = part.get_content_charset() or "utf-8"
                return payload.decode(charset, errors="replace")
    else:
        if msg.get_content_type() == "text/html":
            payload = msg.get_payload(decode=True)
            if payload:
                charset = msg.get_content_charset() or "utf-8"
                return payload.decode(charset, errors="replace")
    return ""


def get_email_attachments(msg: email.message.Message) -> list:
    """Extract attachments from email message."""
    attachments = []

    if not msg.is_multipart():
        return attachments

    for idx, part in enumerate(msg.walk()):
        # Skip multipart containers
        if part.get_content_maintype() == "multipart":
            continue

        # Check for attachment disposition
        disposition = part.get_content_disposition()
        if disposition == "attachment":
            filename = part.get_filename() or f"attachment_{idx}"
            payload = part.get_payload(decode=True)

            attachments.append({
                "index": idx,
                "filename": decode_mime_header(filename),
                "content_type": part.get_content_type(),
                "size": len(payload) if payload else 0,
            })

    return attachments


def connect_imap(user: str) -> IMAPClient:
    """Connect to Greenmail IMAP server."""
    client = IMAPClient(IMAP_HOST, port=IMAP_PORT, ssl=False)
    # Greenmail accepts any password for any user
    client.login(user, "password")
    return client


@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main HTML page."""
    with open("static/index.html", "r") as f:
        return f.read()


@app.get("/api/emails")
async def list_emails(user: str = Query(..., description="Email address to check")):
    """List all emails for a user."""
    try:
        client = connect_imap(user)
        client.select_folder("INBOX", readonly=True)

        messages = client.search(["ALL"])
        emails = []

        if messages:
            # Fetch envelope data for all messages
            response = client.fetch(messages, ["ENVELOPE", "RFC822.SIZE"])

            for uid, data in response.items():
                envelope = data[b"ENVELOPE"]

                # Parse sender
                from_addr = ""
                if envelope.from_:
                    sender = envelope.from_[0]
                    if sender.mailbox and sender.host:
                        from_addr = f"{sender.mailbox.decode()}@{sender.host.decode()}"

                # Parse date
                date_str = ""
                if envelope.date:
                    try:
                        date_str = envelope.date.strftime("%Y-%m-%d %H:%M")
                    except Exception:
                        date_str = str(envelope.date)

                # Parse subject
                subject = ""
                if envelope.subject:
                    subject = decode_mime_header(envelope.subject.decode("utf-8", errors="replace"))

                emails.append({
                    "uid": uid,
                    "subject": subject,
                    "from": from_addr,
                    "date": date_str,
                })

        client.logout()

        # Sort by UID descending (newest first)
        emails.sort(key=lambda x: x["uid"], reverse=True)

        return {"emails": emails}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/discover-mailboxes")
async def discover_mailboxes():
    """Try to discover all mailboxes from GreenMail REST API."""
    import httpx

    try:
        async with httpx.AsyncClient() as client:
            # GreenMail REST API endpoint for users
            response = await client.get("http://localhost:8080/api/user", timeout=5.0)
            if response.status_code == 200:
                users = response.json()
                # Extract email addresses from user data
                emails = [u.get("email") or u.get("login") for u in users if u]
                return {"mailboxes": [e for e in emails if e], "source": "greenmail"}
    except Exception:
        pass
    return {"mailboxes": [], "source": "none"}


@app.get("/api/email/{uid}")
async def get_email(uid: int, user: str = Query(..., description="Email address")):
    """Get a single email by UID."""
    try:
        client = connect_imap(user)
        client.select_folder("INBOX", readonly=True)

        response = client.fetch([uid], ["RFC822"])

        if uid not in response:
            client.logout()
            raise HTTPException(status_code=404, detail="Email not found")

        raw_email = response[uid][b"RFC822"]
        msg = email.message_from_bytes(raw_email)

        # Parse headers
        subject = decode_mime_header(msg.get("Subject", ""))
        from_addr = decode_mime_header(msg.get("From", ""))
        to_addr = decode_mime_header(msg.get("To", ""))
        date_str = msg.get("Date", "")

        # Try to parse date nicely
        try:
            date_obj = parsedate_to_datetime(date_str)
            date_str = date_obj.strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            pass

        body = get_email_body(msg)
        body_html = get_email_body_html(msg)
        attachments = get_email_attachments(msg)

        # Extract threading headers
        message_id = msg.get("Message-Id", "")
        in_reply_to = msg.get("In-Reply-To", "")
        references = msg.get("References", "")

        client.logout()

        return {
            "uid": uid,
            "subject": subject,
            "from": from_addr,
            "to": to_addr,
            "date": date_str,
            "body": body,
            "body_html": body_html,
            "message_id": message_id,
            "in_reply_to": in_reply_to,
            "references": references,
            "attachments": attachments,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/attachment/{uid}/{index}")
async def get_attachment(uid: int, index: int, user: str = Query(..., description="Email address")):
    """Download an attachment by UID and part index."""
    try:
        client = connect_imap(user)
        client.select_folder("INBOX", readonly=True)

        response = client.fetch([uid], ["RFC822"])

        if uid not in response:
            client.logout()
            raise HTTPException(status_code=404, detail="Email not found")

        raw_email = response[uid][b"RFC822"]
        msg = email.message_from_bytes(raw_email)

        client.logout()

        if not msg.is_multipart():
            raise HTTPException(status_code=404, detail="Attachment not found")

        # Find the attachment at the specified index
        for idx, part in enumerate(msg.walk()):
            if idx == index:
                disposition = part.get_content_disposition()
                if disposition != "attachment":
                    raise HTTPException(status_code=404, detail="Not an attachment")

                filename = part.get_filename() or f"attachment_{idx}"
                filename = decode_mime_header(filename)
                content_type = part.get_content_type()
                payload = part.get_payload(decode=True)

                if payload is None:
                    raise HTTPException(status_code=404, detail="Attachment has no content")

                return Response(
                    content=payload,
                    media_type=content_type,
                    headers={
                        "Content-Disposition": f'attachment; filename="{filename}"'
                    }
                )

        raise HTTPException(status_code=404, detail="Attachment not found")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class SendEmailRequest(BaseModel):
    to: str
    subject: str
    body: str
    from_addr: Optional[str] = "sender@example.com"
    in_reply_to: Optional[str] = None
    references: Optional[str] = None


@app.post("/api/send")
async def send_email(req: SendEmailRequest):
    """Send a test email via SMTP to Greenmail."""
    import smtplib
    from email.mime.text import MIMEText

    try:
        msg = MIMEText(req.body)
        msg["Subject"] = req.subject
        msg["From"] = req.from_addr
        msg["To"] = req.to

        # Add threading headers for replies
        if req.in_reply_to:
            msg["In-Reply-To"] = req.in_reply_to
        if req.references:
            msg["References"] = req.references

        # Greenmail SMTP on port 3025
        with smtplib.SMTP("localhost", 3025) as server:
            server.sendmail(req.from_addr, [req.to], msg.as_string())

        return {"status": "sent", "to": req.to}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=3000)
