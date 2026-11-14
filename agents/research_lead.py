"""
Lead researcher — takes scraped leads, visits each website,
detects problems, scores the lead, writes findings.
Output: leads/enriched/<source>.jsonl  +  leads/hot_leads.md
"""
import csv, json, re, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEADS = ROOT / "leads"
OUT = LEADS / "enriched"
OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def fetch(url, timeout=12):
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(400_000)
            return r.status, body.decode("utf-8", "ignore"), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, "", url
    except Exception:
        return 0, "", url

def audit_site(website):
    """Return dict of problems found. Score = pain signals."""
    findings = []
    score = 0
    if not website:
        return {"website": "", "score": 5, "findings": ["NO WEBSITE"],
                "pitch_hook": "no website — invisible on Google search"}
    url = website if website.startswith("http") else "https://" + website
    # a social-page URL is NOT a real website — they're invisible on Google
    if re.search(r"facebook\.com|instagram\.com|linktr\.ee|wa\.me|tiktok\.com",
                 url.lower()):
        return {"website": "", "score": 5,
                "findings": ["no real website — only a social media page"],
                "pitch_hook": "invisible on Google — only a social page",
                "social_only": True}
    status, html, final = fetch(url)
    if status == 0:
        findings.append("site unreachable/slow")
        score += 2
        return {"website": url, "score": score, "findings": findings,
                "pitch_hook": "website appears broken or dead"}
    low = html.lower()
    # mobile viewport
    if 'name="viewport"' not in low and "name='viewport'" not in low:
        findings.append("not mobile-friendly (no viewport)")
        score += 3
    # contact/booking path
    has_contact = bool(re.search(r"contact|booking|book now|schedule|appointment|quote", low))
    has_form = "<form" in low
    has_tel = bool(re.search(r'href="tel:|href=\'tel:', low))
    has_whatsapp = "wa.me" in low or "whatsapp" in low or "api.whatsapp" in low
    if not has_contact:
        findings.append("no contact/booking path")
        score += 3
    if has_contact and not (has_form or has_tel or has_whatsapp):
        findings.append("contact info hard to find")
        score += 2
    # ssl
    if url.startswith("http://") and "https://" + url[7:] == final:
        pass
    # outdated signals
    if re.search(r"copyright (19|20)0\d|copyright 201", low):
        findings.append("copyright year looks old")
        score += 1
    if "wordpress" in low and ("jquery-1." in low or "jquery-2." in low):
        findings.append("outdated WordPress/jQuery")
        score += 1
    # facebook pixel / ads = they spend on marketing
    ads = bool(re.search(r"fbq\(|connect.facebook.net|googletagmanager|gtag\(|doubleclick", low))
    if ads:
        score += 1  # budget signal (not a problem, but warm)
    hook = "; ".join(findings[:3]) if findings else "site works but could convert better"
    return {"website": url, "score": score, "findings": findings,
            "ads_running": ads, "pitch_hook": hook}

def main(csv_path):
    rows = list(csv.DictReader(open(csv_path, encoding="utf-8", errors="ignore")))
    print(f"{len(rows)} leads — auditing websites...")
    results = []
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(audit_site, r.get("website", "")): r for r in rows}
        for i, f in enumerate(futs):
            r = futs[f]
            try:
                audit = f.result()
            except Exception as e:
                audit = {"score": 0, "findings": [f"audit error {e}"], "pitch_hook": ""}
            rec = {
                "name": r.get("name", ""), "phone": r.get("phone", ""),
                "email": r.get("email", ""), "website": audit.get("website", r.get("website","")),
                "facebook": r.get("facebook", ""), "instagram": r.get("instagram", ""),
                "address": r.get("address", ""), "place_id": r.get("place_id", ""),
                "rating": r.get("rating", ""), "category": r.get("category", ""),
                "score": audit.get("score", 0), "findings": audit.get("findings", []),
                "pitch_hook": audit.get("pitch_hook", ""), "ads_running": audit.get("ads_running", False),
                "social_only": audit.get("social_only", False),
            }
            results.append(rec)
            if (i + 1) % 20 == 0:
                print(f"  {i+1}/{len(rows)}")
    results.sort(key=lambda x: -x["score"])
    out = OUT / (Path(csv_path).stem + ".jsonl")
    with out.open("w", encoding="utf-8") as f:
        for rec in results:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    # hot leads report
    hot = [r for r in results if r["score"] >= 3][:50]
    with (LEADS / "hot_leads.md").open("w", encoding="utf-8") as f:
        f.write(f"# Hot leads — {Path(csv_path).stem}\n\n")
        for r in hot:
            f.write(f"## {r['name']} (score {r['score']})\n")
            f.write(f"- site: {r['website']}\n- phone: {r['phone']}\n- email: {r['email']}\n")
            f.write(f"- category: {r['category']} | rating: {r['rating']}\n")
            f.write(f"- problems: {'; '.join(r['findings'])}\n\n")
    print(f"Done. {len(results)} audited, {len(hot)} hot -> {out}")
    print(f"Hot leads report: {LEADS/'hot_leads.md'}")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(LEADS / "leads.csv"))
