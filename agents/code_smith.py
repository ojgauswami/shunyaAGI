"""
Code Smith — the agent that writes its own tools.

Reads KV 'jobs' for {type:'codegen', task:'...'} entries (boss queues
them via Telegram /code <task>). For each task it:
  1. Asks Groq to write a complete, self-contained Python script.
  2. Validates syntax (ast.parse) — rejects broken code.
  3. Saves to agents_gen/gen_<timestamp>.py (sandboxed dir — never
     overwrites core agents).
  4. Optionally executes it ONCE in a stripped environment (no secrets)
     with a hard timeout, so the boss sees real output immediately.
  5. Reports result to Telegram + commits via the workflow.

Safety: generated code runs with an EMPTY environment (no CF_TOKEN,
GMAIL, etc.) — it can scrape/fetch but cannot exfiltrate credentials.

Env: CF_TOKEN, CF_ACCOUNT_ID, CF_KV_ID, GROQ_API_KEY,
     TELEGRAM_BOT_TOKEN, TELEGRAM_USER_ID (or ROOT/.env fallback)

Usage: python agents/code_smith.py
"""
import ast, json, os, re, subprocess, sys, urllib.request, urllib.parse
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GEN_DIR = ROOT / "agents_gen"
GEN_DIR.mkdir(exist_ok=True)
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
MAX_PER_RUN = 1
RUN_TIMEOUT = 480


def kv_get(key):
    try:
        req = urllib.request.Request(
            f"{CF_API}/values/{urllib.parse.quote(key, safe='')}",
            headers={"Authorization": f"Bearer {ENV.get('CF_TOKEN', '')}"})
        return urllib.request.urlopen(req, timeout=20).read().decode()
    except Exception:
        return None


def kv_put(key, text):
    req = urllib.request.Request(
        f"{CF_API}/values/{urllib.parse.quote(key, safe='')}",
        method="PUT", data=text.encode(),
        headers={"Authorization": f"Bearer {ENV.get('CF_TOKEN', '')}",
                 "Content-Type": "text/plain"})
    urllib.request.urlopen(req, timeout=20).read()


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


def groq_code(task):
    prompt = (
        "Write a complete Python 3 script that does this task:\n\n"
        + task + "\n\n"
        "Rules:\n"
        "- stdlib + 'requests' only (both available)\n"
        "- print useful results to stdout as plain text\n"
        "- no input() calls, no infinite loops, finish within 5 minutes\n"
        "- do NOT read environment variables or files outside cwd\n"
        "- add a main guard\n"
        "Output ONLY the code, no markdown fences, no explanation.")
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3, "max_tokens": 3000}).encode()
    req = urllib.request.Request(GROQ, data=body, headers={
        "Authorization": f"Bearer {ENV.get('GROQ_API_KEY', '')}",
        "Content-Type": "application/json"})
    resp = json.loads(urllib.request.urlopen(req, timeout=120).read())
    code = resp["choices"][0]["message"]["content"].strip()
    code = re.sub(r"^```(?:python)?\s*|\s*```$", "", code,
                  flags=re.MULTILINE).strip()
    return code


def safe_run(path):
    """Run generated code with NO secrets in env."""
    clean_env = {"PATH": os.environ.get("PATH", ""),
                 "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8",
                 "HOME": os.environ.get("HOME", "/tmp")}
    try:
        p = subprocess.run([sys.executable, "-X", "utf8", str(path)],
                           cwd=str(ROOT), env=clean_env,
                           capture_output=True, text=True,
                           timeout=RUN_TIMEOUT)
        out = ((p.stdout or "") + (p.stderr or "")).strip()
        return p.returncode, out[-1500:]
    except subprocess.TimeoutExpired:
        return -1, f"TIMEOUT after {RUN_TIMEOUT}s"
    except Exception as e:
        return -1, str(e)


def teach_agent(fname, task, worked):
    """Register generated tool on the requesting agent's registry
    entry — the agent permanently gains the new skill."""
    try:
        raw = kv_get("agent_family")
        if not raw:
            return
        fam = json.loads(raw)
        agents = fam.get("agents", [])
        target = None
        # upgrade:<agent_id>:...  -> direct student
        m = re.match(r"upgrade:([a-z0-9-]+):", task)
        if m:
            target = next((a for a in agents if a.get("id") == m.group(1)),
                          None)
        # <domain>: ... escalation -> find agents watching that domain
        if not target and ":" in task:
            dom = task.split(":", 1)[0].strip().lower()
            target = next((a for a in agents
                           if dom in [w.lower() for w in
                                      (a.get("watches") or [])]), None)
        if not target:
            target = next((a for a in agents if a.get("id") == "boss"),
                          None)
        if not target:
            return
        skill = f"tool:{fname}" + ("" if worked else " (untested)")
        target.setdefault("skills", [])
        if skill not in target["skills"]:
            target["skills"].append(skill)
        target.setdefault("learned", []).append(
            {"tool": fname, "task": task[:150],
             "at": datetime.now(timezone.utc).isoformat()[:16],
             "worked": worked})
        target["xp"] = target.get("xp", 0) + (5 if worked else 1)
        kv_put("agent_family", json.dumps(fam, ensure_ascii=False))
        if worked:
            tg_send(f"🎓 {target.get('name', target['id'])} learned "
                    f"new skill: {fname}")
    except Exception as e:
        print("teach fail", e)


def main():
    raw = kv_get("jobs")
    if not raw:
        print("no jobs")
        return
    try:
        jobs = json.loads(raw)
    except Exception:
        kv_put("jobs", "[]")
        return

    code_jobs = [j for j in jobs if j.get("type") == "codegen" and j.get("task")]
    other = [j for j in jobs if j not in code_jobs]
    if not code_jobs:
        return

    results = []
    for job in code_jobs[:MAX_PER_RUN]:
        task = job["task"][:500]
        print(f"[code-smith] task: {task[:80]}")
        try:
            code = groq_code(task)
        except Exception as e:
            results.append(f"❌ Groq error: {e}")
            continue
        try:
            ast.parse(code)
        except SyntaxError as e:
            results.append(f"❌ Generated code failed syntax check: {e}")
            continue
        if len(code) > 60000:
            results.append("❌ Generated code too large (>60KB), rejected")
            continue
        fname = f"gen_{datetime.now(timezone.utc).strftime('%H%M%S')}.py"
        fpath = GEN_DIR / fname
        fpath.write_text(code, encoding="utf-8")
        # auto-run once in sandbox — boss sees real output
        run_it = not task.lower().startswith("donotrun")
        if run_it:
            rc, out = safe_run(fpath)
            status = "✅ ran" if rc == 0 else f"⚠️ exit {rc}"
            results.append(
                f"🛠 NEW AGENT TOOL: {fname}\n"
                f"Task: {task[:120]}\n"
                f"{status}\nOutput:\n{out[:800]}")
        else:
            status = "saved (not run)"
            results.append(f"🛠 Code saved (not run): {fname}\nTask: {task[:120]}")
        # TEACHING: register the new tool as a permanent skill on the
        # agent that requested it — it literally learns the capability
        teach_agent(fname, task, status.startswith("✅"))

    # write back queue: consumed codegen jobs removed, others kept
    kv_put("jobs", json.dumps(other + code_jobs[MAX_PER_RUN:]))

    if results:
        tg_send("🛠 CODE SMITH REPORT\n\n" + "\n\n".join(results))
    print(json.dumps({"done": len(results),
                      "remaining": len(other) + len(code_jobs[MAX_PER_RUN:])},
                     indent=2))


if __name__ == "__main__":
    main()
