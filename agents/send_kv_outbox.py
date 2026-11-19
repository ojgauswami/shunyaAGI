"""
Send approved outreach emails — reads worker KV 'outbox', sends via Gmail
SMTP, removes sent items. Runs on schedule in GitHub Actions (no Telegram
needed — pure cloud).

Env: CF_TOKEN, CF_ACCOUNT_ID, CF_KV_ID, GMAIL_USER, GMAIL_APP_PASSWORD
"""
import json, os, re, smtplib, time, urllib.request, urllib.parse
from datetime import datetime
try:
    from zoneinfo import ZoneInfo
except ImportError:
    ZoneInfo = None
try:
    from trace import trace
except Exception:
    def trace(*a, **k): pass

EVALS = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "..", "state", "evals.jsonl")


def eval_draft(d, to):
    """Harness 'evals' pillar — score outgoing draft quality so reply
    outcomes can later be correlated with message quality (video 1)."""
    s, reasons = 50, []
    body = d.get("body") or ""
    subj = (d.get("subject") or "").strip()
    name = ((d.get("lead") or {}).get("name") or "").split()
    first = name[0].lower() if name else ""
    if first and len(first) > 2 and first in body.lower():
        s += 15; reasons.append("personalized-name")
    if "?" in body:
        s += 10; reasons.append("question-cta")
    if 150 <= len(body) <= 1600:
        s += 10; reasons.append("length-ok")
    elif len(body) < 80:
        s -= 15; reasons.append("too-short")
    if subj and len(subj) <= 90:
        s += 10; reasons.append("subject-ok")
    if d.get("agent"):
        s += 5; reasons.append("agent-tagged")
    return {"score": max(0, min(100, s)), "reasons": reasons,
            "to": to, "at": time.time()}


def log_eval(ev):
    try:
        os.makedirs(os.path.dirname(EVALS), exist_ok=True)
        with open(EVALS, "a", encoding="utf-8") as f:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")
    except Exception:
        pass

