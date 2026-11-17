"""
Self-heal agent — the system's immune system + reproduction layer.

Every run it:
  1. DIAGNOSES — scans KV outbox/drafts/state files for corruption,
     junk data, missing fields, stuck queues, dead letters.
  2. HEALS — auto-repairs what it safely can (fix subjects, drop junk
     emails, quarantine corrupt state, prune stale drafts).
  3. LEARNS — writes lessons to Sunny's KV memory so future runs and
     the boss agent know what broke and what fixed it.
  4. REPRODUCES — when a problem class persists or load crosses a
     threshold, it spawns a child "fixer" agent into the KV
     agent_family registry. Children own a watch domain and keep
     guarding it on every run. Family capped to avoid bloat.

Env: CF_TOKEN, CF_ACCOUNT_ID, CF_KV_ID, TELEGRAM_BOT_TOKEN,
     TELEGRAM_USER_ID (or ROOT/.env fallback)

Usage: python agents/self_heal.py
"""
import json, os, re, sys, urllib.request, urllib.parse
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE_DIR = ROOT / "state"
SELF_STATE = STATE_DIR / "self_heal.json"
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
UA = {"User-Agent": "Mozilla/5.0"}

MAX_FAMILY = 50

JUNK_LOCAL = ("you@", "your@", "name@", "email@", "test@", "admin@",
              "info@company", "user@domain", "example", "sentry",
              "wixpress", "@2x", "@3x", "schema.org", "google.com",
              "duckduckgo", "noreply", "no-reply", "donotreply",
              "mailer-daemon", "placeholder", "yourdomain",
              "company.com", "domain.com", "email.com")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

