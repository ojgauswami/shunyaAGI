"""
Reply monitor — watches the outreach Gmail inbox for prospect replies
and pings the boss on Telegram.

Reads Cloudflare KV 'outbox' (items with sent==true) to know which
addresses we emailed, then scans IMAP for messages in the last 2 days
from those addresses. Dedupes via state/replied.json.

Env: GMAIL_USER, GMAIL_APP_PASSWORD, CF_TOKEN, CF_ACCOUNT_ID, CF_KV_ID,
     TELEGRAM_BOT_TOKEN, TELEGRAM_USER_ID  (or ROOT/.env fallback)

Usage: python agents/reply_monitor.py
"""
import imaplib, json, os, re, sys, urllib.request, urllib.parse, email
import email.policy
from datetime import datetime, timedelta
from email.utils import parseaddr
from email.header import decode_header, make_header
from pathlib import Path
try:
    from trace import trace
except Exception:
    def trace(*a, **k): pass

ROOT = Path(__file__).resolve().parent.parent
EVALS_FILE = ROOT / "state" / "evals.jsonl"
STATE = ROOT / "state" / "replied.json"
ENV = {}
ENV_FILE = ROOT / ".env"
if ENV_FILE.exists():
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            ENV[k.strip()] = v.strip()
for k in ("GMAIL_USER", "GMAIL_APP_PASSWORD", "TELEGRAM_BOT_TOKEN",
          "TELEGRAM_USER_ID", "CF_TOKEN", "CF_ACCOUNT_ID", "CF_KV_ID"):
    if os.environ.get(k):
        ENV[k] = os.environ[k]

TOKEN = ENV.get("CF_TOKEN", "")
ACC = ENV.get("CF_ACCOUNT_ID", "")
KV = ENV.get("CF_KV_ID", "")
API = (f"https://api.cloudflare.com/client/v4/accounts/{ACC}"
       f"/storage/kv/namespaces/{KV}")
GMAIL_USER = ENV.get("GMAIL_USER", "").strip().lower()
GMAIL_PASS = ENV.get("GMAIL_APP_PASSWORD", "")
TG_TOKEN = ENV.get("TELEGRAM_BOT_TOKEN", "")
TG_CHAT = ENV.get("TELEGRAM_USER_ID", "")
UA = {"User-Agent": "Mozilla/5.0"}  # CF blocks default python UA

AUTO_DOMAINS = (
    "noreply", "no-reply", "donotreply", "mailer-daemon",
    "notifications", "newsletter", "bounce", "postmaster",
    "accounts.google.com", "google.com", "github.com", "cloudflare.com",
    # social/platform notification senders — never real prospects
    "instagram.com", "facebook.com", "facebookmail.com", "fb.com",
    "linkedin.com", "twitter.com", "x.com", "youtube.com", "youtu.be",
    "tiktok.com", "pinterest.com", "snapchat.com", "whatsapp.com",
    "telegram.org", "apple.com", "microsoft.com", "amazon", "walmart",
    "mailchimp", "sendgrid", "amazonses", "hubspot", "intercom",
    "zendesk", "shopify", "stripe.com", "paypal.com", "docusign",
    "dropbox", "adobe.com", "canva.com", "calendly", "zoom.us",
    "notification@", "notify@", "news@", "marketing@", "promo@",
    "deals@", "updates@", "alert@", "social@",
)


def kv_get(key):
    url = f"{API}/values/{urllib.parse.quote(key, safe='')}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {TOKEN}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return b""
        raise


def tg_send(text):
    data = urllib.parse.urlencode(
        {"chat_id": TG_CHAT, "text": text[:4000]}).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
        data=data, headers=UA)
    urllib.request.urlopen(req, timeout=30).read()


def dec_header(h):
    if not h:
        return ""
    h = str(h)
    try:
        return str(make_header(decode_header(h)))
    except Exception:
        return h


