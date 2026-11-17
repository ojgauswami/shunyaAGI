"""
Prediction engine — scores every pending outreach by reply
probability so the boss knows where to focus.

Heuristic model (transparent, no black box):
  + has email & no website      -> pitch fits perfectly (+30)
  + premium category            -> dentist/clinic/legal/real_estate (+15)
  + metro city                  -> higher revenue intent (+10)
  + custom email domain         -> established business (+8)
  + gmail/yahoo                  -> small owner-operated (+5)
  - has website                  -> less pain (-15)
  - junk/placeholder email       -> skip (-100)
  - already sent                 -> excluded

Writes KV 'predictions' = {email: {score, grade, reasons[]}}
Top picks reported to Telegram. Runs every 6h.

Env: CF_TOKEN, CF_ACCOUNT_ID, CF_KV_ID, TELEGRAM_BOT_TOKEN,
     TELEGRAM_USER_ID (or ROOT/.env fallback)

Usage: python agents/predict.py
"""
import json, os, re, urllib.request, urllib.parse
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT / ".env"
ENV = {}
if ENV_FILE.exists():
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            ENV[k.strip()] = v.strip()
for k in ("CF_TOKEN", "CF_ACCOUNT_ID", "CF_KV_ID",
          "TELEGRAM_BOT_TOKEN", "TELEGRAM_USER_ID"):
    if os.environ.get(k):
        ENV[k] = os.environ[k]

CF_API = (f"https://api.cloudflare.com/client/v4/accounts/"
          f"{ENV.get('CF_ACCOUNT_ID', '')}"
          f"/storage/kv/namespaces/{ENV.get('CF_KV_ID', '')}")
TG = f"https://api.telegram.org/bot{ENV.get('TELEGRAM_BOT_TOKEN', '')}"
CHAT = ENV.get("TELEGRAM_USER_ID", "")

PREMIUM = {"dentist", "dental", "clinic", "hospital", "doctor",
           "physiotherapist", "chiropractor", "lawyer", "attorney",
           "real_estate", "veterinary", "skin", "derma", "cancer",
           " surgeon", "physician"}
METROS = ["mumbai", "delhi", "bengaluru", "bangalore", "ahmedabad",
          "pune", "chennai", "hyderabad", "kolkata", "austin",
          "denver", "london", "manchester", "dubai", "toronto",
          "sydney", "melbourne", "singapore", "doha", "riyadh"]
FREE_MAIL = ("gmail.com", "yahoo.com", "hotmail.com", "outlook.com",
             "rediffmail.com", "zohomail.com", "icloud.com")
JUNK = ("you@", "your@", "example", "sentry", "wixpress", "noreply",
        "no-reply", "donotreply", "@2x", "@3x", "schema.org")


def kv_get(key):
    try:
        req = urllib.request.Request(
            f"{CF_API}/values/{urllib.parse.quote(key, safe='')}",
            headers={"Authorization": f"Bearer {ENV.get('CF_TOKEN', '')}"})
        return urllib.request.urlopen(req, timeout=20).read().decode()
    except Exception:
        return None


def kv_put(key, text):
    try:
        req = urllib.request.Request(
            f"{CF_API}/values/{urllib.parse.quote(key, safe='')}",
            method="PUT", data=text.encode(),
            headers={"Authorization": f"Bearer {ENV.get('CF_TOKEN', '')}",
                     "Content-Type": "text/plain"})
        urllib.request.urlopen(req, timeout=20).read()
    except Exception as e:
        print("kv_put fail", e)


def tg_send(text):
    if not (TG and CHAT):
        return
    try:
        data = urllib.parse.urlencode(
            {"chat_id": CHAT, "text": text[:4000]}).encode()
        urllib.request.urlopen(
            urllib.request.Request(TG + "/sendMessage", data=data),
            timeout=15).read()
    except Exception as e:
        print("tg fail", e)


def score_lead(d, boost=None):
    boost = boost or {}
    lead = d.get("lead") or {}
    to = (d.get("to") or "").lower()
    if d.get("sent") or d.get("dead"):
        return None
    if any(j in to for j in JUNK) or not re.match(r"[^@\s]+@[^@\s]+\.[^@\s]+$", to):
        return None
    s, reasons = 50, []
    cat = (lead.get("category") or "").lower()
    site = (lead.get("website") or "").strip()
    addr = (lead.get("address") or "").lower()
    domain = to.split("@")[-1]
    if not site:
        s += 30; reasons.append("no website — pitch fits")
    else:
        s -= 15; reasons.append("has website — weaker pitch")
    if any(p in cat for p in PREMIUM):
        s += 15; reasons.append(f"premium category: {cat}")
    fb = sum(v for k, v in boost.items() if k and k in cat)
    if fb:
        s += fb; reasons.append(f"reply-feedback +{fb}")
    if any(m in addr for m in METROS):
        s += 10; reasons.append("metro market")
    if domain in FREE_MAIL:
        s += 5; reasons.append("owner-operated email")
    else:
        s += 8; reasons.append("business domain")
    grade = ("HOT" if s >= 85 else "WARM" if s >= 65 else
             "COOL" if s >= 45 else "COLD")
    return {"score": s, "grade": grade, "reasons": reasons,
            "name": lead.get("name") or "?", "to": to}


def reply_feedback():
    """Learn from actual replies: categories of businesses that replied
    get a boost — the model improves with real outcomes."""
    rep = ROOT / "state" / "replied.json"
    if not rep.exists():
        return {}
    try:
        addrs = {(r.get("from") or "").lower()
                 for r in json.loads(rep.read_text())}
    except Exception:
        return {}
    raw = kv_get("outbox")
    if not raw:
        return {}
    try:
        outbox = json.loads(raw)
    except Exception:
        return {}
    boost = {}
    # eval-weighted feedback (harness 'evals' pillar): replies to
    # high-quality drafts are a STRONGER learning signal than replies
    # to weak drafts — weight the category boost accordingly.
    evals = {}
    ep = ROOT / "state" / "evals.jsonl"
    if ep.exists():
        try:
            for line in ep.read_text(encoding="utf-8",
                                     errors="replace").splitlines()[-2000:]:
                try:
                    e = json.loads(line)
                    evals[(e.get("to") or "").lower()] = e.get("score", 50)
                except Exception:
                    pass
        except Exception:
            pass
    for d in outbox:
        to = (d.get("to") or "").lower()
        if to in addrs:
            cat = ((d.get("lead") or {}).get("category") or "").lower()
            if cat:
                escore = evals.get(to, 50)
                pts = 8 + (10 if escore >= 80 else 4 if escore >= 60 else 0)
                boost[cat] = boost.get(cat, 0) + pts
    return boost


def main():
    raw = kv_get("outbox")
    if not raw:
        print("no outbox")
        return
    outbox = json.loads(raw)
    boost = reply_feedback()
    scored = {}
    for d in outbox:
        r = score_lead(d, boost)
        if r:
            scored[r["to"]] = r
    kv_put("predictions", json.dumps(scored, ensure_ascii=False))

    ranked = sorted(scored.values(), key=lambda x: -x["score"])[:8]
    print(f"scored {len(scored)} pending leads")
    for r in ranked:
        print(f"  {r['grade']} {r['score']:3d}  {r['name'][:35]:35s} {r['to'][:30]}")

    if ranked:
        msg = "🔮 PREDICTIONS — top reply candidates\n\n" + "\n".join(
            f"{r['grade']} {r['score']} — {r['name']}\n   {', '.join(r['reasons'][:2])}"
            for r in ranked[:5])
        tg_send(msg)


if __name__ == "__main__":
    main()