SEED_FAMILY = [
    {"id": "boss", "kingdom": "LEADDOMINION", "name": "Shunya (Boss)", "role": "Orchestrates all agents",
     "parent": None, "skills": ["strategy", "approval", "memory",
                                "dispatch", "planning"],
     "tools": ["telegram", "kv-memory", "job-queue", "workflow-triggers"],
     "permissions": ["approve", "pause", "dispatch", "remember"],
     "senses": ["outbox", "drafts", "replies", "jobs"],
     "alias": "boss", "quota": "unlimited",
     "watches": [], "born": "origin", "reason": "system founder",
     "status": "active"},
    {"id": "hunter", "kingdom": "WILDSCAPE", "name": "Lead Hunter", "role": "Scrapes 62 cities",
     "parent": "boss", "skills": ["scrape", "audit", "score",
                                   "geo-expansion"],
     "tools": ["overpass-api", "google-places", "osm", "geo-json"],
     "permissions": ["scrape-any-city", "enqueue-jobs"],
     "senses": ["leads", "city-rotation"],
     "alias": "hunter", "quota": "unlimited",
     "watches": ["leads"], "born": "origin", "reason": "acquisition",
     "status": "active"},
    {"id": "researcher", "kingdom": "DEEPWEB REALMS", "name": "Researcher", "role": "Website audits",
     "parent": "boss", "skills": ["audit", "pain-analysis",
                                   "competitor-scan"],
     "tools": ["http-fetch", "seo-check", "speed-test"],
     "permissions": ["fetch-public-web", "score-leads"],
     "senses": ["leads", "web-presence"],
     "alias": "researcher", "quota": "unlimited",
     "watches": ["leads"], "born": "origin", "reason": "qualification",
     "status": "active"},
    {"id": "writer", "kingdom": "VERBAL EMPIRES", "name": "Copywriter", "role": "Outreach messages",
     "parent": "boss", "skills": ["copy", "personalization",
                                   "multi-language"],
     "tools": ["groq-llm", "tone-engine", "market-playbooks"],
     "permissions": ["draft", "rewrite", "localize"],
     "senses": ["drafts", "reply-tone"],
     "alias": "writer", "quota": "unlimited",
     "watches": ["drafts"], "born": "origin", "reason": "messaging",
     "status": "active"},
    {"id": "sender", "kingdom": "OUTREACH REALM", "name": "Sender", "role": "Timezone-safe email",
     "parent": "boss", "skills": ["smtp", "localtime-gate",
                                   "deliverability"],
     "tools": ["gmail-smtp", "timezone-db", "retry-logic"],
     "permissions": ["send-email", "queue-outbox", "pause-resume"],
     "senses": ["outbox", "windows", "bounces"],
     "alias": "sender", "quota": "unlimited",
     "watches": ["outbox"], "born": "origin", "reason": "delivery",
     "status": "active"},
    {"id": "monitor", "kingdom": "SIGNAL SPIRE", "name": "Reply Monitor", "role": "Inbox watch",
     "parent": "boss", "skills": ["imap", "alerting",
                                   "sentiment-scan"],
     "tools": ["gmail-imap", "telegram-alerts"],
     "permissions": ["read-inbox", "alert-boss"],
     "senses": ["replies", "bounce-signals"],
     "alias": "monitor", "quota": "unlimited",
     "watches": ["replies"], "born": "origin", "reason": "response",
     "status": "active"},
    {"id": "scout", "kingdom": "FREELANCE FRONTIER", "name": "Client Scout", "role": "Freelancer.com intel",
     "parent": "boss", "skills": ["job-scan", "buyer-intel",
                                   "budget-filter"],
     "tools": ["freelancer-api", "rss", "regex-extract"],
     "permissions": ["scan-jobs", "rank-opportunities"],
     "senses": ["market-demand", "pricing-signals"],
     "alias": "scout", "quota": "unlimited",
     "watches": ["leads"], "born": "origin", "reason": "extra pipeline",
     "status": "active"},
    {"id": "healer", "kingdom": "SELF-REPAIR DOMAIN", "name": "Self-Heal", "role": "Immune system",
     "parent": "boss", "skills": ["diagnose", "repair", "learn",
                                   "reproduce"],
     "tools": ["kv-scan", "state-audit", "auto-fix", "family-registry"],
     "permissions": ["fix-data", "spawn-agents", "quarantine"],
     "senses": ["outbox", "drafts", "state", "corruption"],
     "alias": "healer", "quota": "unlimited",
     "watches": ["system"], "born": "origin", "reason": "self-defense",
     "status": "active"},
    {"id": "dispatcher", "kingdom": "EXECUTION ZONE", "name": "Dispatcher", "role": "Executes boss jobs",
     "parent": "boss", "skills": ["job-queue", "scrape-exec",
                                   "result-report"],
     "tools": ["kv-jobs", "subprocess", "telegram-report"],
     "permissions": ["run-scrapes", "clear-jobs"],
     "senses": ["jobs", "queue-depth"],
     "alias": "dispatcher", "quota": "unlimited",
     "watches": ["jobs"], "born": "origin", "reason": "agent freedom",
     "status": "active"},
    {"id": "warden", "kingdom": "OVERWATCH", "name": "The Warden", "role": "Meta-agent — attacks problems",
     "parent": "boss", "skills": ["probe", "diagnose", "defend",
                                   "command"],
     "tools": ["smtp-probe", "dead-rate-guard", "auto-pause",
               "capability-escalation", "family-audit"],
     "permissions": ["pause-system", "spawn-agents", "order-codegen",
                     "quarantine"],
     "senses": ["outbox", "drafts", "jobs", "family", "smtp", "state"],
     "alias": "warden", "quota": "unlimited",
     "watches": ["system"], "born": "origin", "reason": "meta-cognition",
     "status": "active"},
]

