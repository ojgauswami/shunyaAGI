"""
Job/gig scanner — finds businesses actively asking for AI, automation,
chatbots, web apps. These are warm leads: budget + intent already exist.

Sources (all free, no login):
  - LinkedIn public guest jobs API (companies hiring AI/automation help)
  - RemoteOK API (contract/remote AI gigs)

Output: Telegram cards with the post link — you apply manually
(platforms ban automation; we just do the research + draft).

Usage: python job_scanner.py [max_cards]
Env: GROQ_API_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_USER_ID
State: state/job_seen.json (dedupe links), state/job_drafts.json
"""
import json, re, sys, time, urllib.request, urllib.parse
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state"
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
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 Chrome/120 Safari/537.36"}

QUERIES = [
    ("ai automation", "India"), ("chatbot developer", "India"),
    ("ai agent", "India"), ("workflow automation", "India"),
    ("web application developer", "India"),
    ("ai automation", "United Arab Emirates"),
    ("chatbot", "United States"),
    ("ai automation", "United Kingdom"),
]
WANT = re.compile(r"ai\b|artificial intelligence|automation|chatbot|"
                  r"ai agent|workflow|llm|gpt|machine learning|"
                  r"web app|web application|crm|chat bot", re.I)
SKIP = re.compile(r"senior|staff|principal|lead\b|manager|director|"
                  r"head of|intern|recruiter|sales|marketing manager|"
                  r"data scientist|ml engineer|research", re.I)

def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=30).read()

def linkedin_jobs():
    out = []
    for q, loc in QUERIES:
        url = ("https://www.linkedin.com/jobs-guest/jobs/api/"
               "seeMoreJobPostings/search?keywords="
               + urllib.parse.quote(q) + "&location="
               + urllib.parse.quote(loc) + "&start=0")
        try:
            html = fetch(url).decode("utf-8", "replace")
        except Exception as e:
            print("linkedin fail", q, loc, e); continue
        for m in re.finditer(
                r'href="(https://[^"]*?/jobs/view/[^"]+?)".*?'
                r'class="[^"]*base-search-card__title[^"]*"[^>]*>'
                r'\s*(.*?)\s*</', html, re.S):
            link = m.group(1).split("?")[0]
            title = re.sub(r"<[^>]+>|\s+", " ", m.group(2)).strip()
            # company + location from surrounding block
            seg = html[m.end():m.end() + 3000]
            comp = re.search(r'base-search-card__subtitle[^>]*>\s*'
                             r'<a[^>]*>(.*?)</a>', seg, re.S)
            locn = re.search(r'job-search-card__location[^>]*>\s*(.*?)\s*<',
                             seg, re.S)
            comp = re.sub(r"<[^>]+>|\s+", " ", comp.group(1)).strip() \
                if comp else ""
            out.append({"title": title, "company": comp,
                        "location": locn.group(1).strip() if locn else loc,
                        "url": link, "source": "linkedin"})
        time.sleep(1.5)   # be polite
    return out

def remoteok_jobs():
    out = []
    try:
        data = json.loads(fetch("https://remoteok.com/api?tag=contract"))
    except Exception as e:
        print("remoteok fail", e); return out
    for j in data[1:]:
        out.append({"title": j.get("position", ""),
                    "company": j.get("company", ""),
                    "location": "Remote",
                    "url": j.get("url", ""),
                    "source": "remoteok"})
    return out

def groq(prompt, max_tokens=400):
    body = json.dumps({"model": MODEL, "messages": [
        {"role": "system", "content":
         "You write short, human, non-salesy outreach notes. Max 60 words, "
         "plain text, no emoji, no markdown, no hype."},
        {"role": "user", "content": prompt}],
        "temperature": 0.7, "max_tokens": max_tokens,
        "reasoning_effort": "low"}).encode()
    req = urllib.request.Request(GROQ, data=body, headers={
        "Authorization": f"Bearer {ENV['GROQ_API_KEY']}",
        "Content-Type": "application/json", **UA})
    return json.loads(urllib.request.urlopen(req, timeout=60).read()
                      )["choices"][0]["message"]["content"]

def tg_card(text, link=None):
    data = {"chat_id": CHAT, "text": text[:4000], "parse_mode": "HTML"}
    if link:
        data["reply_markup"] = json.dumps({"inline_keyboard": [[
            {"text": "🔗 Open post", "url": link}]]})
    urllib.request.urlopen(urllib.request.Request(
        TG + "/sendMessage",
        data=urllib.parse.urlencode(data).encode(), headers=UA), timeout=30)

def main(max_cards=8):
    seen_p = STATE / "job_seen.json"
    seen = set(json.loads(seen_p.read_text()) if seen_p.exists() else [])
    jobs = linkedin_jobs() + remoteok_jobs()
    print(f"{len(jobs)} raw posts")
    fresh = []
    for j in jobs:
        if not j.get("url") or j["url"] in seen:
            continue
        t = j["title"]
        if not WANT.search(t) or SKIP.search(t):
            continue
        fresh.append(j)
    fresh = fresh[:max_cards]
    print(f"{len(fresh)} relevant fresh posts")
    sent = 0
    for j in fresh:
        seen.add(j["url"])
        try:
            note = groq(
                f"Job post: {j['title']} at {j['company']} ({j['location']})\n"
                f"Write a 2-3 sentence note I can send to the poster "
                f"pitching my AI/web automation services (Shunya InfoTech, "
                f"Ahmedabad). Human tone, mention I can show a quick free "
                f"demo for their use case. No money talk.")
        except Exception as e:
            note = f"(draft failed: {e})"
        card = (f"💼 <b>{j['title']}</b>\n"
                f"{j['company']} · {j['location']}\n"
                f"via {j['source']}\n\n"
                f"<i>Pitch angle:</i> {note}")
        try:
            tg_card(card, j["url"]); sent += 1
        except Exception as e:
            print("tg fail:", e)
        time.sleep(0.5)
    seen_p.write_text(json.dumps(sorted(seen)[-5000:]))
    print(f"Done: {sent} job cards sent")

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
