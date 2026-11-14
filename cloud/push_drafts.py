"""
Push pending outreach drafts into Cloudflare Worker KV.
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

def kv_put(key, obj):
    body = json.dumps(obj).encode()
    req = urllib.request.Request(
        f"{API}/values/{urllib.parse.quote(key, safe='')}",
        data=body, method="PUT",
        headers={"Authorization": f"Bearer {TOKEN}",
                 "Content-Type": "text/plain"})
    urllib.request.urlopen(req, timeout=30)

def main():
    pend_path = STATE / "drafts.json"
    if not pend_path.exists():
        print("no drafts state"); return
    pend = json.loads(pend_path.read_text())
    n = 0
    for did, item in pend.items():
        kv_put(f"draft:{did}", item)
        n += 1
    print(f"pushed {n} drafts to worker KV")

if __name__ == "__main__":
    main()
