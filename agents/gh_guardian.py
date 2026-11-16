"""
GitHub Guardian — watches workflow failures and fixes what it can.

Runs inside GitHub Actions (has GITHUB_TOKEN automatically). Every 30
min it:
  1. SCANS recent failed/cancelled workflow runs via GitHub API.
  2. DIAGNOSES — downloads job logs, extracts the real error.
  3. ACTS:
     - transient failures (timeout, 429, runner lost) -> auto RE-RUN
     - recurring failure (>2x same workflow) -> queues a codegen job
       so Code Smith writes a fix
     - commit-state failures -> known pattern, just re-run
  4. REPORTS — memory lessons + Telegram alert with diagnosis.

This is the "external problems solve themselves" layer: agents see
GitHub-side failures even when everything local looks fine.

Env: GITHUB_TOKEN (auto), CF_*, TELEGRAM_* (or ROOT/.env fallback)
Usage: python agents/gh_guardian.py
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
for k in ("GITHUB_TOKEN", "GH_TOKEN", "CF_TOKEN", "CF_ACCOUNT_ID",
          "CF_KV_ID", "TELEGRAM_BOT_TOKEN", "TELEGRAM_USER_ID"):
    if os.environ.get(k):
        ENV[k] = os.environ[k]

GH_TOKEN = ENV.get("GITHUB_TOKEN") or ENV.get("GH_TOKEN", "")
REPO = "ojgauswami/shunyaAGI"
GH = f"https://api.github.com/repos/{REPO}"
H = {"Authorization": f"Bearer {GH_TOKEN}",
     "Accept": "application/vnd.github+json",
     "User-Agent": "shunya-guardian",
     "X-GitHub-Api-Version": "2022-11-28"}
CF_API = (f"https://api.cloudflare.com/client/v4/accounts/"
          f"{ENV.get('CF_ACCOUNT_ID', '')}"
          f"/storage/kv/namespaces/{ENV.get('CF_KV_ID', '')}")
TG = f"https://api.telegram.org/bot{ENV.get('TELEGRAM_BOT_TOKEN', '')}"
CHAT = ENV.get("TELEGRAM_USER_ID", "")
STATE = ROOT / "state" / "gh_guardian.json"
MAX_RERUN_PER_RUN = 2
FAIL_WINDOW_H = 12

TRANSIENT = ("timeout", "timed out", "429", "502", "503", "504",
             "runner", "lost communication", "rate limit")


def gh(path, method="GET", body=None):
    req = urllib.request.Request(
        GH + path, method=method,
        data=json.dumps(body).encode() if body else None,
        headers={**H, "Content-Type": "application/json"})
    try:
        r = urllib.request.urlopen(req, timeout=30)
        return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        return -1, str(e).encode()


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
    kv_put("memory", (mem + f"\n- {datetime.now(timezone.utc).isoformat()[:16]}"
                      f" [gh-guardian] {note}")[-8000:])


def get_log_tail(run_id):
    """Download run logs zip -> return last error-ish lines."""
    st, blob = gh(f"/actions/runs/{run_id}/logs")
    if st != 200:
        return ""
    try:
        import io, zipfile
        z = zipfile.ZipFile(io.BytesIO(blob))
        text = ""
        for n in z.namelist():
            if n.endswith(".txt"):
                text += z.read(n).decode("utf-8", "replace")[-4000:]
        # pull error lines
        lines = [l for l in text.splitlines()
                 if any(k in l.lower() for k in
                        ("error", "fail", "fatal", "exception", "##[error]"))]
        return "\n".join(lines[-8:])[:800]
    except Exception:
        return ""


def enqueue_fix(workflow, err):
    raw = kv_get("jobs")
    try:
        jobs = json.loads(raw) if raw else []
    except Exception:
        jobs = []
    if len(jobs) >= 10:
        return
    # don't spam — one fix request per workflow per 24h
    key = f"ghfix:{workflow}"
    if any(j.get("type") == "codegen" and key in (j.get("task") or "")
           for j in jobs):
        return
    jobs.append({"type": "codegen",
                 "task": (f"github-fix: workflow '{workflow}' keeps "
                          f"failing. Error: {err[:200]}. Inspect the "
                          f"workflow file and write a corrected version "
                          f"or a patch script."),
                 "at": datetime.now(timezone.utc).isoformat()[:16],
                 "by": "gh-guardian"})
    kv_put("jobs", json.dumps(jobs))


def main():
    st = {}
    if STATE.exists():
        try:
            st = json.loads(STATE.read_text())
        except Exception:
            pass
    rerun_count = st.get("rerun_count", 0)
    fail_counts = st.get("fail_counts", {})
    actions = []

    st_code, blob = gh(f"/actions/runs?per_page=15&status=failure")
    if st_code != 200:
        print("GH API fail", st_code)
        return
    runs = json.loads(blob).get("workflow_runs", [])
    # also cancelled
    st_code2, blob2 = gh("/actions/runs?per_page=15&status=cancelled")
    if st_code2 == 200:
        runs += json.loads(blob2).get("workflow_runs", [])

    now = datetime.now(timezone.utc).timestamp()
    seen = set()
    for r in runs:
        if r["id"] in seen:
            continue
        seen.add(r["id"])
        # only recent failures
        try:
            age_h = (now - datetime.fromisoformat(
                r["created_at"].replace("Z", "+00:00")).timestamp()) / 3600
        except Exception:
            continue
        if age_h > FAIL_WINDOW_H:
            continue
        name = r["name"]
        err = get_log_tail(r["id"])
        err_l = err.lower()
        transient = any(t in err_l for t in TRANSIENT) or \
            "commit state" in err_l or not err
        # count consecutive failures per workflow
        fail_counts[name] = fail_counts.get(name, 0) + 1

        if transient and rerun_count < MAX_RERUN_PER_RUN:
            rs, _ = gh(f"/actions/runs/{r['id']}/rerun", method="POST")
            if rs in (200, 201):
                rerun_count += 1
                actions.append(f"re-ran {name} (transient)")
                memory_add(f"auto re-ran '{name}' — transient failure")
                continue
        # recurring failure -> ask Code Smith for a fix
        if fail_counts.get(name, 0) >= 2:
            enqueue_fix(name, err or "unknown")
            actions.append(f"queued fix for {name} "
                           f"({fail_counts[name]}x failures)")
            memory_add(f"'{name}' failed {fail_counts[name]}x — "
                       f"escalated to Code Smith")
        elif not transient:
            tg_send(f"⚠️ GH GUARDIAN: '{name}' failed — "
                    f"{err[:200] or 'no log tail'}")

    # ---------- WHO WATCHES THE WATCHERS ----------
    # Guardian also guards itself: checks every critical workflow ran
    # within its expected interval; stale ones get auto-dispatched.
    # If Guardian itself failed last run, it can re-run itself via API.
    EXPECTED_MIN = {
        "Send Approved Outreach": 35, "Reply Monitor": 35,
        "Self-Heal Agent": 35, "The Warden (Meta-Agent)": 35,
        "Agent Job Dispatcher": 20, "GitHub Guardian": 35,
        "Lead Pipeline": 500, "The Council (Agent Deliberation)": 700,
    }
    try:
        st_ok, blob_ok = gh("/actions/runs?per_page=40")
        if st_ok == 200:
            all_runs = json.loads(blob_ok).get("workflow_runs", [])
            last_seen = {}
            for r in all_runs:
                if r["name"] not in last_seen and \
                        r["status"] == "completed":
                    last_seen[r["name"]] = r
            # find workflow ids for dispatch
            st_w, blob_w = gh("/actions/workflows?per_page=30")
            wf_ids = {}
            if st_w == 200:
                for w in json.loads(blob_w).get("workflows", []):
                    wf_ids[w["name"]] = w["id"]
            for wname, max_min in EXPECTED_MIN.items():
                lr = last_seen.get(wname)
                if not lr:
                    continue
                try:
                    age_min = (now - datetime.fromisoformat(
                        lr["created_at"].replace("Z", "+00:00"))
                        .timestamp()) / 60
                except Exception:
                    continue
                # stale if older than 2.5x expected interval
                if age_min > max_min * 2.5 and wname in wf_ids:
                    ds, _ = gh(f"/actions/workflows/{wf_ids[wname]}"
                               f"/dispatches", method="POST",
                               body={"ref": "main"})
                    if ds == 204:
                        actions.append(
                            f"revived stale '{wname}' "
                            f"(last run {age_min/60:.1f}h ago)")
                        memory_add(f"revived stale workflow '{wname}'")
    except Exception as e:
        print("watcher-check fail", e)

    # ---------- Cloud probe: worker alive? ----------
    try:
        import urllib.request as _u
        wr = _u.urlopen(_u.Request(
            "https://sunny-agi.shunyajd.workers.dev/",
            headers={"User-Agent": "Mozilla/5.0"}), timeout=15)
        if wr.status != 200:
            findings_note = f"worker returned {wr.status}"
            tg_send(f"⚠️ GH GUARDIAN: Cloudflare worker unhealthy "
                    f"({wr.status})")
    except Exception as e:
        tg_send(f"⚠️ GH GUARDIAN: Cloudflare worker UNREACHABLE — {e}")
        memory_add(f"worker unreachable: {e}")

    st["rerun_count"] = rerun_count
    st["fail_counts"] = fail_counts
    st["last_run"] = datetime.now(timezone.utc).isoformat()[:16]
    STATE.write_text(json.dumps(st, indent=2))

    if actions:
        tg_send("🛡 GH GUARDIAN\n" + "\n".join(f"• {a}" for a in actions))
    print(json.dumps({"scanned": len(runs), "actions": actions,
                      "fail_counts": fail_counts}, indent=2))


if __name__ == "__main__":
    main()
