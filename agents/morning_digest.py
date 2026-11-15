"""
Morning digest — runs once daily in GitHub Actions, collects overnight
stats from Cloudflare KV + repo state, sends boss a Telegram summary.

Env: CF_TOKEN, CF_ACCOUNT_ID, CF_KV_ID, TELEGRAM_BOT_TOKEN, TELEGRAM_USER_ID
"""
import json, os, time, urllib.request, urllib.parse
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state"
IST = timezone(timedelta(hours=5, minutes=30))

TOKEN = os.environ.get("CF_TOKEN", "")
ACC = os.environ.get("CF_ACCOUNT_ID", "")
KV = os.environ.get("CF_KV_ID", "")
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
CHAT = os.environ.get("TELEGRAM_USER_ID", "")
API = f"https://api.cloudflare.com/client/v4/accounts/{ACC}/storage/kv/namespaces/{KV}"
UA = {"User-Agent": "Mozilla/5.0"}


def kv_get(key):
    url = f"{API}/values/{urllib.parse.quote(key, safe='')}"
    req = urllib.request.Request(url,
        headers={"Authorization": f"Bearer {TOKEN}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())
    except Exception:
        return None


def tg(text):
    data = urllib.parse.urlencode({"chat_id": CHAT, "text": text}).encode()
    urllib.request.urlopen(urllib.request.Request(
        f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
        data=data, headers=UA), timeout=30)


def load(name, default):
    p = STATE / name
    return json.loads(p.read_text()) if p.exists() else default


def main():
    now = time.time()
    day_ago = now - 86400

    outbox = kv_get("outbox") or []
    sent_24h = [d for d in outbox if d.get("sent")
                and (d.get("sent_at") or 0) > day_ago]
    pending = [d for d in outbox if not d.get("sent") and not d.get("dead")]
    dead = [d for d in outbox if d.get("dead")]

    recipients = kv_get("recipients") or []
    replied = load("replied.json", [])

    def _ts(v):
        # tolerate epoch float/int AND old ISO-string format
        if isinstance(v, (int, float)):
            return v
        try:
            return datetime.fromisoformat(str(v)).timestamp()
        except Exception:
            return 0
    replies_24h = [r for r in replied if _ts(r.get("at")) > day_ago / 1000]
    drafted = load("drafted.json", [])
    auto_pending = load("auto_outbox.json", [])
    pend_drafts = load("drafts.json", {})
    fu = load("followups.json", {})
    stats = load("city_stats.json", {})
    camp = load("campaign.json", {})

    lines = [
        "☀️ GOOD MORNING — overnight report",
        f"Time: {datetime.now(IST).strftime('%d %b, %I:%M %p IST')}",
        "",
        f"📤 Emails sent (24h): {len(sent_24h)}",
        f"⏳ Queued awaiting send window: {len(pending)}",
        f"📥 Total prospects emailed ever: {len(recipients)}",
        f"🔔 Replies detected: {len(replies_24h)}",
        f"📋 Leads ever drafted: {len(drafted)}",
        f"⚡ Auto-queued (no-website): {len(auto_pending)}",
        f"✋ Awaiting your approval: {len(pend_drafts)} drafts + {len(fu)} follow-ups",
        f"💀 Dead (no email found): {len(dead)}",
        "",
        f"🗺️ Campaign: next city index {camp.get('index', 0)}",
    ]
    if stats:
        best = sorted(stats.items(),
                      key=lambda kv_: -kv_[1].get("total_hot", 0))[:3]
        lines.append("🏆 Hottest cities so far:")
        for city, s in best:
            lines.append(f"   {city}: {s.get('total_hot', 0)} hot leads")
    if replies_24h:
        lines.append("\n⚠️ REPLIES WAITING — check Telegram alerts above!")
    lines.append("\nApprove pending drafts with ✅ — Sunny handles the rest.")

    tg("\n".join(lines)[:4000])
    print("digest sent")


if __name__ == "__main__":
    main()