# city substring (lowercase) -> IANA timezone, for our scrape rotation
CITY_TZ = {
    "austin": "America/Chicago", "denver": "America/Denver",
    "nashville": "America/Chicago", "tampa": "America/New_York",
    "columbus": "America/New_York", "raleigh": "America/New_York",
    "charlotte": "America/New_York", "portland": "America/Los_Angeles",
    "phoenix": "America/Phoenix", "kansas city": "America/Chicago",
    "london": "Europe/London", "manchester": "Europe/London",
    "berlin": "Europe/Berlin", "amsterdam": "Europe/Amsterdam",
    "dubai": "Asia/Dubai", "toronto": "America/Toronto",
    # India campaign cities
    "ahmedabad": "Asia/Kolkata", "delhi": "Asia/Kolkata",
    "mumbai": "Asia/Kolkata", "bangalore": "Asia/Kolkata",
    "bengaluru": "Asia/Kolkata", "pune": "Asia/Kolkata",
    "chennai": "Asia/Kolkata", "hyderabad": "Asia/Kolkata",
    "kolkata": "Asia/Kolkata", "gurgaon": "Asia/Kolkata",
    "gurugram": "Asia/Kolkata", "noida": "Asia/Kolkata",
    # GCC / Middle East
    "abu dhabi": "Asia/Dubai", "business bay": "Asia/Dubai",
    "doha": "Asia/Qatar", "riyadh": "Asia/Riyadh",
    "jeddah": "Asia/Riyadh", "saudi": "Asia/Riyadh",
    # East / SE Asia
    "singapore": "Asia/Singapore", "kuala lumpur": "Asia/Kuala_Lumpur",
    "jakarta": "Asia/Jakarta", "manila": "Asia/Manila",
    "ho chi minh": "Asia/Ho_Chi_Minh", "hanoi": "Asia/Ho_Chi_Minh",
    # Oceania
    "sydney": "Australia/Sydney", "melbourne": "Australia/Melbourne",
    "brisbane": "Australia/Brisbane", "perth": "Australia/Perth",
    # Africa
    "nairobi": "Africa/Nairobi", "lagos": "Africa/Lagos",
    # Central Asia
    "tashkent": "Asia/Tashkent", "almaty": "Asia/Almaty",
    # Latin America
    "sao paulo": "America/Sao_Paulo", "rio de janeiro": "America/Sao_Paulo",
    "mexico city": "America/Mexico_City", "guadalajara": "America/Mexico_City",
    "bogota": "America/Bogota", "buenos aires": "America/Argentina/Buenos_Aires",
}
# US state -> timezone (name or postal abbr), for leads outside our cities
US_STATE_TZ = {
    "texas": "America/Chicago", "tn": "America/Chicago", "tx": "America/Chicago",
    "missouri": "America/Chicago", "mo": "America/Chicago",
    "illinois": "America/Chicago", "il": "America/Chicago",
    "colorado": "America/Denver", "co": "America/Denver",
    "arizona": "America/Phoenix", "az": "America/Phoenix",
    "california": "America/Los_Angeles", "ca": "America/Los_Angeles",
    "oregon": "America/Los_Angeles", "or": "America/Los_Angeles",
    "washington": "America/Los_Angeles", "wa": "America/Los_Angeles",
    "florida": "America/New_York", "fl": "America/New_York",
    "ohio": "America/New_York", "oh": "America/New_York",
    "north carolina": "America/New_York", "nc": "America/New_York",
    "new york": "America/New_York", "ny": "America/New_York",
    "boston": "America/New_York", "massachusetts": "America/New_York",
}
# country fallback when city unknown
COUNTRY_TZ = {
    "united kingdom": "Europe/London", "uk": "Europe/London",
    "germany": "Europe/Berlin", "netherlands": "Europe/Amsterdam",
    "united arab emirates": "Asia/Dubai", "uae": "Asia/Dubai",
    "qatar": "Asia/Qatar", "saudi arabia": "Asia/Riyadh",
    "singapore": "Asia/Singapore", "malaysia": "Asia/Kuala_Lumpur",
    "indonesia": "Asia/Jakarta", "philippines": "Asia/Manila",
    "vietnam": "Asia/Ho_Chi_Minh", "thailand": "Asia/Bangkok",
    "australia": "Australia/Sydney", "new zealand": "Pacific/Auckland",
    "kenya": "Africa/Nairobi", "nigeria": "Africa/Lagos",
    "south africa": "Africa/Johannesburg",
    "brazil": "America/Sao_Paulo", "mexico": "America/Mexico_City",
    "colombia": "America/Bogota", "argentina": "America/Argentina/Buenos_Aires",
    "uzbekistan": "Asia/Tashkent", "kazakhstan": "Asia/Almaty",
    "canada": "America/Toronto",
    "usa": "America/New_York", "united states": "America/New_York",
}

def lead_tz(lead):
    text = " ".join(str(lead.get(k, "")) for k in
                    ("address", "name", "website", "_src")).lower()
    for city, tz in CITY_TZ.items():
        if city in text:
            return tz
    # US state match — word-boundary so "in"/"or" don't false-positive
    for st, tz in US_STATE_TZ.items():
        if re.search(rf"\b{re.escape(st)}\b", text):
            return tz
    for ctry, tz in COUNTRY_TZ.items():
        if ctry in text:
            return tz
    return None

