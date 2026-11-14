"""
Send approved outreach emails — reads worker KV 'outbox', sends via Gmail
SMTP, removes sent items. Runs on schedule in GitHub Actions (no Telegram
needed — pure cloud).

Env: CF_TOKEN, CF_ACCOUNT_ID, CF_KV_ID, GMAIL_USER, GMAIL_APP_PASSWORD
"""
import json, os, re, smtplib, time, urllib.request, urllib.parse

TOKEN = os.environ.get("CF_TOKEN", "")
ACC = os.environ.get("CF_ACCOUNT_ID", "")
KV = os.environ.get("CF_KV_ID", "")
API = f"https://api.cloudflare.com/client/v4/accounts/{ACC}/storage/kv/namespaces/{KV}"
GMAIL_USER = os.environ.get("GMAIL_USER", "")
GMAIL_PASS = os.environ.get("GMAIL_APP_PASSWORD", "")

def kv(method, key, body=None):
    url = f"{API}/values/{urllib.parse.quote(key, safe='')}"
    req = urllib.request.Request(url, method=method, data=body,
        headers={"Authorization": f"Bearer {TOKEN}",
                 "Content-Type": "text/plain"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404: return 404, b""
        raise

def main():
    if not all([TOKEN, ACC, KV]):
        print("CF env missing"); return
    if not GMAIL_USER or not GMAIL_PASS:
        print("SMTP not configured — set GMAIL_USER + GMAIL_APP_PASSWORD"); return
    st, raw = kv("GET", "outbox")
    if st == 404 or not raw:
        print("outbox empty"); return
    outbox = json.loads(raw)
    pending = [d for d in outbox if not d.get("sent")]
    if not pending:
        print("nothing to send"); return
    print(f"{len(pending)} approved drafts to send")
    sent = 0
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as s:
        s.starttls(); s.login(GMAIL_USER, GMAIL_PASS)
        for d in pending:
            to = d.get("to") or ""
            if not to:
                m = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", json.dumps(d))
                to = m.group(0) if m else ""
            if not to:
                d["sent"] = True; d["error"] = "no email"; continue
            from email.message import EmailMessage
            msg = EmailMessage()
            msg["From"] = GMAIL_USER; msg["To"] = to
            msg["Subject"] = f"Quick question about {d.get('lead',{}).get('name','your business')}'s website"
            body = d.get("body","").strip()
            if "no thanks" not in body.lower():
                body += ("\n\n—\nShunya Studio · Ahmedabad\n"
                         "If this isn't relevant, reply 'no thanks' "
                         "and I won't email again.")
            msg.set_content(body)
            try:
                s.send_message(msg)
                d["sent"] = True; d["sent_at"] = time.time()
                sent += 1
                print(" sent ->", to)
                time.sleep(20)
            except Exception as e:
                d["error"] = str(e); print(" FAIL", to, e)
    kv("PUT", "outbox", json.dumps(outbox).encode())
    print(f"done: {sent} sent")

if __name__ == "__main__":
    main()