# CrewAI-style role boundaries (video 2): explicit "may NOT" constraints
# per agent — agents discuss freely but stay in their lane. Prevents
# scope creep (e.g., hunter never sends email, sender never scrapes).
BOUNDARIES = {
    "boss":       ["no-direct-send", "no-scrape", "no-credential-access"],
    "hunter":     ["no-email-send", "no-draft-write", "no-state-edit"],
    "researcher": ["no-email-send", "no-outreach-copy", "read-only-leads"],
    "writer":     ["no-send", "no-scrape", "no-inbox-access"],
    "sender":     ["no-scrape", "no-draft-write", "no-inbox-read"],
    "monitor":    ["no-send", "no-scrape", "alert-only"],
    "scout":      ["no-email-send", "no-client-contact", "intel-only"],
    "healer":     ["no-send", "no-client-contact", "no-credential-change"],
    "dispatcher": ["no-send", "no-draft-write", "jobs-only"],
    "warden":     ["no-send", "no-client-contact", "defend-only"],
}
for _a in SEED_FAMILY:
    _a.setdefault("boundaries", BOUNDARIES.get(_a["id"], ["stay-in-role"]))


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
        return True
    except Exception as e:
        print("kv_put fail", key, e)
        return False


def kv_list(prefix):
    try:
        req = urllib.request.Request(
            f"{CF_API}/keys?prefix={urllib.parse.quote(prefix)}&limit=100",
            headers={"Authorization": f"Bearer {ENV.get('CF_TOKEN', '')}"})
        data = json.loads(urllib.request.urlopen(req, timeout=20).read())
        return [k["name"] for k in data.get("result", [])]
    except Exception as e:
        print("kv_list fail", prefix, e)
        return []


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


def memory_add(note):
    mem = kv_get("memory") or ""
    line = f"- {datetime.now(timezone.utc).isoformat()[:16]} [self-heal] {note}"
    mem = (mem + "\n" + line)[-8000:]
    kv_put("memory", mem)


def load_self_state():
    if SELF_STATE.exists():
        try:
            return json.loads(SELF_STATE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"fixes": 0, "spawns": [], "last_alert": "", "seen_dead": [],
            "issue_streaks": {}, "cap_queued": {}}


def load_family():
    raw = kv_get("agent_family")
    fam = None
    if raw:
        try:
            fam = json.loads(raw)
        except Exception:
            fam = None
    if not fam or not fam.get("agents"):
        fam = {"agents": [dict(a) for a in SEED_FAMILY]}
    # migrate: enrich older agents with new persona fields
    seed_by_id = {a["id"]: a for a in SEED_FAMILY}
    changed = False
    for a in fam["agents"]:
        s = seed_by_id.get(a.get("id"))
        if not s:
            continue
        for fld in ("tools", "permissions", "senses", "alias", "quota", "kingdom"):
            if fld not in a:
                a[fld] = s.get(fld)
                changed = True
    # assign kingdoms to agents that lack them
    KNOWN_KINGDOMS = ["LEADDOMINION","WILDSCAPE","DEEPWEB REALMS","VERBAL EMPIRES","OUTREACH REALM","SIGNAL SPIRE","FREELANCE FRONTIER","SELF-REPAIR DOMAIN","EXECUTION ZONE","FIXER DOMAINS"]
    for i, a in enumerate(fam["agents"]):
        if "kingdom" not in a:
            a["kingdom"] = KNOWN_KINGDOMS[i % len(KNOWN_KINGDOMS)]
            changed = True
    # ensure new origin agents exist
    have = {a["id"] for a in fam["agents"]}
    for s in SEED_FAMILY:
        if s["id"] not in have:
            fam["agents"].append(dict(s))
            changed = True
    if changed:
        save_family(fam)
    return fam


def save_family(fam):
    kv_put("agent_family", json.dumps(fam, ensure_ascii=False))


def enqueue_codegen(task, st):
    """Ask Code Smith to write a new capability — the agent is
    literally hiring a code-writer when it can't do its job."""
    dom = task.split(":")[0]
    last = st.get("cap_queued", {}).get(dom, "")
    if last:
        try:
            if (datetime.now(timezone.utc) -
                    datetime.fromisoformat(last)).total_seconds() < 86400:
                return False  # already asked in last 24h
        except Exception:
            pass
    raw = kv_get("jobs")
    try:
        jobs = json.loads(raw) if raw else []
    except Exception:
        jobs = []
    if any(j.get("type") == "codegen" and dom in (j.get("task") or "")
           for j in jobs):
        return False
    if len(jobs) >= 10:
        return False
    jobs.append({"type": "codegen", "task": task,
                 "at": datetime.now(timezone.utc).isoformat()[:16],
                 "by": "self-heal-escalation"})
    kv_put("jobs", json.dumps(jobs))
    st.setdefault("cap_queued", {})[dom] = \
        datetime.now(timezone.utc).isoformat()
    return True