def send_window_ok(tz_name):
    """True if recipient-local time is inside a safe B2B email window."""
    if not tz_name or ZoneInfo is None:
        # unknown location: only send 14:00-21:00 UTC (broad daytime overlap)
        h = datetime.utcnow().hour
        return 14 <= h < 21
    try:
        local = datetime.now(ZoneInfo(tz_name))
    except Exception:
        return True
    h, wd = local.hour, local.weekday()  # wd: Mon=0 .. Sun=6
    region = tz_name.split("/")[0]
    if region == "Asia" and "Dubai" in tz_name:
        # UAE: weekend is Sat-Sun; Friday is a half workday (9-13)
        if wd in (5, 6):    # Sat, Sun
            return False
        if wd == 4:         # Friday half-day
            return 9 <= h < 13
        return (8 <= h < 12) or (16 <= h < 19)  # Sun-Thu: morning + late
    if tz_name in ("Asia/Qatar", "Asia/Riyadh"):
        # Saudi/Qatar: weekend is Fri-Sat; Sun-Thu business hours
        if wd in (4, 5):
            return False
        return (8 <= h < 12) or (16 <= h < 19)
    if "Kolkata" in tz_name:
        # India: Mon-Sat 10-19 IST, skip Sunday (B2B weak)
        if wd == 6:
            return False
        return 10 <= h < 19
    # US/Canada/UK/EU — data-backed windows (850M+ email studies):
    # peak 7am-noon, secondary 2-4pm, dead 12-2pm.
    # Weekends: allowed in peak windows only — experiment for local
    # service owners who check mail themselves (reply data will judge).
    if wd == 4:                      # Friday — morning only
        return 7 <= h < 12
    return (7 <= h < 12) or (14 <= h < 16)

TOKEN = os.environ.get("CF_TOKEN", "")
ACC = os.environ.get("CF_ACCOUNT_ID", "")
KV = os.environ.get("CF_KV_ID", "")
API = f"https://api.cloudflare.com/client/v4/accounts/{ACC}/storage/kv/namespaces/{KV}"
GMAIL_USER = os.environ.get("GMAIL_USER", "")
GMAIL_PASS = os.environ.get("GMAIL_APP_PASSWORD", "")

