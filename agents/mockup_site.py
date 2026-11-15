"""
Mockup site generator — builds a real one-page preview website for a
lead's business and stores it in Cloudflare KV. The outreach then
includes a live link: "I already made your homepage — take a look."

This is the differentiator: we don't pitch, we SHOW.

Usage: from mockup_site import make_preview(lead) -> url_path or ""
Env: CF_TOKEN, CF_ACCOUNT_ID, CF_KV_ID (optional — skips silently)
"""
import hashlib, html, json, os, urllib.request, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV = {}
ENV_FILE = ROOT / ".env"
if ENV_FILE.exists():
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1); ENV[k.strip()] = v.strip()
for k in ("CF_TOKEN", "CF_ACCOUNT_ID", "CF_KV_ID"):
    if os.environ.get(k):
        ENV[k] = os.environ[k]

CF_API = (f"https://api.cloudflare.com/client/v4/accounts/"
          f"{ENV.get('CF_ACCOUNT_ID','')}/storage/kv/namespaces/"
          f"{ENV.get('CF_KV_ID','')}")
WORKER = "https://sunny-agi.shunyajd.workers.dev"

PAGE = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{name}</title>
<style>
*{{margin:0;box-sizing:border-box}}body{{font-family:Georgia,serif;
background:#0f172a;color:#e2e8f0;min-height:100vh}}
.h{{padding:70px 20px;text-align:center;background:linear-gradient(
135deg,#1e3a8a,#0f172a)}}
.h h1{{font-size:2.4em;margin-bottom:.3em}}
.h p{{color:#94a3b8;font-size:1.1em;max-width:600px;margin:0 auto 25px}}
.btn{{display:inline-block;background:#2563eb;color:#fff;padding:14px 34px;
border-radius:8px;text-decoration:none;font-size:1.05em;font-weight:bold}}
.s{{padding:50px 20px;max-width:800px;margin:0 auto}}
.s h2{{color:#60a5fa;margin-bottom:20px;text-align:center}}
.c{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));
gap:15px}}.card{{background:#1e293b;padding:20px;border-radius:10px;
text-align:center}}.card b{{color:#fbbf24}}
.f{{text-align:center;padding:40px 20px;color:#64748b;font-size:.9em}}
</style></head><body>
<div class="h"><h1>{name}</h1><p>{tagline}</p>
<a class="btn" href="{cta}">{cta_label}</a></div>
<div class="s"><h2>What we offer</h2><div class="c">{cards}</div></div>
<div class="f">{name} · {address}<br>
This is a preview concept by Shunya InfoTech — reply to claim it.</div>
</body></html>"""

SERVICES = {
    "dentist": ["Dental Checkups", "Root Canal", "Braces & Aligners", "Teeth Whitening"],
    "doctor": ["General Consultation", "Health Checkups", "Follow-up Care"],
    "clinic": ["OPD Consultation", "Diagnostics", "Minor Procedures"],
    "hospital": ["24/7 Emergency", "IPD Care", "Diagnostics", "Specialist OPD"],
    "salon": ["Haircut & Styling", "Spa & Facial", "Hair Color", "Bridal Makeup"],
    "gym": ["Membership Plans", "Personal Training", "Group Classes", "Diet Plans"],
    "restaurant": ["Dine-in", "Takeaway", "Catering", "Weekend Specials"],
    "cafe": ["Coffee & Beverages", "Snacks & Bakery", "Free WiFi", "Events"],
    "hotel": ["Room Booking", "Banquet", "Room Service", "Tour Assistance"],
    "pharmacy": ["Medicines", "Health Products", "Lab Tests", "Delivery"],
    "lawyer": ["Legal Consultation", "Contracts & Agreements", "Court Representation"],
    "accountant": ["Tax Filing", "Bookkeeping", "GST Services", "Audit Support"],
    "real_estate": ["Buy / Sell Property", "Rentals", "Site Visits", "Loan Assistance"],
    "car_repair": ["Car Service", "Repairs", "Denting & Painting", "Wash & Detailing"],
    "car_detailing": ["Full Detailing", "Ceramic Coating", "PPF", "Interior Cleaning"],
    "car_wash": ["Wash & Polish", "Interior Detailing", "Ceramic Coating"],
    "veterinary": ["Pet Checkups", "Vaccination", "Surgery", "Grooming"],
    "chiropractor": ["Spine Care", "Pain Management", "Posture Correction"],
    "insurance": ["Life Insurance", "Health Insurance", "Vehicle Insurance"],
    "university": ["Admissions", "Courses", "Scholarships", "Campus Life"],
    "events": ["Event Booking", "Catering", "Decoration", "Audio-Visual"],
    "travel": ["Tour Packages", "Visa Assistance", "Flight Booking", "Holiday Plans"],
}

def _kv_put(key, value):
    req = urllib.request.Request(
        f"{CF_API}/values/{urllib.parse.quote(key, safe='')}",
        method="PUT", data=value.encode() if isinstance(value, str) else value,
        headers={"Authorization": f"Bearer {ENV['CF_TOKEN']}",
                 "Content-Type": "text/plain"})
    urllib.request.urlopen(req, timeout=20).read()

def make_preview(lead):
    """Returns '/site/<id>' path or '' if KV unavailable."""
    if not all(ENV.get(k) for k in ("CF_TOKEN","CF_ACCOUNT_ID","CF_KV_ID")):
        return ""
    name = (lead.get("name") or "Your Business").strip()
    cat = (lead.get("category") or "").lower()
    phone = re.sub(r"\D","",lead.get("phone") or "")
    wa = ("https://wa.me/91" + phone[-10:] + "?text=Hi%2C%20I%20saw%20your%20page") \
         if phone and len(phone) >= 10 else "#"
    services = SERVICES.get(cat, ["Quality Service", "Expert Team",
                                   "Customer Care", "Book Now"])
    cards = "".join(f'<div class="card"><b>{html.escape(s)}</b></div>'
                    for s in services)
    tagline = {"dentist":"Complete dental care for your family",
               "hospital":"Compassionate care, modern facilities",
               "salon":"Look your best — book your slot today",
               "restaurant":"Great food, memorable experience",
               "gym":"Stronger every day — start your journey",
               "lawyer":"Trusted legal counsel when you need it",
               "real_estate":"Find your perfect property"}.get(
               cat, "Quality service you can trust")
    page = PAGE.format(
        name=html.escape(name), tagline=html.escape(tagline),
        cta=wa, cta_label="WhatsApp Us Now", cards=cards,
        address=html.escape(lead.get("address") or ""))
    pid = hashlib.md5((name + lead.get("address","")).encode()).hexdigest()[:12]
    try:
        _kv_put(f"site:{pid}", page)
        return f"/site/{pid}"
    except Exception as e:
        print("mockup kv fail:", e)
        return ""

import re
if __name__ == "__main__":
    # quick self-test with a fake lead
    print(make_preview({"name":"Test Dental Clinic","category":"dentist",
                        "phone":"+91 9876543210","address":"SG Highway, Ahmedabad"}))