def spawn_agent(fam, agent_id, name, role, parent, skills, watch, reason):
    if any(a["id"] == agent_id for a in fam["agents"]):
        return None
    if len(fam["agents"]) >= MAX_FAMILY:
        return None
    child = {"id": agent_id, "name": name, "role": role, "parent": parent,
             "skills": skills, "watches": [watch],
             "born": datetime.now(timezone.utc).isoformat()[:16],
             "reason": reason, "status": "active"}
    fam["agents"].append(child)
    return child


# ---------------- diagnostics + healing ----------------

def check_outbox(fixes):
    raw = kv_get("outbox")
    if raw is None:
        return {"pending": 0, "dead": 0, "sent": 0, "issues": []}
    try:
        outbox = json.loads(raw)
    except Exception:
        fixes.append("outbox JSON corrupt — quarantined, reset to []")
        kv_put("outbox", "[]")
        return {"pending": 0, "dead": 0, "sent": 0, "issues": ["corrupt"]}
    pending = dead = sent = 0
    issues = []
    changed = False
    for d in outbox:
        to = (d.get("to") or "").strip().lower()
        if d.get("sent"):
            sent += 1
            continue
        if d.get("dead"):
            dead += 1
            continue
        # heal: bad recipient
        if not EMAIL_RE.fullmatch(to) or any(j in to for j in JUNK_LOCAL):
            d["dead"] = True
            d["dead_reason"] = "invalid/junk recipient"
            dead += 1
            changed = True
            issues.append(f"junk recipient removed: {to[:40]}")
            continue
        # heal: missing subject
        lead = d.get("lead") or {}
        body = (d.get("body") or "").strip()
        if not body:
            d["dead"] = True
            d["dead_reason"] = "empty body"
            dead += 1
            changed = True
            issues.append(f"empty body killed: {to[:40]}")
            continue
        if not (d.get("subject") or "").strip():
            first = body.splitlines()[0].strip().lstrip("Subject:").strip()
            d["subject"] = ("Quick question about " +
                            (lead.get("name") or "your business"))[:120]
            if first and len(first) > 8:
                d["body"] = "\n".join(body.splitlines()[1:]).strip() or body
            changed = True
            fixes.append(f"subject repaired: {to[:40]}")
        pending += 1
    if changed:
        kv_put("outbox", json.dumps(outbox, ensure_ascii=False))
    return {"pending": pending, "dead": dead, "sent": sent,
            "issues": issues}


def check_drafts(fixes):
    keys = kv_list("draft:")
    bad = 0
    for k in keys:
        raw = kv_get(k)
        if raw is None:
            continue
        try:
            d = json.loads(raw)
        except Exception:
            kv_put(k, "")  # corrupt draft — neutralize
            fixes.append(f"corrupt draft neutralized: {k}")
            bad += 1
            continue
        if not (d.get("name") or d.get("lead", {}).get("name")):
            kv_put(k, "")
            fixes.append(f"nameless draft removed: {k}")
            bad += 1
    return {"draft_keys": len(keys), "bad": bad}


def check_state_files(fixes):
    corrupt = []
    if STATE_DIR.exists():
        for f in STATE_DIR.glob("*.json"):
            try:
                json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                corrupt.append(f.name)
                try:
                    f.rename(f.with_suffix(".json.bak"))
                except Exception:
                    pass
                f.write_text("{}", encoding="utf-8")
                fixes.append(f"corrupt state quarantined: {f.name}")
    return {"corrupt": corrupt}


def check_recipients():
    raw = kv_get("recipients")
    try:
        return len(json.loads(raw)) if raw else 0
    except Exception:
        return 0


# ---------------- main ----------------

