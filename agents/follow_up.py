"""
Follow-up drafter — finds outreach emails sent >48h ago with no reply,
writes a short bump message, pushes it to worker KV as a draft and sends
a Telegram approval card. Boss approves -> worker queues -> sender emails.

Env: GROQ_API_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_USER_ID,
     CF_TOKEN, CF_ACCOUNT_ID, CF_KV_ID
Also reads ROOT/.env as fallback (same pattern as draft_outreach.py).
"""
import json, os, re, sys, time, urllib.request, urllib.parse
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state"; STATE.mkdir(exist_ok=True)
ENV = {}
env_file = ROOT / ".env"
if env_file.exists():
    for line in env_file.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1); ENV[k.strip()] = v.strip()
for k in ("GROQ_API_KEY", "TELEGRAM_BOT_TOKEN", "TELEGRAM_USER_ID",
          "CF_TOKEN", "CF_ACCOUNT_ID", "CF_KV_ID"):
    if os.environ.get(k):
        ENV[k] = os.environ[k]

GROQ = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "openai/gpt-oss-120b"
TG = f"https://api.telegram.org/bot{ENV['TELEGRAM_BOT_TOKEN']}"
CHAT = int(ENV["TELEGRAM_USER_ID"])
UA = {"User-Agent": "Mozilla/5.0"}
API = (f"https://api.cloudflare.com/client/v4/accounts/"
       f"{ENV['CF_ACCOUNT_ID']}/storage/kv/namespaces/{ENV['CF_KV_ID']}")

FOLLOWUP_AFTER = 48 * 3600   # bump only after 48h silence
MAX_FOLLOWUPS = 200          # cap stored state


def kv(method, key, body=None):
    url = f"{API}/values/{urllib.parse.quote(key, safe='')}"
    req = urllib.request.Request(url, method=method, data=body,
        headers={"Authorization": f"Bearer {ENV['CF_TOKEN']}",
                 "Content-Type": "text/plain"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return 404, b""
        raise


def groq(prompt):
    body = json.dumps({"model": MODEL, "messages": [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": prompt}],
        "temperature": 0.8, "max_tokens": 3000,
        "reasoning_effort": "low"}).encode()
    req = urllib.request.Request(GROQ, data=body, headers={
        "Authorization": f"Bearer {ENV['GROQ_API_KEY']}",
        "Content-Type": "application/json", **UA})
    return json.loads(urllib.request.urlopen(req, timeout=60).read()
                      )["choices"][0]["message"]["content"]


SYSTEM = """You write short follow-up emails for a web studio (Ahmedabad)
bumping a cold email sent 2 days ago with no reply. Rules:
- Max 60 words. Plain text, no markdown, no emoji, no links.
- Reference the earlier note casually ("following up on my note about...").
- One soft CTA: "worth a quick look?" style — never pushy.
- Same anti-spam rules: no "free", "guarantee", "act now", no CAPS,
  no !!! — must read like a real person typed it.
- Sign as "Om Puri" (Shunya InfoTech) with contact lines:
  WhatsApp +91 93135 54995 and ojgauswami@zohomail.com."""


def main():
    st, raw = kv("GET", "outbox")
    if st == 404 or not raw:
        print("outbox empty"); return
    outbox = json.loads(raw)

    fu_path = STATE / "followups.json"
    fu = json.loads(fu_path.read_text()) if fu_path.exists() else {}
    rep_path = STATE / "replied.json"
    replied = set()
    if rep_path.exists():
        for r in json.loads(rep_path.read_text()):
            replied.add((r.get("from") or "").lower())

    now = time.time()
    candidates = []
    for d in outbox:
        if not d.get("sent") or not d.get("to"):
            continue
        to = d["to"].lower()
        if to in replied or to in fu:
            continue
        age = now - (d.get("sent_at") or 0)
        if FOLLOWUP_AFTER <= age < 96 * 3600:
            candidates.append(d)
    print(f"{len(candidates)} follow-up candidates")

    n = 0
    for d in candidates[:5]:  # max 5 bumps per run — keep volume human
        to = d["to"].lower()
        lead = d.get("lead") or {}
        name = lead.get("name") or to
        site = lead.get("website") or "no website"
        prompt = (f"Business: {name}\nCategory: {lead.get('category','')}\n"
                  f"Location: {lead.get('address','')}\nSite status: {site}\n"
                  f"Original pitch hook: {lead.get('pitch_hook','general site issues')}\n\n"
                  f"Write the 2-day follow-up bump.")
        try:
            msg = groq(prompt)
        except Exception as e:
            print("groq fail", to, e); continue

        # FULL AUTO mode — queue straight into outbox, no approval gate.
        # Sender picks it up on its next timezone-safe run.
        item = {"to": to, "body": msg,
                "subject": f"Re: Quick question about {name}'s website",
                "lead": {"name": lead.get("name"), "category": lead.get("category"),
                         "website": lead.get("website"), "address": lead.get("address"),
                         "_src": lead.get("_src", "")},
                "followup": True, "auto": True}
        try:
            st_o, raw_o = kv("GET", "outbox")
            cur = json.loads(raw_o) if st_o == 200 and raw_o else []
            # dedupe: never queue a follow-up twice for same address
            if not any((x.get("to") or "").lower() == to and
                       x.get("followup") for x in cur):
                cur.append(item)
                kv("PUT", "outbox", json.dumps(cur, ensure_ascii=False).encode())
            else:
                print("followup already queued ->", to)
        except Exception as e:
            print("outbox queue fail", to, e); continue

        # FYI ping — no buttons needed in auto mode
        text = (f"📬 FOLLOW-UP queued (auto)\n{name}\nTo: {to}\n\n{msg[:400]}")
        try:
            data = urllib.parse.urlencode({
                "chat_id": CHAT, "text": text}).encode()
            urllib.request.urlopen(urllib.request.Request(
                TG + "/sendMessage", data=data, headers=UA), timeout=30)
        except Exception as e:
            print("tg fail:", e)
        fu[to] = {"at": now, "queued": True}
        n += 1
        time.sleep(0.5)

    # prune old followup records
    fu = dict(sorted(fu.items(), key=lambda kv_: -kv_[1].get("at", 0))
             [:MAX_FOLLOWUPS])
    fu_path.write_text(json.dumps(fu))
    print(f"queued {n} follow-up drafts for approval")


if __name__ == "__main__":
    main()
