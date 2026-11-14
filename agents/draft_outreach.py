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
targeting US/UK/EU local businesses. Two pitch types:

A) HAS BAD WEBSITE: open with ONE specific site problem (not mobile-friendly,
   no booking path, outdated). Cost = lost customers. Offer $197 rescue,
   pay only when live.

B) NO WEBSITE: open with the fact they have NO website — they rely on
   Google Business/Instagram only, so they miss all Google search traffic.
   Cost = invisible to thousands of searches. Offer: a clean one-page site
   + Google-friendly setup for $197, pay only when live.

Rules for both:
- Max 90 words. Plain text, no markdown, max 1 emoji.
- ONE specific observation, loss-framed cost, risk-reversed offer, one CTA.
- Sign as "Daniel" (Shunya Studio). Human founder tone, never salesy,
  never lie, no fake familiarity.

ANTI-SPAM / ANTI-AI-DETECTION (critical - inbox + must read 100% human):
- NEVER include links, URLs, or email addresses other than sign-off.
- NEVER use: "free", "guarantee", "act now", "limited time", "cheap",
  ALL CAPS words, multiple exclamation marks, emoji anywhere.
- NO markdown: no asterisks, no bullets, no bold, no dashes as list
  markers. Plain sentences only - like a real person typed it.
- Vary openings and sentence rhythm per lead - avoid template feel.
- Sound like a busy founder writing personally: short natural sentences,
  contractions ok (I'm, don't, you're), zero sales jargon.
- Subject line: plain and specific, e.g. "Question about {business} website"
  - never clickbait, never "opportunity", never their name + promo.
- No attachments, no HTML, no images. Plain text only.
- Read it back mentally: if it looks templated or AI-written, rewrite."""

def main(max_leads=10):
    files = sorted(LEADS.glob("enriched/*.jsonl"))
    if not files:
        print("No enriched leads yet. Run research_lead.py first.")
        return
    hot = []
    for fp in files:
        for line in fp.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            has_contact = (r.get("email") or r.get("phone")
                           or r.get("facebook") or r.get("instagram"))
            if r.get("score", 0) >= 4 and has_contact:
                hot.append(r)
    hot.sort(key=lambda x: (0 if not x.get("website") else 1, -x["score"]))
    hot = hot[:max_leads]
    print(f"{len(hot)} hot leads -> drafting (no-website first)...")
    drafts = []
    for r in hot:
        pitch = ("NO WEBSITE — pitch type B" if not r.get("website")
                 else f"WEBSITE PROBLEMS: {'; '.join(r['findings'][:3])}")
        prompt = (f"Business: {r['name']}\nCategory: {r['category']}\n"
                  f"Location: {r['address']}\nSite: {r.get('website') or 'NONE'}\n"
                  f"Facebook: {r.get('facebook','')} | Instagram: {r.get('instagram','')}\n"
                  f"{pitch}\nRating: {r.get('rating','')} | "
                  f"Email: {r.get('email','')} | Phone: {r.get('phone','')}\n\n"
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
    # register in state/drafts.json so gh_bot approvals reach outbox
    state_dir = ROOT / "state"; state_dir.mkdir(exist_ok=True)
    pend_path = state_dir / "drafts.json"
    pend = json.loads(pend_path.read_text()) if pend_path.exists() else {}
    dids = []
    for i, d in enumerate(drafts):
        did = f"pipe_{int(time.time())}_{i}"
        r = d["lead"]
        pend[did] = {
            "meta": f"email target={r.get('email') or r.get('phone') or ''}",
            "body": d["message"],
            "chat": CHAT,
            "to": r.get("email") or "",
            "lead": {"name": r.get("name"), "category": r.get("category"),
                     "website": r.get("website"), "address": r.get("address")},
        }
        dids.append(did)
    pend_path.write_text(json.dumps(pend))
    # send each draft to Telegram WITH approve/reject buttons
    for i, d in enumerate(drafts):
        r = d["lead"]
        did = dids[i]
        kb = json.dumps({"inline_keyboard": [[
            {"text": "✅ Approve", "callback_data": f"ap:{did}"},
            {"text": "❌ Reject", "callback_data": f"rj:{did}"}]]})
        data = urllib.parse.urlencode({
            "chat_id": CHAT,
            "text": (f"📋 DRAFT #{i+1} — {r['name']} ({r.get('category','')})\n"
                     f"{r.get('address','')}\n"
                     f"Problems: {'; '.join(r.get('findings',[])[:2]) or 'no website'}\n"
                     f"To: {r.get('email') or r.get('phone') or r.get('website','')}\n\n"
                     f"{d['message'][:1500]}\n\nApprove = queues for email send."),
            "reply_markup": kb}).encode()
        try:
            urllib.request.urlopen(urllib.request.Request(
                TG + "/sendMessage", data=data, headers=UA), timeout=30)
            time.sleep(0.4)
        except Exception as e:
            print("tg send fail:", e)
    print(f"Drafts saved -> {out}; {len(drafts)} approval cards sent to Telegram.")

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