def body_text(msg):
    """Best-effort plain-text body, ~500 chars."""
    try:
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain" and \
                        "attachment" not in str(part.get("Content-Disposition")):
                    return part.get_payload(decode=True).decode(
                        part.get_content_charset() or "utf-8",
                        errors="replace")[:500].strip()
            for part in msg.walk():
                if part.get_content_type() == "text/html":
                    html = part.get_payload(decode=True).decode(
                        part.get_content_charset() or "utf-8",
                        errors="replace")
                    txt = re.sub(r"<[^>]+>", " ", html)
                    return re.sub(r"\s+", " ", txt)[:500].strip()
            return ""
        return msg.get_payload(decode=True).decode(
            msg.get_content_charset() or "utf-8", errors="replace"
        )[:500].strip()
    except Exception:
        return ""


def load_recipients():
    """outbox sent items + persistent 'recipients' key -> addrs, lead names."""
    recips, leads = set(), {}
    raw = kv_get("recipients")          # persistent list, survives 7d prune
    if raw:
        try:
            for a in json.loads(raw):
                recips.add(str(a).lower())
        except Exception:
            pass
    raw = kv_get("outbox")
    if not raw:
        return recips, leads
    for d in json.loads(raw):
        if not d.get("sent"):
            continue
        to = (d.get("to") or "").strip().lower()
        if "@" not in to:
            m = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", json.dumps(d))
            to = m.group(0).lower() if m else ""
        if to:
            recips.add(to)
            name = (d.get("lead") or {}).get("name")
            if name and to not in leads:
                leads[to] = name
    return recips, leads


def kv_put(key, obj):
    try:
        req = urllib.request.Request(
            f"{API}/values/{urllib.parse.quote(key, safe='')}",
            method="PUT", data=json.dumps(obj).encode(),
            headers={"Authorization": f"Bearer {TOKEN}",
                     "Content-Type": "text/plain"})
        urllib.request.urlopen(req, timeout=30).read()
    except Exception as e:
        print("kv_put fail", key, e)


def mark_replied(addrs):
    """Lead state machine: sent -> replied. Updates KV outbox stages."""
    try:
        raw = kv_get("outbox")
        if not raw:
            return
        outbox = json.loads(raw)
        changed = False
        for d in outbox:
            if (d.get("to") or "").lower() in addrs and \
                    d.get("stage") == "sent":
                d["stage"] = "replied"
                d["replied_at"] = time.time()
                changed = True
        if changed:
            kv_put("outbox", outbox)
            print("outbox stages updated -> replied")
    except Exception as e:
        print("mark_replied fail:", e)


def eval_score_for(addr):
    """Latest draft-eval score for this recipient (feedback pillar)."""
    best = None
    try:
        for line in EVALS_FILE.read_text(encoding="utf-8",
                                         errors="replace").splitlines()[-1000:]:
            try:
                e = json.loads(line)
            except Exception:
                continue
            if (e.get("to") or "").lower() == addr:
                best = e.get("score")
    except Exception:
        pass
    return best


