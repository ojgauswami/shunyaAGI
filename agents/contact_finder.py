"""
Contact finder — for leads with no email, hunt it down from legitimate
public sources, in order of reliability:

  1. Their own website (if any) — /contact, /about, mailto: links
  2. DuckDuckGo search — "business name" city -> snippets/directories
     often expose email or Facebook page
  3. Facebook page link discovery (stored for channel drafts)

Updates the enriched jsonl IN PLACE (adds email/facebook fields).
Dedupe via state/contact_searched.json so we never re-hunt same lead.

Usage: python agents/contact_finder.py [max_leads]
"""
import csv, json, re, sys, time, urllib.request, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEADS = ROOT / "leads"
STATE = ROOT / "state"; STATE.mkdir(exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0 Safari/537.36"}
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
JUNK = ("example.com", "sentry", "wixpress", "@2x", "@3x", ".png", ".jpg",
        ".webp", ".gif", "godaddy", "schema.org", "w3.org", "localhost",
        "email.com", "yourdomain", "domain.com", "sentry.io", "u003e",
        "duckduckgo.com", "duck.com", "gstatic", "google.com",
        "you@company", "test@", "admin@wix",
        "mail@mail", "@wix.com",
        "placeholder", "your-email", "abuse@", "postmaster@",
        "webmaster@", "noreply@", "no-reply@", "donotreply")


def fetch(url, timeout=15):
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "ignore")
    except Exception:
        return ""


PLACEHOLDER_LOCALS = {"you", "name", "your", "user", "email", "mail",
                      "test", "admin", "example", "sample"}

def clean_email(e):
    e = e.strip().strip(".,;:!?)\"'<>")
    el = e.lower()
    if len(e) > 60 or any(j in el for j in JUNK):
        return ""
    if el.endswith((".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")):
        return ""
    local = el.split("@", 1)[0]
    if local in PLACEHOLDER_LOCALS or local.startswith(("your", "email")):
        return ""
    return e


def emails_from(text):
    out = []
    for m in EMAIL_RE.finditer(text or ""):
        e = clean_email(m.group(0))
        if e and e not in out:
            out.append(e)
    return out


def site_emails(website):
    """Check homepage + common contact paths for mailto/email."""
    base = website if website.startswith("http") else "https://" + website
    found = []
    for path in ["", "/contact", "/contact-us", "/about", "/about-us"]:
        html = fetch(base.rstrip("/") + path)
        if not html:
            continue
        # mailto: links first (highest confidence)
        for m in re.finditer(r'mailto:([^"\'?]+)', html, re.I):
            e = clean_email(urllib.parse.unquote(m.group(1)))
            if e and e not in found:
                found.append(e)
        for e in emails_from(html):
            if e not in found:
                found.append(e)
        if found:
            break
        time.sleep(0.5)
    return found


def ddg_search(query):
    """Web search -> (emails_in_results, facebook_links).
    Bing RSS first (clean, rarely blocked), DDG lite as fallback."""
    emails, fbs = [], []
    # Bing RSS — structured, bot-friendly
    try:
        req = urllib.request.Request(
            "https://www.bing.com/search?format=rss&q="
            + urllib.parse.quote(query), headers=UA)
        xml = urllib.request.urlopen(req, timeout=20).read().decode(
            "utf-8", "ignore")
        for item in re.findall(r"<item>(.*?)</item>", xml, re.S):
            blob = item
            emails += emails_from(blob)
            fbs += re.findall(
                r"https?://(?:www\.)?facebook\.com/[A-Za-z0-9_.\-]+", blob)
        emails = [e for e in dict.fromkeys(emails)]
        fbs = [f.split("?")[0].rstrip("/") for f in dict.fromkeys(fbs)
               if not any(x in f for x in
                          ("sharer", "plugins", "tr", "login", "policies",
                           "dialog", "sharer.php"))]
        if emails or fbs:
            return emails, fbs
    except Exception:
        pass
    # DDG lite fallback
    html = fetch("https://lite.duckduckgo.com/lite/?q="
                 + urllib.parse.quote(query))
    if html and len(html) > 500:
        emails = emails_from(html)
        fbs = re.findall(r'https?://(?:www\.)?facebook\.com/[A-Za-z0-9_.\-]+',
                         html)
        fbs = [f.split("?")[0].rstrip("/") for f in dict.fromkeys(fbs)
               if not any(x in f for x in
                          ("sharer", "plugins", "tr", "login", "policies"))]
    return emails, fbs


def main(max_leads=15):
    files = sorted((LEADS / "enriched").glob("*.jsonl"),
                   key=lambda p: p.stat().st_mtime)  # newest by time
    if not files:
        print("no enriched leads"); return
    fp = files[-1]
    recs = [json.loads(l) for l in fp.read_text(encoding="utf-8").splitlines()]

    done_path = STATE / "contact_searched.json"
    done = set(json.loads(done_path.read_text())
               if done_path.exists() else [])

    targets = [r for r in recs
               if not r.get("email")
               and (r.get("name") or "")
               and f"{r.get('name')}|{r.get('address','')}" not in done]
    print(f"{len(targets)} leads need contact hunt (cap {max_leads})")

    found_email = found_fb = 0
    for r in targets[:max_leads]:
        name = r["name"]
        city = ""
        m = re.search(r"([A-Z][a-z]+(?:\s[A-Z][a-z]+)*),?\s*"
                      r"(?:[A-Z]{2}|USA|UK|UAE|Canada|Germany|Netherlands)",
                      r.get("address", ""))
        if m:
            city = m.group(1)
        elif r.get("address"):
            city = r["address"].split(",")[-1].strip()[:30]
        key = f"{name}|{r.get('address','')}"

        # 1) own website first
        if r.get("website") and "facebook" not in r["website"].lower() \
                and "instagram" not in r["website"].lower():
            for e in site_emails(r["website"]):
                r["email"] = e
                found_email += 1
                print(f"  site email: {name} -> {e}")
                break

        # 2) DuckDuckGo for the rest
        if not r.get("email"):
            q = f'"{name}" {city} contact email'
            emails, fbs = ddg_search(q)
            if emails:
                # prefer non-generic-looking first hit that's plausible
                r["email"] = emails[0]
                found_email += 1
                print(f"  ddg email: {name} -> {emails[0]}")
            if fbs and not r.get("facebook"):
                r["facebook"] = fbs[0]
                found_fb += 1
                print(f"  ddg fb: {name} -> {fbs[0]}")
            time.sleep(1.5)  # be polite

        done.add(key)

    fp.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in recs)
                  + "\n", encoding="utf-8")
    done_path.write_text(json.dumps(sorted(done)))
    print(f"Done: {found_email} emails found, {found_fb} FB pages added")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 15)
