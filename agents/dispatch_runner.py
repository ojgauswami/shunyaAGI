"""
Job dispatcher — gives agents real freedom of action.

The boss (or any authorized agent) queues jobs into KV 'jobs' via
Telegram commands like /scan <city>. This runner executes them:
  - scan  -> runs osm_scraper.py for that city (full pipeline
             continues via lead-pipeline state files)

Runs every 15 min via agent-dispatch.yml. Max 2 jobs per run so a
burst can't hammer Overpass.

Env: CF_TOKEN, CF_ACCOUNT_ID, CF_KV_ID, TELEGRAM_BOT_TOKEN,
     TELEGRAM_USER_ID (or ROOT/.env fallback)
"""
import json, os, subprocess, sys, urllib.request, urllib.parse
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
MAX_PER_RUN = 4
CATS = ("dentist,lawyer,real_estate,salon,gym,accountant,"
        "chiropractor,veterinary,physiotherapist,photographer")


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


def run_scan(city):
    """Execute a real scrape for the requested city."""
    print(f"[dispatch] scanning: {city}")
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", "agents/osm_scraper.py",
         city, CATS],
        cwd=str(ROOT), capture_output=True, text=True, timeout=900)
    out = (proc.stdout or "") + (proc.stderr or "")
    m = None
    for line in out.splitlines()[::-1]:
        if "Saved" in line or "leads" in line.lower():
            m = line.strip()
            break
    return proc.returncode == 0, (m or out.strip().splitlines()[-1]
                                  if out.strip() else "no output")[-200:]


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
    if not jobs:
        return

    # only consume scan jobs — leave codegen/other types for their owners
    scans = [j for j in jobs if j.get("type") == "scan" and j.get("city")]
    others = [j for j in jobs if j not in scans]
    if not scans:
        kv_put("jobs", json.dumps(jobs))  # rewrite unchanged, keep queue intact
        print("no scan jobs")
        return

    done, failed = [], []
    batch = scans[:MAX_PER_RUN]
    for job in batch:
        ok, info = run_scan(job["city"])
        (done if ok else failed).append(f"{job['city']}: {info}")
        try:
            from trace import trace
            trace("dispatcher", "scan-done" if ok else "scan-fail",
                  city=job["city"], info=str(info)[:200])
        except Exception:
            pass

    remaining_scans = scans[MAX_PER_RUN:]
    kv_put("jobs", json.dumps(others + remaining_scans))

    if done or failed:
        msg = "🎯 DISPATCH RESULTS\n"
        for d in done:
            msg += f"\n✅ {d}"
        for f in failed:
            msg += f"\n❌ {f}"
        if remaining_scans:
            msg += f"\n\n⏳ {len(remaining_scans)} scan jobs still queued"
        tg_send(msg)

    print(json.dumps({"done": done, "failed": failed,
                      "remaining": len(remaining_scans),
                      "other_jobs_kept": len(others)}, indent=2))


if __name__ == "__main__":
    main()
