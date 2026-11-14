"""
Shunya AGI — main agent bot.
Telegram long-polling + Groq brain + knowledge base + approval gate.
Zero external deps (stdlib only). Run: python shunya_bot.py
"""
import json, os, re, sys, time, urllib.request, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # E:\makingaiagents
KNOW = ROOT / "knowledge"
ENV = {}
for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        ENV[k.strip()] = v.strip()

TOKEN = ENV["TELEGRAM_BOT_TOKEN"]
ALLOWED = {int(x) for x in ENV["TELEGRAM_USER_ID"].split(",")}
GROQ_KEY = ENV["GROQ_API_KEY"]
API = f"https://api.telegram.org/bot{TOKEN}"
GROQ = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "openai/gpt-oss-120b"

HISTORY_FILE = ROOT / "memory" / "conversations.jsonl"
PENDING_FILE = ROOT / "memory" / "pending_approvals.json"
MEMORY_FILE = ROOT / "memory" / "agent_memory.md"
for p in (HISTORY_FILE.parent,):
    p.mkdir(exist_ok=True)

# ---------- Telegram helpers ----------
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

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

def edit(chat_id, msg_id, text):
    try:
        tg("editMessageText", chat_id=chat_id, message_id=msg_id, text=text[:4000])
    except Exception:
        pass

# ---------- Brain ----------
def load_knowledge():
    parts = []
    for f in ["icp.md", "outreach-timing.md", "sales-playbook.md"]:
        fp = KNOW / f
        if fp.exists():
            parts.append(f"--- {f} ---\n{fp.read_text(encoding="utf-8")[:6000]}")
    soul = Path(r"D:\hermes\SOUL.md")
    if soul.exists():
        parts.insert(0, soul.read_text(encoding="utf-8")[:3000])
    return "\n\n".join(parts)

def load_memory():
    if MEMORY_FILE.exists():
        return MEMORY_FILE.read_text(encoding="utf-8")[-4000:]
    return "(empty — start logging what works)"

def groq_chat(messages):
    body = json.dumps({
        "model": MODEL,
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 3000,
        "reasoning_effort": "low",
    }).encode()
    req = urllib.request.Request(GROQ, data=body, headers={
        "Authorization": f"Bearer {GROQ_KEY}",
        "Content-Type": "application/json",
        **UA,
    })
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.loads(r.read())
    return out["choices"][0]["message"]["content"]

SYSTEM = None
def system_prompt():
    global SYSTEM
    if SYSTEM is None:
        SYSTEM = (
            "You are Sunny, the main AI agent for a web/app studio run from "
            "Ahmedabad, India. You talk to your boss on Telegram.\n\n"
            "STYLE: text like a real person — short, 1-3 lines, no walls of "
            "text, no 'As an AI', no emoji spam. Hinglish ok if boss uses it.\n\n"
            "APPROVAL GATE (critical): whenever you produce a message meant "
            "for a client/prospect, wrap it EXACTLY like:\n"
            "[DRAFT channel=whatsapp|email|dm target=<who>]\n<the message>\n"
            "[/DRAFT]\nThen ask boss to approve. Never claim you sent "
            "anything — you only draft until boss approves.\n\n"
            "KNOWLEDGE BASE:\n" + load_knowledge() +
            "\n\nMEMORY (what worked before):\n" + load_memory()
        )
    return SYSTEM

# conversation history in memory (per chat)
chats = {}

def history(chat_id):
    if chat_id not in chats:
        chats[chat_id] = []
    return chats[chat_id]

def append_log(chat_id, role, text):
    with HISTORY_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"chat": chat_id, "role": role,
                            "text": text[:2000], "ts": time.time()}) + "\n")

def remember(text):
    with MEMORY_FILE.open("a", encoding="utf-8") as f:
        f.write(f"\n- {time.strftime('%Y-%m-%d %H:%M')} {text}\n")

# ---------- Draft/approval handling ----------
DRAFT_RE = re.compile(r"\[DRAFT\s+([^\]]*)\](.*?)\[/DRAFT\]", re.S)

def handle_drafts(chat_id, text):
    """Extract [DRAFT] blocks -> send each with approve/reject buttons."""
    drafts = DRAFT_RE.findall(text)
    clean = DRAFT_RE.sub("", text).strip()
    pending = {}
    if PENDING_FILE.exists():
        pending = json.loads(PENDING_FILE.read_text())
    for i, (meta, body) in enumerate(drafts):
        did = f"{int(time.time())}_{i}"
        pending[did] = {"meta": meta.strip(), "body": body.strip(),
                        "chat": chat_id, "status": "pending"}
        kb = [[{"text": "✅ Approve", "callback_data": f"ap:{did}"},
               {"text": "✏️ Edit", "callback_data": f"ed:{did}"},
               {"text": "❌ Reject", "callback_data": f"rj:{did}"}]]
        send(chat_id, f"📋 DRAFT ({meta.strip()})\n\n{body.strip()}\n\n"
                      f"Approve to queue for sending.", keyboard=kb)
    if PENDING_FILE.exists() or pending:
        PENDING_FILE.write_text(json.dumps(pending))
    return clean

