"""
Freelance digest — emails the boss a daily summary of new client
requests (buyer posts) with copy-paste-ready proposals.
Sends via Gmail SMTP. No Telegram — separate track.

Env: GMAIL_USER, GMAIL_APP_PASSWORD
State: state/freelance_queue.jsonl, state/digest_sent.json
"""
import json, os, smtplib, sys, time
from email.message import EmailMessage
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state"
GMAIL_USER = os.environ.get("GMAIL_USER", "")
GMAIL_PASS = os.environ.get("GMAIL_APP_PASSWORD", "")

# fall back to .env
ENV_FILE = ROOT / ".env"
if ENV_FILE.exists():
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())
GMAIL_USER = os.environ.get("GMAIL_USER", GMAIL_USER)
GMAIL_PASS = os.environ.get("GMAIL_APP_PASSWORD", GMAIL_PASS)

def main(max_items=10):
    q_p = STATE / "freelance_queue.jsonl"
    if not q_p.exists():
        print("no queue yet"); return
    sent_p = STATE / "digest_sent.json"
    sent = set(json.loads(sent_p.read_text()) if sent_p.exists() else [])
    items = []
    for line in q_p.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except Exception:
            continue
        if str(r.get("id")) not in sent:
            items.append(r)
    if not items:
        print("nothing new to digest"); return
    items.sort(key=lambda r: (r.get("budget_max") or 0), reverse=True)
    items = items[:max_items]

    body = ["SHUNYA — new client requests (buyer posts)\n",
            f"{len(items)} fresh opportunities with ready proposals.\n"]
    for i, r in enumerate(items, 1):
        b = ""
        if r.get("budget_min") or r.get("budget_max"):
            b = f" [${r.get('budget_min') or '?'}-${r.get('budget_max') or '?'}]"
        body.append(f"\n{i}. {r['title']}{b}\n   {r['url']}\n")
        body.append("   PROPOSAL (copy-paste):\n")
        body.append("   " + r["proposal"].replace("\n", "\n   ") + "\n")
        if r.get("desc"):
            body.append("   THEY WANT: " + r["desc"][:220] + "\n")
    body.append("\n—\nApply manually on the platform. Reply 'won'/'lost' "
                "to any item and I'll learn what converts.\n"
                "Shunya InfoTech · Om Puri")
    text = "\n".join(body)

    if not GMAIL_USER or not GMAIL_PASS:
        print("SMTP not configured"); return
    msg = EmailMessage()
    msg["From"] = GMAIL_USER
    msg["To"] = GMAIL_USER          # digest to self
    msg["Subject"] = f"Shunya: {len(items)} new client requests"
    msg.set_content(text[:60000])
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as s:
        s.starttls(); s.login(GMAIL_USER, GMAIL_PASS)
        s.send_message(msg)
    for r in items:
        sent.add(str(r["id"]))
    sent_p.write_text(json.dumps(sorted(sent)[-8000:]))
    print(f"digest sent: {len(items)} items")

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
