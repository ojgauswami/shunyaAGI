"""
Outreach drafter — reads enriched hot leads, writes personalized
first-touch messages via Groq, saves to leads/drafts.md AND sends
them to Telegram for boss approval.

Usage: python draft_outreach.py [max_leads]
"""
import json, sys, time, urllib.request, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEADS = ROOT / "leads"
ENV = {}
ENV_FILE = ROOT / ".env"
if ENV_FILE.exists():
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1); ENV[k.strip()] = v.strip()
import os
for k in ("GROQ_API_KEY", "TELEGRAM_BOT_TOKEN", "TELEGRAM_USER_ID"):
    if os.environ.get(k):
        ENV[k] = os.environ[k]

GROQ = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "openai/gpt-oss-120b"
TG = f"https://api.telegram.org/bot{ENV['TELEGRAM_BOT_TOKEN']}"
CHAT = int(ENV["TELEGRAM_USER_ID"])
UA = {"User-Agent": "Mozilla/5.0"}

def groq(prompt, max_tokens=600):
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

def tg_send(text):
    data = urllib.parse.urlencode({"chat_id": CHAT, "text": text[:4000]}).encode()
    urllib.request.urlopen(urllib.request.Request(TG + "/sendMessage",
                          data=data, headers=UA), timeout=30)

SYSTEM = """You write cold outreach for a small web studio (Ahmedabad, India)
targeting US/UK/EU local businesses. Rules:
- Max 90 words. Plain text, no markdown, no emoji spam (max 1).
- Open with ONE specific observation about their business/site problem.
- Frame the cost: what the problem costs them (lost bookings/calls).
- Offer: website rescue pilot $197, pay only when live and approved.
- One easy CTA question. Sign as "Daniel" (studio name: Shunya Studio).
- NEVER be salesy-pushy, never lie, never claim fake familiarity.
- Write like a human founder, not a template."""

def main(max_leads=10):
    files = sorted(LEADS.glob("enriched/*.jsonl"))
    if not files:
        print("No enriched leads yet. Run research_lead.py first.")
        return
    hot = []
    for fp in files:
        for line in fp.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("score", 0) >= 4 and (r.get("email") or r.get("phone")):
                hot.append(r)
    hot.sort(key=lambda x: -x["score"])
    hot = hot[:max_leads]
    print(f"{len(hot)} hot leads -> drafting...")
    drafts = []
    for r in hot:
        prompt = (f"Business: {r['name']}\nCategory: {r['category']}\n"
                  f"Location: {r['address']}\nSite: {r['website']}\n"
                  f"Problems found: {'; '.join(r['findings'])}\n"
                  f"Rating: {r['rating']} | Email: {r['email']} | Phone: {r['phone']}\n\n"
                  f"Write the first-touch email.")
        try:
            msg = groq(prompt)
        except Exception as e:
            msg = f"[draft failed: {e}]"
        drafts.append({"lead": r, "message": msg})
        print(f"  drafted: {r['name']}")
        time.sleep(0.5)
    # save all
    out = LEADS / "drafts.json"
    out.write_text(json.dumps(drafts, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    # send batch to Telegram for approval (compact)
    lines = [f"✉️ OUTREACH DRAFTS — {len(drafts)} ready\n"]
    for i, d in enumerate(drafts, 1):
        r = d["lead"]
        lines.append(f"\n--- #{i} {r['name']} ({r['category']}) ---")
        lines.append(f"Problems: {'; '.join(r['findings'][:2])}")
        lines.append(f"Contact: {r['email'] or r['phone'] or r['website']}")
        lines.append(f"\n{d['message'][:800]}")
    tg_send("\n".join(lines))
    print(f"Drafts saved -> {out} and sent to Telegram for review.")

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
