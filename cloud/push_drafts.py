"""
Push pending outreach drafts into Cloudflare Worker KV.
- state/drafts.json   -> KV draft:<did>  (manual approval cards)
- state/auto_outbox.json -> appended into KV "outbox" (auto-approved,
  no-website leads only — internal gates already passed)

Run in GitHub Actions after draft_outreach.py.
Env: CF_TOKEN, CF_ACCOUNT_ID, CF_KV_ID
"""
import json, os, urllib.request, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state"
TOKEN = os.environ["CF_TOKEN"]
ACC = os.environ["CF_ACCOUNT_ID"]
KV = os.environ["CF_KV_ID"]
API = f"https://api.cloudflare.com/client/v4/accounts/{ACC}/storage/kv/namespaces/{KV}"

def kv_req(method, key, body=None):
    url = f"{API}/values/{urllib.parse.quote(key, safe='')}"
    req = urllib.request.Request(url, method=method, data=body,
        headers={"Authorization": f"Bearer {TOKEN}",
                 "Content-Type": "text/plain"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return 404, b""
        raise

def kv_get(key):
    st, raw = kv_req("GET", key)
    return json.loads(raw) if st == 200 and raw else None

def kv_put(key, obj):
    kv_req("PUT", key, json.dumps(obj).encode())

def main():
    # 1) manual drafts -> draft:<did> keys
    pend_path = STATE / "drafts.json"
    n = 0
    if pend_path.exists():
        for did, item in json.loads(pend_path.read_text()).items():
            kv_put(f"draft:{did}", item)
            n += 1
    # 2) auto-approved -> outbox array (CONSUME entries once pushed,
    #    otherwise they'd re-queue forever after KV prune)
    auto_path = STATE / "auto_outbox.json"
    added = 0
    if auto_path.exists():
        autos = json.loads(auto_path.read_text())
        outbox = kv_get("outbox") or []
        existing = {(d.get("to"), d.get("body", "")[:80]) for d in outbox}
        leftover = []
        changed = False
        for a in autos:
            sig = (a.get("to"), a.get("body", "")[:80])
            if sig in existing:
                changed = True   # already queued/sent — drop local copy
                continue
            try:
                outbox.append(a)
                existing.add(sig)
                added += 1
                changed = True
            except Exception:
                leftover.append(a)
        if added or changed:
            kv_put("outbox", outbox)
        if changed:
            auto_path.write_text(json.dumps(leftover))
    print(f"pushed {n} manual drafts, auto-queued {added} to outbox")

if __name__ == "__main__":
    main()