# ---------- Commands ----------
def cmd_start(chat_id):
    send(chat_id,
         "Hey — Sunny here. 🤖\n\n"
         "I'm your main agent. Right now I can:\n"
         "• Chat & plan with you\n"
         "• Research leads & draft outreach (you approve before anything sends)\n"
         "• Track pipeline in memory\n\n"
         "Commands: /status /leads /remember <note> /memory\n"
         "Just talk to me normally.")

def cmd_status(chat_id):
    n_leads = 0
    leads_dir = ROOT / "leads"
    if leads_dir.exists():
        n_leads = len(list(leads_dir.glob("*.csv")))
    send(chat_id, f"Status: online ✅\nModel: Groq {MODEL}\n"
                  f"Lead files: {n_leads}\n"
                  f"Memory: {'yes' if MEMORY_FILE.exists() else 'empty'}")

def cmd_leads(chat_id, arg=""):
    leads_dir = ROOT / "leads"
    if not leads_dir.exists() or not list(leads_dir.glob("*.csv")):
        send(chat_id, "No leads yet — scraper not run. Say 'find leads' and "
                      "I'll prep the scrape commands.")
        return
    send(chat_id, "Lead files:\n" + "\n".join(
        f"• {p.name} ({p.stat().st_size//1024}KB)"
        for p in leads_dir.glob("*.csv")))

# ---------- Main loop ----------
def main():
    print("Shunya bot starting...", flush=True)
    offset = 0
    # resume offset
    try:
        offset = tg("getUpdates", offset=-1, timeout=0)["result"][-1]["update_id"] + 1
    except Exception:
        offset = 0
    print(f"Polling from offset {offset}", flush=True)
    while True:
        try:
            res = tg("getUpdates", offset=offset, timeout=30)
        except Exception as e:
            print("poll error:", e, flush=True)
            time.sleep(5)
            continue
        for upd in res.get("result", []):
            offset = upd["update_id"] + 1
            cb = upd.get("callback_query")
            if cb:
                handle_callback(cb)
                continue
            msg = upd.get("message") or upd.get("edited_message")
            if not msg:
                continue
            chat_id = msg["chat"]["id"]
            user_id = msg.get("from", {}).get("id")
            if user_id not in ALLOWED:
                send(chat_id, "Not authorized.")
                continue
            text = (msg.get("text") or "").strip()
            if not text:
                continue
            handle_text(chat_id, user_id, text)

def handle_text(chat_id, user_id, text):
    append_log(chat_id, "user", text)
    t = text.lower()
    if t.startswith("/start"):
        cmd_start(chat_id); return
    if t.startswith("/status"):
        cmd_status(chat_id); return
    if t.startswith("/leads"):
        cmd_leads(chat_id, text[6:].strip()); return
    if t.startswith("/remember"):
        note = text[9:].strip()
        remember(note)
        send(chat_id, f"Noted ✅\n{note}")
        return
    if t.startswith("/memory"):
        send(chat_id, "Memory so far:\n" + load_memory()[-3000:])
        return
    # typing indicator
    try:
        tg("sendChatAction", chat_id=chat_id, action="typing")
    except Exception:
        pass
    hist = history(chat_id)
    hist.append({"role": "user", "content": text})
    msgs = [{"role": "system", "content": system_prompt()}] + hist[-30:]
    try:
        reply = groq_chat(msgs)
    except Exception as e:
        send(chat_id, f"Brain error: {e}")
        return
    hist.append({"role": "assistant", "content": reply})
    append_log(chat_id, "assistant", reply)
    clean = handle_drafts(chat_id, reply)
    if clean:
        send(chat_id, clean)

def handle_callback(cb):
    qid = cb["id"]
    data = cb.get("data", "")
    chat_id = cb["message"]["chat"]["id"]
    msg_id = cb["message"]["message_id"]
    user_id = cb["from"]["id"]
    if user_id not in ALLOWED:
        tg("answerCallbackQuery", callback_query_id=qid, text="Not authorized")
        return
    pending = json.loads(PENDING_FILE.read_text()) if PENDING_FILE.exists() else {}
    kind, did = data.split(":", 1)
    item = pending.get(did)
    if not item:
        tg("answerCallbackQuery", callback_query_id=qid, text="Expired")
        return
    if kind == "ap":
        item["status"] = "approved"
        edit(chat_id, msg_id, f"✅ APPROVED — queued to send\n\n{item['body']}")
        tg("answerCallbackQuery", callback_query_id=qid, text="Approved")
    elif kind == "rj":
        item["status"] = "rejected"
        edit(chat_id, msg_id, f"❌ REJECTED\n\n{item['body']}")
        tg("answerCallbackQuery", callback_query_id=qid, text="Rejected")
    elif kind == "ed":
        item["status"] = "editing"
        tg("answerCallbackQuery", callback_query_id=qid,
           text="Reply with the edited version")
        pending[did]["editing"] = True
    PENDING_FILE.write_text(json.dumps(pending))
    remember(f"draft {did} ({item['meta']}): {kind}")

if __name__ == "__main__":
    main()
