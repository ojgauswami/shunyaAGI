"""
Email sender — sends APPROVED drafts via Gmail SMTP.
Reads state/outbox.json (drafts boss approved), sends plain-text email,
marks sent, logs everything. Genuine one-to-one outreach — no spam,
includes opt-out line (CAN-SPAM/GDPR compliant).

Setup (once): Gmail -> myaccount.google.com -> Security -> 2-Step ->
App passwords -> create -> use as GMAIL_APP_PASSWORD.
Env: GMAIL_USER, GMAIL_APP_PASSWORD, optionally SMTP_HOST/SMTP_PORT.
"""
import json, os, smtplib, sys, time
from email.message import EmailMessage
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state"
OUTBOX = STATE / "outbox.json"
SENT_LOG = STATE / "sent_log.jsonl"

GMAIL_USER = os.environ.get("GMAIL_USER", "")
GMAIL_PASS = os.environ.get("GMAIL_APP_PASSWORD", "")
SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))

def load_outbox():
    return json.loads(OUTBOX.read_text()) if OUTBOX.exists() else []

def main():
    if not GMAIL_USER or not GMAIL_PASS:
        print("SMTP not configured — set GMAIL_USER + GMAIL_APP_PASSWORD")
        return
    outbox = load_outbox()
    pending = [d for d in outbox if d.get("approved") and not d.get("sent")]
    if not pending:
        print("nothing approved to send"); return
    print(f"{len(pending)} approved drafts to send")
    sent_count = 0
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as s:
        s.starttls()
        s.login(GMAIL_USER, GMAIL_PASS)
        for d in pending:
            to = extract_email(d)
            if not to:
                d["sent"] = False; d["error"] = "no email address in lead data"
                continue
            msg = EmailMessage()
            msg["From"] = GMAIL_USER
            msg["To"] = to
            msg["Subject"] = subject_for(d)
            body = d["body"].strip()
            if "unsubscribe" not in body.lower() and "stop" not in body.lower():
                body += ("\n\n—\nShunya InfoTech · Ahmedabad\n"
                         "If this isn't relevant, just reply 'no thanks' "
                         "and I won't email again.")
            msg.set_content(body)
            try:
                s.send_message(msg)
                d["sent"] = True; d["sent_at"] = time.time()
                with SENT_LOG.open("a", encoding="utf-8") as f:
                    f.write(json.dumps({"to": to, "subject": msg["Subject"],
                                        "ts": time.time()}) + "\n")
                sent_count += 1
                print(f"  sent -> {to}")
                time.sleep(20)  # gentle pacing, ~180/day max safe
            except Exception as e:
                d["error"] = str(e)
                print(f"  FAIL {to}: {e}")
    OUTBOX.write_text(json.dumps(outbox))
    print(f"done: {sent_count} sent")

def extract_email(d):
    if d.get("to"):
        return d["to"]
    blob = json.dumps(d)
    import re
    m = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", blob)
    return m.group(0) if m else ""

def subject_for(d):
    meta = d.get("meta", "")
    # try to pull business name from meta target= field
    import re
    m = re.search(r"target=([^\s\]]+)", meta)
    name = m.group(1) if m else "your business"
    return f"Quick question about {name}'s website"

if __name__ == "__main__":
    main()
