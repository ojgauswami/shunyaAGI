"""
Client hunter — finds BUYER REQUESTS on freelance platforms
(clients needing our services: custom web + AI automation).

Source: Freelancer.com public API (no login, real budgets).
Output: state/freelance_queue.jsonl — proposals ready to copy-paste.
A daily email digest sends the top picks to the boss's Gmail.
NO Telegram for this track — separate from client-outreach pipeline.

Usage: python client_hunter.py [max_props]
Env: GROQ_API_KEY (optional — falls back to template proposal)
"""
import json, re, sys, time, urllib.request, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state"
ENV = {}
ENV_FILE = ROOT / ".env"
if ENV_FILE.exists():
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1); ENV[k.strip()] = v.strip()
import os
if os.environ.get("GROQ_API_KEY"):
    ENV["GROQ_API_KEY"] = os.environ["GROQ_API_KEY"]

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 Chrome/120 Safari/537.36"}
GROQ = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "openai/gpt-oss-120b"

QUERIES = [
    "ai automation", "ai agent", "chatbot", "whatsapp bot",
    "telegram bot", "ai website", "custom website", "web application",
    "web scraping", "dashboard development", "crm software",
    "lead generation automation", "business automation",
    "ai integration", "chat bot", "automation expert",
]
SKIP = re.compile(r"excel|data entry|logo|graphic|video edit|voice over|"
                  r"translation|article|content writ|seo article|"
                  r"3d model|game|music|flutter|react native app",
                  re.I)
WANT = re.compile(r"ai\b|automation|chatbot|chat bot|agent|bot\b|"
                  r"website|web app|dashboard|crm|scraping|saas|"
                  r"software|system|platform|integrat", re.I)

def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=30).read()

def freelancer_projects():
    out = []
    for q in QUERIES:
        url = ("https://www.freelancer.com/api/projects/0.1/"
               "projects/active?query=" + urllib.parse.quote(q)
               + "&limit=12&job_details=true&compact=false")
        try:
            d = json.loads(fetch(url))
        except Exception as e:
            print("freelancer fail", q, e); continue
        for p in d.get("result", {}).get("projects", []):
            out.append(p)
        time.sleep(1.0)
    # dedupe by id
    seen, uniq = set(), []
    for p in out:
        pid = p.get("id")
        if pid and pid not in seen:
            seen.add(pid); uniq.append(p)
    return uniq

def groq_proposal(p):
    desc = re.sub(r"<[^>]+>", " ", p.get("description", ""))[:1200]
    budget = p.get("budget") or {}
    lo, hi = budget.get("minimum"), budget.get("maximum")
    prompt = (
        "Write a freelance proposal bid (~90 words, plain text, human tone, "
        "no emoji/markdown/hype, no money talk — they already set budget). "
        "Offer: custom web + AI automation studio (Shunya InfoTech, "
        "Ahmedabad, India). Mention I can build a quick free demo of the "
        "exact thing they need before they commit. One clear CTA: "
        "happy to jump on a quick call.\n\n"
        f"PROJECT: {p.get('title')}\nBUDGET: {lo}-{hi}\n"
        f"DESCRIPTION: {desc}\n\nWrite only the proposal text.")
    body = json.dumps({"model": MODEL, "messages": [
        {"role": "system", "content": "You write winning freelance "
         "proposals. Human, specific, confident, concise."},
        {"role": "user", "content": prompt}],
        "temperature": 0.7, "max_tokens": 400,
        "reasoning_effort": "low"}).encode()
    req = urllib.request.Request(GROQ, data=body, headers={
        "Authorization": f"Bearer {ENV['GROQ_API_KEY']}",
        "Content-Type": "application/json", **UA})
    return json.loads(urllib.request.urlopen(req, timeout=60).read()
                      )["choices"][0]["message"]["content"].strip()

def main(max_props=10):
    seen_p = STATE / "client_seen.json"
    seen = set(json.loads(seen_p.read_text()) if seen_p.exists() else [])
    q_p = STATE / "freelance_queue.jsonl"
    projects = freelancer_projects()
    print(f"{len(projects)} raw projects")
    cands = []
    for p in projects:
        pid = p.get("id")
        title = p.get("title", "")
        if not pid or str(pid) in seen:
            continue
        if SKIP.search(title) or not WANT.search(title):
            continue
        cands.append(p)
    # sort: bigger budgets first
    def bud(p):
        b = p.get("budget") or {}
        return (b.get("maximum") or b.get("minimum") or 0)
    cands.sort(key=bud, reverse=True)
    cands = cands[:max_props]
    print(f"{len(cands)} relevant new projects")
    n = 0
    with q_p.open("a", encoding="utf-8") as qf:
        for p in cands:
            seen.add(str(p["id"]))
            b = p.get("budget") or {}
            url = ("https://www.freelancer.com/projects/"
                   + (p.get("seo_url") or str(p["id"])))
            try:
                prop = groq_proposal(p) if ENV.get("GROQ_API_KEY") \
                    else "(no proposal — GROQ key missing)"
            except Exception as e:
                prop = f"(proposal failed: {e})"
            rec = {"ts": time.time(), "id": p["id"], "title": p["title"],
                   "budget_min": b.get("minimum"),
                   "budget_max": b.get("maximum"), "url": url,
                   "proposal": prop,
                   "desc": re.sub(r"<[^>]+>", " ",
                                  p.get("description", ""))[:600]}
            qf.write(json.dumps(rec) + "\n")
            n += 1
            time.sleep(0.4)
    seen_p.write_text(json.dumps(sorted(seen)[-8000:]))
    print(f"Done: {n} client requests queued with proposals")

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