def main():
    fixes = []
    st = load_self_state()

    fam = load_family()
    if len(fam["agents"]) == len(SEED_FAMILY) and not kv_get("agent_family"):
        save_family(fam)

    ob = check_outbox(fixes)
    dr = check_drafts(fixes)
    sf = check_state_files(fixes)
    recips = check_recipients()

    issues = ob["issues"] + [f"corrupt state: {c}" for c in sf["corrupt"]]
    if dr["bad"]:
        issues.append(f"{dr['bad']} bad drafts cleaned")

    # ---- reproduction: spawn fixers when thresholds crossed ----
    spawned = []
    rules = [
        (ob["dead"] >= 3,
         "fixer-deliverability", "Deliverability Fixer",
         " Hunts bounce/dead patterns, protects sender reputation",
         "boss", ["bounce-analysis", "blocklist", "reputation"],
         "outbox", f"{ob['dead']} dead outbox entries"),
        (ob["pending"] > 25,
         "fixer-queue", "Queue Drainer",
         " Watches pending backlog, prioritizes hot leads",
         "sender", ["queue-triage", "prioritization"],
         "outbox", f"{ob['pending']} pending emails"),
        (dr["draft_keys"] > 15,
         "fixer-copydesk", "Copy Desk Chief",
         " Quality-checks drafts before they reach outbox",
         "writer", ["copy-qa", "tone", "compliance"],
         "drafts", f"{dr['draft_keys']} pending drafts"),
        (ob["sent"] > 0 and recips == 0,
         "fixer-inbox", "Inbox Guardian",
         " Ensures recipient list stays synced for reply watch",
         "monitor", ["recipient-sync", "imap-health"],
         "replies", "recipient list empty after sends"),
        (len(sf["corrupt"]) > 0,
         "fixer-state", "State Mechanic",
         " Guards state files against corruption",
         "boss", ["state-integrity", "backup"],
         "state", f"{len(sf['corrupt'])} corrupt state files"),
    ]
    for cond, aid, name, role, parent, skills, watch, reason in rules:
        if cond:
            child = spawn_agent(fam, aid, name, role, parent,
                                skills, watch, reason)
            if child:
                spawned.append(child["name"])
                memory_add(f"spawned child agent '{child['name']}' "
                           f"({child['id']}) — reason: {reason}")

    # ---- ecology: issue streaks -> hire code-writer -> retire idle ----
    domain_dirty = {
        "outbox": ob["dead"] > 0 or ob["pending"] > 25 or bool(ob["issues"]),
        "drafts": dr["bad"] > 0 or dr["draft_keys"] > 15,
        "state": bool(sf["corrupt"]),
        "replies": False, "jobs": False, "leads": False,
        "system": bool(sf["corrupt"]),
    }
    streaks = st.setdefault("issue_streaks", {})
    hired = []
    for dom, dirty in domain_dirty.items():
        streaks[dom] = streaks.get(dom, 0) + 1 if dirty else 0
        # agent can't solve it alone for 3 straight runs -> hire help
        if streaks[dom] >= 3:
            task = (f"{dom}: unresolved for {streaks[dom]} consecutive "
                    f"runs. Diagnose root cause and write a Python script "
                    f"that prevents or auto-fixes it. Context — outbox: "
                    f"{ob['sent']} sent/{ob['pending']} pending/"
                    f"{ob['dead']} dead, drafts: {dr['draft_keys']}, "
                    f"corrupt state: {len(sf['corrupt'])}")
            if enqueue_codegen(task, st):
                hired.append(dom)
                memory_add(f"escalated '{dom}' — hiring Code Smith "
                           f"to write a new capability")
    # evolution: no rest — clean domains become training grounds.
    # Agent uses idle cycles to upgrade its OWN tools via Code Smith.
    evolved = []
    XP_SKILLS = {10: "pattern-recognition", 25: "prediction",
                 50: "self-optimization", 100: "strategic-planning"}
    for a in fam["agents"]:
        watches = a.get("watches") or []
        dirty = any(domain_dirty.get(w, False) for w in watches) or \
            (not watches and any(domain_dirty.values()))
        if dirty:
            a["clean_runs"] = 0
            # XP: agent earns experience every run its domain has issues
            # it helps resolve (fixes already applied this run)
            if fixes:
                a["xp"] = a.get("xp", 0) + len(fixes)
        else:
            a["clean_runs"] = a.get("clean_runs", 0) + 1
            # every 3 clean runs -> agent trains: asks Code Smith to
            # write an UPGRADE for its own capability (max 1/day/agent)
            if a["clean_runs"] >= 3 and a["clean_runs"] % 3 == 0 \
                    and a.get("born") != "origin":
                aid = a["id"]
                key = f"evo:{aid}"
                last = st.get("cap_queued", {}).get(key, "")
                fresh = True
                if last:
                    try:
                        fresh = (datetime.now(timezone.utc) -
                                 datetime.fromisoformat(last)
                                 ).total_seconds() > 86400
                    except Exception:
                        fresh = True
                if fresh:
                    doms = ",".join(watches) or "general"
                    task = (f"upgrade:{aid}: agent '{a.get('name','?')}' "
                            f"owns domain(s) {doms} and has been clean "
                            f"for {a['clean_runs']} runs with "
                            f"{a.get('xp', 0)} XP. Write a Python script "
                            f"that IMPROVES this capability — e.g. better "
                            f"analysis, prediction, or automation for "
                            f"{doms}. Make it genuinely useful, stdlib+"
                            f"requests only, print results to stdout.")
                    if enqueue_codegen(task, st):
                        evolved.append(a.get("name", aid))
                        a["clean_runs"] = 0  # reset cycle after training
                        memory_add(f"agent '{a.get('name', aid)}' entered "
                                   f"training — evolving {doms} capability")
        # skill unlocks by XP
        xp = a.get("xp", 0)
        for thresh, sk in XP_SKILLS.items():
            if xp >= thresh and sk not in (a.get("skills") or []):
                a.setdefault("skills", []).append(sk)
                memory_add(f"agent '{a.get('name', a['id'])}' unlocked "
                           f"skill: {sk} (xp={xp})")
    if evolved or any(a.get("xp") for a in fam["agents"]):
        save_family(fam)

    if spawned or fixes or hired or evolved:
        save_family(fam)
        st["fixes"] += len(fixes)
        st["spawns"] = sorted(set(st["spawns"] + spawned + hired + evolved))

    # learnings to memory (bounded)
    for f_ in fixes[:5]:
        memory_add(f"fixed: {f_}")
    if ob["dead"]:
        memory_add(f"outbox health: {ob['sent']} sent / "
                   f"{ob['pending']} pending / {ob['dead']} dead")

    st["last_run"] = datetime.now(timezone.utc).isoformat()[:16]
    st["last_stats"] = {"sent": ob["sent"], "pending": ob["pending"],
                        "dead": ob["dead"], "drafts": dr["draft_keys"],
                        "family": len(fam["agents"])}
    SELF_STATE.write_text(json.dumps(st, indent=2), encoding="utf-8")

    # telegram report — only when something happened (throttled)
    msg = []
    if fixes:
        msg.append("🛠 SELF-HEAL fixes:\n" + "\n".join(f"• {f}" for f in fixes[:6]))
    if spawned:
        msg.append("🧬 New agents born:\n" + "\n".join(f"• {s}" for s in spawned))
    if hired:
        msg.append("💼 Hired help (Code Smith writing new tools):\n"
                   + "\n".join(f"• {h}" for h in hired))
    if evolved:
        msg.append("🧠 Agents training (evolving their tools):\n"
                   + "\n".join(f"• {e}" for e in evolved))
    if issues and not fixes:
        msg.append("⚠ SYSTEM:\n" + "\n".join(f"• {i}" for i in issues[:4]))
    if msg:
        tg_send("🛡 SELF-HEAL\n\n" + "\n\n".join(msg))

    print(json.dumps({"ok": True, "fixes": fixes, "spawned": spawned,
                      "family": len(fam["agents"]),
                      "stats": st["last_stats"]}, indent=2))


if __name__ == "__main__":
    main()
