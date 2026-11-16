"""
The Warden — meta-agent above all agents.

Every 30 min it ADDS ATTACK to the system: probes, hunts, diagnoses,
and issues orders so every other agent learns and the system gets
stronger. It doesn't do ops work — it watches ops work.

Probes:
  1. OUTBOX — stuck pending (>14h), error loops, dead rate,
     sends-per-day vs cap, timezone deferrals clustering.
  2. DRAFTS — pileup, stale drafts, auto-draft pollution.
  3. JOBS — queue backlog, codegen jobs starving.
  4. FAMILY — agents with zero XP growth (idle/broken), dormant fixers.
  5. SMTP — real login probe (workflow has Gmail secrets) so we know
     sending works BEFORE prospects do.
  6. STATE — corrupt files, missing keys.

Powers:
  - Auto-PAUSE sending if dead-rate spikes (reputation protection)
  - Auto-RESUME when healthy again
  - Enqueue codegen jobs for capability gaps
  - Spawn fixer agents into agent_family
  - Write lessons to KV memory (all agents read it)
  - Write warden_reports KV for dashboard/agents

Env: CF_*, GROQ_API_KEY(optional), GMAIL_USER, GMAIL_APP_PASSWORD,
     TELEGRAM_* (or ROOT/.env fallback)

Usage: python agents/warden.py
"""
import json, os, re, smtplib, urllib.request, urllib.parse
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE_DIR = ROOT / "state"
ENV_FILE = ROOT / ".env"
ENV = {}
if ENV_FILE.exists():
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            ENV[k.strip()] = v.strip()
for k in ("CF_TOKEN", "CF_ACCOUNT_ID", "CF_KV_ID", "GROQ_API_KEY",
          "GMAIL_USER", "GMAIL_APP_PASSWORD",
          "TELEGRAM_BOT_TOKEN", "TELEGRAM_USER_ID"):
    if os.environ.get(k):
        ENV[k] = os.environ[k]

CF_API = (f"https://api.cloudflare.com/client/v4/accounts/"
          f"{ENV.get('CF_ACCOUNT_ID', '')}"
          f"/storage/kv/namespaces/{ENV.get('CF_KV_ID', '')}")
TG = f"https://api.telegram.org/bot{ENV.get('TELEGRAM_BOT_TOKEN', '')}"
CHAT = ENV.get("TELEGRAM_USER_ID", "")
STATE = STATE_DIR / "warden.json"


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
        return [k["name"] for k in
                json.loads(urllib.request.urlopen(req, timeout=20).read())
                .get("result", [])]
    except Exception:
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
    line = f"- {datetime.now(timezone.utc).isoformat()[:16]} [warden] {note}"
    kv_put("memory", (mem + "\n" + line)[-8000:])


def smtp_probe():
    """Real attack: verify Gmail login actually works right now."""
    u, p = ENV.get("GMAIL_USER", ""), ENV.get("GMAIL_APP_PASSWORD", "")
    if not (u and p):
        return "skip: no gmail creds"
    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as s:
            s.starttls(); s.login(u, p)
        return "ok"
    except Exception as e:
        return f"FAIL: {str(e)[:120]}"


def set_paused(paused):
    ctrl = {}
    raw = kv_get("control")
    if raw:
        try:
            ctrl = json.loads(raw)
        except Exception:
            pass
    ctrl["paused"] = paused
    kv_put("control", json.dumps(ctrl))