def kv(method, key, body=None):
    url = f"{API}/values/{urllib.parse.quote(key, safe='')}"
    req = urllib.request.Request(url, method=method, data=body,
        headers={"Authorization": f"Bearer {TOKEN}",
                 "Content-Type": "text/plain"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404: return 404, b""
        raise

def main():
    if not all([TOKEN, ACC, KV]):
        print("CF env missing"); return
    if not GMAIL_USER or not GMAIL_PASS:
        print("SMTP not configured — set GMAIL_USER + GMAIL_APP_PASSWORD"); return
    st, raw = kv("GET", "outbox")
    if st == 404 or not raw:
        print("outbox empty"); return
    outbox = json.loads(raw)
    pending = [d for d in outbox
               if not d.get("sent") and not d.get("dead")]
    if not pending:
        print("nothing to send"); return
    # boss pause switch (dashboard /dash -> Pause Sending)
    st_c, raw_c = kv("GET", "control")
    if st_c == 200 and raw_c:
        try:
            if json.loads(raw_c).get("paused"):
                print("PAUSED via dashboard — nothing sent"); return
        except Exception:
            pass
    print(f"{len(pending)} approved drafts to send")
    # daily cap — Gmail flags bulk sudden volume; ~80/day is safe warm-up
    today_start = datetime.now().timestamp() - (datetime.now().hour * 3600
                     + datetime.now().minute * 60 + datetime.now().second)
    sent_today = sum(1 for d in outbox if d.get("sent")
                     and d.get("sent_at", 0) > today_start)
    DAILY_CAP = 80
    if sent_today >= DAILY_CAP:
        print(f"DAILY CAP reached ({sent_today}/{DAILY_CAP}) — stopping")
        return
    print(f"sent today: {sent_today}/{DAILY_CAP}")
    sent = 0
    recipients = set()
    # persistent recipient list for reply_monitor (outbox prunes at 7d)
    st_r, raw_r = kv("GET", "recipients")
    if st_r == 200 and raw_r:
        recipients = set(json.loads(raw_r))

    def save():
        # write back after EVERY send — timeout/crash can't cause re-sends
        cutoff = time.time() - 7 * 86400
        keep = [d for d in outbox
                if not d.get("dead")
                and (not d.get("sent") or d.get("sent_at", 0) > cutoff)]
        kv("PUT", "outbox", json.dumps(keep).encode())

    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as s:
        s.starttls(); s.login(GMAIL_USER, GMAIL_PASS)
        for d in pending:
            to = d.get("to") or ""
            if not to:
                m = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", d.get("meta", ""))
                if m:
                    to = m.group(0)
            if not to:
                m = re.search(r"target=([\w.+-]+@[\w-]+\.[\w.]+)",
                              d.get("meta", ""))
                if m:
                    to = m.group(1)
            if not to:
                # never mark "sent" — flag dead so it's visible, not lost
                d["dead"] = True
                d["error"] = "no email address"
                print(" DEAD (no email) ->", str(d.get("lead", {}).get("name")))
                save()
                continue
            # exponential backoff — failed items wait longer each strike
            ra = d.get("retry_after", 0)
            if ra and time.time() < ra:
                continue
            # timing gate: only send inside prospect's local daytime window
            tz_name = lead_tz(d.get("lead") or {})
            if not send_window_ok(tz_name):
                d["tz"] = tz_name or "unknown"
                print(f" deferred ({tz_name or 'unknown tz'}) -> {to}")
                continue
            if sent_today + sent >= DAILY_CAP:
                print(" daily cap hit mid-run — stopping")
                break
            from email.message import EmailMessage
            msg = EmailMessage()
            msg["From"] = GMAIL_USER; msg["To"] = to
            # agent identity: replies route back tagged per-agent
            # (plus-addressing delivers to same inbox, reply_monitor
            # can attribute which agent's mail got the reply)
            agent_tag = re.sub(r"[^a-z0-9]", "",
                               (d.get("agent") or "sender").lower())[:15]
            try:
                local, domain = GMAIL_USER.split("@", 1)
                msg["Reply-To"] = f"{local}+{agent_tag}@{domain}"
            except Exception:
                pass
            lead_name = d.get('lead',{}).get('name','your business')
            msg["Subject"] = (d.get("subject") or "").strip() or \
                f"Quick question about {lead_name}'s website"
            body = re.sub(r"^Subject:[^\n]*\n+", "", d.get("body","").strip())
            if "no thanks" not in body.lower():
                body += ("\n\n—\nOm Puri · Shunya InfoTech · Ahmedabad\n"
                         "WhatsApp +91 93135 54995 · ojgauswami@zohomail.com\n"
                         "If this isn't relevant, reply 'no thanks' "
                         "and I won't email again.")
            msg.set_content(body)
            try:
                s.send_message(msg)
                d["sent"] = True; d["sent_at"] = time.time()
                d["stage"] = "sent"   # lead state machine
                ev = eval_draft(d, to)
                log_eval(ev)
                trace("sender", "sent", to=to, agent=agent_tag,
                      eval_score=ev["score"], tz=tz_name or "unknown")
                recipients.add(to.lower())
                sent += 1
                print(f" sent -> {to} [eval {ev['score']}]")
                save()          # persist immediately — no duplicate risk
                time.sleep(20)
            except Exception as e:
                d["error"] = str(e)
                d["error_count"] = d.get("error_count", 0) + 1
                # exponential backoff: 30m, 1h, 2h, ... capped 6h
                d["retry_after"] = time.time() + min(
                    1800 * (2 ** d["error_count"]), 6 * 3600)
                trace("sender", "send-fail", to=to,
                      errors=d["error_count"], err=str(e)[:120])
                # 3 strikes -> dead: never retry a failing address again
                # (protects Gmail reputation + stops infinite loops)
                if d["error_count"] >= 3:
                    d["dead"] = True
                    d["dead_reason"] = f"3 send failures: {str(e)[:80]}"
                    print(" DEAD after 3 fails ->", to)
                else:
                    print(f" FAIL ({d['error_count']}/3) {to} {e}")
                save()
    # save recipient list for reply_monitor
    if recipients:
        kv("PUT", "recipients", json.dumps(sorted(recipients)).encode())
    save()
    print(f"done: {sent} sent")

if __name__ == "__main__":
    main()
