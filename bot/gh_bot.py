"""
GitHub Actions bot — single-pass poller.
Runs every 15 min via cron: fetches pending Telegram updates,
replies via Groq, persists state in repo. Always-on, zero cost.
"""
import json, os, re, sys, time, urllib.request, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state"; STATE.mkdir(exist_ok=True)
KNOW = ROOT / "knowledge"

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
ALLOWED = int(os.environ["TELEGRAM_USER_ID"])
GROQ_KEY = os.environ["GROQ_API_KEY"]
API = f"https://api.telegram.org/bot{TOKEN}"
GROQ = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "openai/gpt-oss-120b"
UA = {"User-Agent": "Mozilla/5.0"}

def tg(method, **params):
    data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(f"{API}/{method}", data=data, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read())

def send(chat_id, text, keyboard=None):
    p = {"chat_id": chat_id, "text": text[:4000]}
    if keyboard:
        p["reply_markup"] = json.dumps({"inline_keyboard": keyboard})
    return tg("sendMessage", **p)

def load(name, default):
    p = STATE / name
    return json.loads(p.read_text()) if p.exists() else default

def save(name, obj):
    (STATE / name).write_text(json.dumps(obj))

# ---------- brain ----------
def load_knowledge():
    parts = []
    soul = Path("/home/runner/work/shunyaAGI/shunyaAGI/cloud/SOUL.md")
    # SOUL.md lives in cloud/ built worker; fallback: embed minimal persona
    for f in ["icp.md", "outreach-timing.md", "sales-playbook.md"]:
        fp = KNOW / f
        if fp.exists():
            parts.append(f"--- {f} ---\n{fp.read_text(encoding="utf-8")[:6000]}")
    return "\n\n".join(parts)

MEM_FILE = STATE / "agent_memory.md"
def memory():
    return MEM_FILE.read_text(encoding="utf-8")[-3000:] if MEM_FILE.exists() else "(empty)"

def groq(messages):
    body = json.dumps({"model": MODEL, "messages": messages,
                       "temperature": 0.7, "max_tokens": 3000,
                       "reasoning_effort": "low"}).encode()
    req = urllib.request.Request(GROQ, data=body, headers={
        "Authorization": f"Bearer {GROQ_KEY}", "Content-Type": "application/json", **UA})
    return json.loads(urllib.request.urlopen(req, timeout=60).read()
                      )["choices"][0]["message"]["content"]

SYSTEM = (
    "You are Sunny, main AI agent for a web/app studio in Ahmedabad, India. "
    "You talk to your boss on Telegram. TARGET: US/UK/EU businesses paying "
    "USD/EUR — website rescue $197 pilot.\n\n"
    "STYLE: real person texting — short, 1-3 lines, no 'As an AI', no emoji "
    "spam. Hinglish ok.\n\n"
    "APPROVAL GATE: for any client/prospect message wrap EXACTLY:\n"
    "[DRAFT channel=whatsapp|email|dm target=<who>]\n<message>\n[/DRAFT]\n"
    "Never claim you sent anything — you only draft until boss approves.\n\n"
    "KNOWLEDGE:\n" + load_knowledge() +
    "\n\nMEMORY:\n" + memory()
)

DRAFT_RE = re.compile(r"\[DRAFT\s+([^\]]*)\](.*?)\[/DRAFT\]", re.S)

def handle_drafts(chat_id, text):
    drafts = DRAFT_RE.findall(text)
    clean = DRAFT_RE.sub("", text).strip()
    pending = load("drafts.json", {})
    for i, (meta, body) in enumerate(drafts):
        did = f"{int(time.time())}_{i}"
        pending[did] = {"meta": meta.strip(), "body": body.strip(), "chat": chat_id}
        send(chat_id, f"📋 DRAFT ({meta.strip()})\n\n{body.strip()}\n\nApprove to queue.",
             keyboard=[[{"text": "✅ Approve", "callback_data": f"ap:{did}"},
                        {"text": "❌ Reject", "callback_data": f"rj:{did}"}]])
    save("drafts.json", pending)
    return clean

def main():
    offset = load("last_update.txt", 0)
    res = tg("getUpdates", offset=offset, timeout=0)
    updates = res.get("result", [])
    if not updates:
        print("no updates"); return
    new_offset = offset
    hist = load("history.json", {})
    drafts = load("drafts.json", {})
    for upd in updates:
        new_offset = upd["update_id"] + 1
        cb = upd.get("callback_query")
        if cb:
            if cb["from"]["id"] != ALLOWED:
                continue
            data = cb.get("data", ""); kind, _, did = data.partition(":")
            item = drafts.pop(did, None)
            if item:
                chat = item["chat"]; mid = cb["message"]["message_id"]
                if kind == "ap":
                    outbox = load("outbox.json", [])
                    outbox.append({**item, "approved": True})
                    save("outbox.json", outbox)
                    send(chat, f"✅ APPROVED — queued\n\n{item['body'][:500]}")
                else:
                    send(chat, f"❌ REJECTED\n\n{item['body'][:300]}")
            tg("answerCallbackQuery", callback_query_id=cb["id"], text="done")
            continue
        msg = upd.get("message") or {}
        chat_id = msg.get("chat", {}).get("id")
        uid = msg.get("from", {}).get("id")
        text = (msg.get("text") or "").strip()
        if uid != ALLOWED or not text:
            continue
        t = text.lower()
        if t.startswith("/start"):
            send(chat_id, "Hey — Sunny here (cloud mode ☁️). Chat, plan, research "
                          "leads, draft outreach — you approve everything. "
                          "/status /remember <note> /memory")
        elif t.startswith("/status"):
            send(chat_id, "Online ✅ cloud mode (GitHub Actions, ~15min latency)")
        elif t.startswith("/remember"):
            note = text[9:].strip()
            with MEM_FILE.open("a", encoding="utf-8") as f:
                f.write(f"\n- {time.strftime('%Y-%m-%d %H:%M')} {note}\n")
            send(chat_id, "Noted ✅")
        elif t.startswith("/memory"):
            send(chat_id, "Memory:\n" + memory()[-3000:])
        else:
            h = hist.setdefault(str(chat_id), [])
            h.append({"role": "user", "content": text})
            msgs = [{"role": "system", "content": SYSTEM}] + h[-20:]
            try:
                reply = groq(msgs)
            except Exception as e:
                reply = f"Brain error: {e}"
            h.append({"role": "assistant", "content": reply})
            hist[str(chat_id)] = h[-30:]
            clean = handle_drafts(chat_id, reply)
            if clean:
                send(chat_id, clean)
    save("last_update.txt", new_offset)
    save("history.json", hist)
    save("drafts.json", drafts)
    print(f"processed {len(updates)} updates, offset->{new_offset}")

if __name__ == "__main__":
    main()