def main():
    if not all([TOKEN, ACC, KV]):
        print("CF env missing — need CF_TOKEN/CF_ACCOUNT_ID/CF_KV_ID")
        return
    if not GMAIL_USER or not GMAIL_PASS:
        print("Gmail not configured — set GMAIL_USER + GMAIL_APP_PASSWORD")
        return
    if not TG_TOKEN or not TG_CHAT:
        print("Telegram not configured — set TELEGRAM_BOT_TOKEN + TELEGRAM_USER_ID")
        return

    recips, leads = load_recipients()
    print(f"outbox recipients: {len(recips)}")

    STATE.parent.mkdir(exist_ok=True)
    history = []
    seen = set()
    if STATE.exists():
        try:
            history = json.loads(STATE.read_text())
            if not isinstance(history, list):
                history = []
        except Exception:
            history = []
    for e in history:
        if e.get("msg_id"):
            seen.add(e["msg_id"])

    since = (datetime.now() - timedelta(days=2)).strftime("%d-%b-%Y")
    replies = []
    try:
        m = imaplib.IMAP4_SSL("imap.gmail.com", 993)
        try:
            m.login(GMAIL_USER, GMAIL_PASS)
        except imaplib.IMAP4.error:
            print("IMAP auth failed — enable IMAP in Gmail settings or "
                  "check app password")
            return
        try:
            m.select("INBOX")
        except imaplib.IMAP4.error:
            m.select("[Gmail]/All Mail")
        typ, data = m.search(None, "SINCE", since)
        ids = data[0].split()[-50:] if data and data[0] else []
        print(f"scanning {len(ids)} messages since {since}")
        for mid in ids:
            typ, d = m.fetch(mid, "(RFC822)")
            if typ != "OK" or not d or not d[0]:
                continue
            raw = d[0][1]
            msg = email.message_from_bytes(raw, policy=email.policy.default)
            msgid = msg.get("Message-ID") or mid.decode()
            if msgid in seen:
                continue
            frm_name, frm_addr = parseaddr(dec_header(msg.get("From")))
            frm_addr = frm_addr.lower()
            if not frm_addr or frm_addr == GMAIL_USER:
                continue
            is_recip = frm_addr in recips
            # domain-aware junk check — "x.com" must not kill "dentalx.com"
            local, _, domain = frm_addr.partition("@")
            junk_domain = any(
                domain == f.lstrip("@") or domain.endswith("." + f.lstrip("@"))
                for f in AUTO_DOMAINS if "." in f)
            junk_local = any(
                (local == f.rstrip("@")) or
                (len(f.rstrip("@")) > 5 and local.startswith(f.rstrip("@")))
                for f in AUTO_DOMAINS if "." not in f)
            external = not (junk_domain or junk_local)
            # if we know recipients, only they count; else any human sender
            if recips and not is_recip:
                continue
            if not recips and not external:
                continue
            lead = leads.get(frm_addr, "")
            subject = dec_header(msg.get("Subject"))
            snippet = body_text(msg)
            escore = eval_score_for(frm_addr)
            trace("monitor", "reply-found", frm=frm_addr,
                  lead=lead or None, eval_score=escore)
            replies.append({
                "msg_id": msgid, "from": frm_addr, "at": time.time(),
                "subject": subject, "snippet": snippet, "lead": lead,
                "eval_score": escore,
            })
            seen.add(msgid)
        m.logout()
    except imaplib.IMAP4.error as e:
        print(f"IMAP error: {e}")
        return
    except Exception as e:
        print(f"IMAP connection failed: {e}")
        return

    if replies:
        mark_replied({(r.get("from") or "").lower() for r in replies})
        trace("monitor", "stages-marked",
              n=len({(r.get("from") or "").lower() for r in replies}))
    history.extend({"msg_id": r["msg_id"], "from": r["from"],
                    "at": r["at"]} for r in replies)
    STATE.write_text(json.dumps(history[-500:], indent=1))

    alerted = 0
    for r in replies:
        who = r["lead"] or r["from"]
        eval_tag = (f"\nDraft quality score: {r['eval_score']}/100"
                    if r.get("eval_score") is not None else "")
        text = (f"🔔 REPLY from {who}\n"
                f"Subject: {r['subject']}{eval_tag}\n\n"
                f"{r['snippet']}\n\n"
                f"Lead: {r['lead'] or 'unknown'}")
        try:
            tg_send(text)
            tg_send("Draft a response? Reply 'draft <their email>' "
                    "or just tell me what to say.")
            alerted += 1
            print(f"  alerted: {r['from']} — {r['subject'][:50]}")
        except Exception as e:
            print(f"  telegram fail for {r['from']}: {e}")
    print(f"done: {len(replies)} replies found, {alerted} alerted")


def time_now():
    return datetime.now().isoformat(timespec="seconds")


if __name__ == "__main__":
    main()
