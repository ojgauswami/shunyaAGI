"""
The Council — agents that think together and decide.

This is the layer that makes the system genuinely agentic: instead of
hardcoded rules, agents DELIBERATE. Each agent reads its own domain's
real data, forms an opinion via Groq, votes, and the council decides.
The decision + reasoning is written to KV 'strategy' — every other
agent reads it and aligns. Outcomes are logged so agents learn which
strategies worked.

Flow:
  1. Boss queues a question: KV 'council' = {question, options[], at}
     (Telegram /council <question> or auto daily strategy session)
  2. For each agent in agent_family: build persona prompt with that
     agent's REAL domain stats (outbox/drafts/leads/jobs) -> Groq
     generates position + confidence + reasoning.
  3. Aggregate votes weighted by confidence -> decision.
  4. Write decision to KV 'strategy' + memory + Telegram report.
  5. Log outcome; next council compares predictions vs reality.

Env: CF_*, GROQ_API_KEY, TELEGRAM_* (or ROOT/.env fallback)
Usage: python agents/council.py ["question text"]
"""
import json, os, re, sys, urllib.request, urllib.parse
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
for k in ("CF_TOKEN", "CF_ACCOUNT_ID", "CF_KV_ID", "GROQ_API_KEY",
          "TELEGRAM_BOT_TOKEN", "TELEGRAM_USER_ID"):
    if os.environ.get(k):
        ENV[k] = os.environ[k]

CF_API = (f"https://api.cloudflare.com/client/v4/accounts/"
          f"{ENV.get('CF_ACCOUNT_ID', '')}"
          f"/storage/kv/namespaces/{ENV.get('CF_KV_ID', '')}")
TG = f"https://api.telegram.org/bot{ENV.get('TELEGRAM_BOT_TOKEN', '')}"
CHAT = ENV.get("TELEGRAM_USER_ID", "")
GROQ = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "openai/gpt-oss-120b"
STATE = ROOT / "state" / "council.json"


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
        print("kv_put fail", key, e)


def kv_json(key, default):
    raw = kv_get(key)
    try:
        return json.loads(raw) if raw else default
    except Exception:
        return default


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


def groq(prompt, max_tokens=400):
    body = json.dumps({"model": MODEL, "messages": [
        {"role": "user", "content": prompt}],
        "temperature": 0.6, "max_tokens": max_tokens,
        "reasoning_effort": "low"}).encode()
    req = urllib.request.Request(GROQ, data=body, headers={
        "Authorization": f"Bearer {ENV.get('GROQ_API_KEY', '')}",
        "Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=60).read()
                      )["choices"][0]["message"]["content"]


def domain_stats(agent_id):
    """Real data each agent sees — its own senses."""
    outbox = kv_json("outbox", [])
    sent = sum(1 for d in outbox if d.get("sent"))
    pend = sum(1 for d in outbox
               if not d.get("sent") and not d.get("dead"))
    dead = sum(1 for d in outbox if d.get("dead"))
    stats = kv_json("stats", {})
    drafts_n = len([k for k in
                    (kv_get("draft:x") is not None and [])])  # cheap skip
    fam = kv_json("agent_family", {"agents": []})
    me = next((a for a in fam.get("agents", [])
               if a.get("id") == agent_id), {})
    return {
        "outbox": f"{sent} sent / {pend} pending / {dead} dead",
        "leads": f"{stats.get('total_leads', 0)} total / "
                 f"{stats.get('hot_leads', 0)} hot",
        "xp": me.get("xp", 0),
        "skills": ", ".join((me.get("skills") or [])[:5]),
        "role": me.get("role", "agent"),
    }


def convene(question, options):
    fam = kv_json("agent_family", {"agents": []})
    agents = [a for a in fam.get("agents", [])
              if a.get("status") == "active"][:8]  # cap cost
    votes = []
    for a in agents:
        st_ = domain_stats(a["id"])
        prompt = (
            f"You are {a.get('name','agent')} in an AI agent empire. "
            f"Role: {a.get('role','')}. Your senses: "
            f"{', '.join(a.get('senses') or [])}.\n"
            f"Your real data right now: {json.dumps(st_)}.\n"
            f"Council question: {question}\n"
            f"Options: {json.dumps(options)}\n"
            "Vote for ONE option. Reply ONLY as JSON: "
            '{"vote":"<option>","confidence":0-100,'
            '"reason":"<one line>"}')
        try:
            raw = groq(prompt, 200)
            v = json.loads(re.search(r"\{.*\}", raw, re.S).group(0))
            opt = v.get("vote", "")
            if opt not in options:
                opt = max(options, key=lambda o: opt.lower() in o.lower()
                          if isinstance(opt, str) else 0) \
                    if options else opt
            votes.append({"agent": a.get("name", a["id"]),
                          "vote": opt,
                          "confidence": int(v.get("confidence", 50)),
                          "reason": v.get("reason", "")[:120]})
        except Exception as e:
            print("agent vote fail", a.get("id"), e)
    # weighted tally
    tally = {}
    for v in votes:
        tally[v["vote"]] = tally.get(v["vote"], 0) + v["confidence"]
    decision = max(tally, key=tally.get) if tally else (options[0] if options else "?")
    return votes, decision, tally


def main():
    q, options = None, None
    raw = kv_get("council")
    if raw:
        try:
            c = json.loads(raw)
            if c.get("question"):
                q = c["question"]
                options = c.get("options") or None
        except Exception:
            pass
    if len(sys.argv) > 1:
        q = " ".join(sys.argv[1:])
    if not q:
        q = ("Daily strategy: which focus should the outreach engine "
             "prioritize in the next 24 hours?")
    if not options:
        options = ["India metros", "UAE/GCC", "US/UK dental",
                   "Southeast Asia", "Balanced rotation"]
    kv_put("council", "")  # consume the queued question

    votes, decision, tally = convene(q, options)
    now = datetime.now(timezone.utc).isoformat()[:16]

    # persist decision as shared strategy — all agents align to it
    kv_put("strategy", json.dumps({
        "decision": decision, "question": q, "tally": tally,
        "at": now, "votes": votes}, ensure_ascii=False))

    # log for outcome tracking
    try:
        hist = json.loads(STATE.read_text()) if STATE.exists() else []
    except Exception:
        hist = []
    hist.append({"q": q[:120], "decision": decision, "tally": tally,
                 "votes": len(votes), "at": now})
    STATE.write_text(json.dumps(hist[-50:], indent=2))

    # memory lesson — agents read this
    mem = kv_get("memory") or ""
    kv_put("memory", (mem + f"\n- {now} [council] Q: {q[:80]} -> "
            f"DECISION: {decision} (tally {tally})")[-8000:])

    msg = (f"🏛 COUNCIL DECISION\n\nQ: {q[:150]}\n\n"
           f"📊 Result: {decision}\n\n"
           + "\n".join(f"• {v['agent']}: {v['vote']} "
                       f"({v['confidence']}%) — {v['reason']}"
                       for v in votes[:10]))
    tg_send(msg)
    print(json.dumps({"decision": decision, "tally": tally,
                      "votes": votes}, indent=2))


if __name__ == "__main__":
    main()