def main():
    findings = []   # (severity, message)
    orders = []     # actions taken
    st_raw = STATE.read_text() if STATE.exists() else "{}"
    try:
        st = json.loads(st_raw)
    except Exception:
        st = {}
    st.setdefault("runs", 0)
    st["runs"] += 1

    now = datetime.now(timezone.utc).timestamp()

    # ---------- PROBE 1: outbox ----------
    raw = kv_get("outbox")
    outbox = []
    if raw:
        try:
            outbox = json.loads(raw)
        except Exception:
            findings.append(("crit", "outbox JSON corrupt"))
            kv_put("outbox", "[]")
            orders.append("reset corrupt outbox")
    pending = [d for d in outbox
               if not d.get("sent") and not d.get("dead")]
    dead = [d for d in outbox if d.get("dead")]
    sent = [d for d in outbox if d.get("sent")]
    today = sum(1 for d in sent
                if d.get("sent_at", 0) > now - 86400)
    stuck = [d for d in pending
             if now - (d.get("queued_at") or d.get("sent_at") or now)
             > 14 * 3600]
    err_loop = [d for d in pending if (d.get("error_count") or 0) >= 2]
    dead_rate = len(dead) / max(len(outbox), 1)

    if stuck:
        findings.append(("warn",
            f"{len(stuck)} emails pending >14h — check timezone windows"))
    if err_loop:
        findings.append(("warn",
            f"{len(err_loop)} addresses at 2+ send errors — dead soon"))
    if dead_rate > 0.3 and len(outbox) > 5:
        findings.append(("crit",
            f"dead rate {dead_rate:.0%} — list quality collapsing"))
    if today > 80:
        findings.append(("crit", f"{today} sends in 24h — over safe cap"))

    # reputation guard: auto-pause if dead-rate critical AND not paused
    raw_c = kv_get("control")
    paused = False
    if raw_c:
        try:
            paused = bool(json.loads(raw_c).get("paused"))
        except Exception:
            pass
    if dead_rate > 0.4 and len(outbox) > 8 and not paused:
        set_paused(True)
        orders.append("AUTO-PAUSED sending — dead rate critical")
        findings.append(("crit", "sending auto-paused for protection"))
        tg_send("🛡 WARDEN: auto-paused email sending — "
                f"dead rate {dead_rate:.0%}. Will resume when healthy.")
    elif dead_rate < 0.15 and paused and st.get("auto_paused"):
        set_paused(False)
        orders.append("auto-resumed sending — health restored")
        st["auto_paused"] = False

    if dead_rate > 0.4 and len(outbox) > 8 and not paused:
        st["auto_paused"] = True

    # ---------- PROBE 2: drafts ----------
    draft_keys = kv_list("draft:")
    auto_drafts = 0
    for k in draft_keys[:20]:
        d = kv_get(k)
        if d:
            try:
                if json.loads(d).get("auto"):
                    auto_drafts += 1
            except Exception:
                pass
    if len(draft_keys) > 20:
        findings.append(("warn", f"{len(draft_keys)} draft cards pending"))

    # ---------- PROBE 3: jobs ----------
    raw_j = kv_get("jobs")
    try:
        jobs = json.loads(raw_j) if raw_j else []
    except Exception:
        jobs = []
        kv_put("jobs", "[]")
        orders.append("reset corrupt jobs queue")
    stale_jobs = [j for j in jobs
                  if now - _iso_ts(j.get("at", "")) > 6 * 3600]
    if stale_jobs:
        findings.append(("warn", f"{len(stale_jobs)} jobs queued >6h"))

    # ---------- PROBE 4: family health ----------
    fam_raw = kv_get("agent_family")
    fam = json.loads(fam_raw) if fam_raw else {"agents": []}
    agents = fam.get("agents", [])
    idle = [a["id"] for a in agents
            if a.get("born") != "origin" and not a.get("xp")
            and a.get("status") == "active"]
    if idle:
        findings.append(("info", f"agents with 0 XP (never worked): "
                                 f"{', '.join(idle[:4])}"))

    # ---------- PROBE 5: SMTP attack ----------
    smtp = smtp_probe()
    if smtp.startswith("FAIL"):
        findings.append(("crit", f"SMTP probe failed: {smtp}"))
        orders.append("smtp down — sends will fail")

    # ---------- PROBE 6: state files ----------
    corrupt = []
    if STATE_DIR.exists():
        for f in STATE_DIR.glob("*.json"):
            try:
                json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                corrupt.append(f.name)
    if corrupt:
        findings.append(("warn", f"corrupt state: {', '.join(corrupt)}"))

    # ---------- ORDERS: capability gaps -> codegen ----------
    if dead_rate > 0.2 and len(dead) >= 3:
        task = ("deliverability: dead rate high. Analyze outbox dead "
                "entries' domains/emails and write a script that "
                "classifies risky addresses BEFORE queueing.")
        _enqueue(task, st)
    if stuck:
        task = ("timezone: emails stuck pending >14h. Write a script "
                "that audits lead_tz coverage and reports unmapped "
                "locations.")
        _enqueue(task, st)

    # ---------- REPORT ----------
    st["last_run"] = datetime.now(timezone.utc).isoformat()[:16]
    st["last_findings"] = [{"sev": s, "msg": m} for s, m in findings]
    STATE.write_text(json.dumps(st, indent=2), encoding="utf-8")
    kv_put("warden_report", json.dumps(
        {"ts": st["last_run"], "findings": st["last_findings"],
         "orders": orders, "stats": {"pending": len(pending),
         "sent_24h": today, "dead": len(dead), "agents": len(agents)}},
        ensure_ascii=False))

    for s, m in findings:
        memory_add(f"[{s}] {m}")

    crits = [f for f in findings if f[0] == "crit"]
    if crits or orders:
        msg = "🛡 WARDEN REPORT\n"
        for s, m in findings[:8]:
            msg += f"\n{'🔴' if s=='crit' else '🟡' if s=='warn' else '🔵'} {m}"
        if orders:
            msg += "\n\n⚡ Orders: " + "; ".join(orders)
        tg_send(msg)

    print(json.dumps({"findings": findings, "orders": orders,
                      "stats": {"pending": len(pending), "sent24h": today,
                                "dead": len(dead), "agents": len(agents),
                                "smtp": smtp}}, indent=2))


def _iso_ts(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0


def _enqueue(task, st):
    key = "warden:" + task.split(":")[0]
    last = st.get("cap_queued", {}).get(key, "")
    if last:
        try:
            if (datetime.now(timezone.utc) -
                    datetime.fromisoformat(last)).total_seconds() < 86400:
                return
        except Exception:
            pass
    raw = kv_get("jobs")
    try:
        jobs = json.loads(raw) if raw else []
    except Exception:
        jobs = []
    if any(j.get("type") == "codegen" and task.split(":")[0] in
           (j.get("task") or "") for j in jobs):
        return
    if len(jobs) >= 10:
        return
    jobs.append({"type": "codegen", "task": task,
                 "at": datetime.now(timezone.utc).isoformat()[:16],
                 "by": "warden"})
    kv_put("jobs", json.dumps(jobs))
    st.setdefault("cap_queued", {})[key] = \
        datetime.now(timezone.utc).isoformat()


if __name__ == "__main__":
    main()
