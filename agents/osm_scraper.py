"""
OSM/Overpass lead scraper — free, no API key, no download.
Finds local businesses (name, phone, website, address) by city+category.
Works worldwide incl. US/UK/EU. Output: leads/osm_<city>.csv

Usage: python osm_scraper.py "Austin,TX" "dentist,lawyer,real_estate_agent"
"""
import csv, json, sys, time, urllib.request, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEADS = ROOT / "leads"; LEADS.mkdir(exist_ok=True)
UA = {"User-Agent": "lead-research/1.0 (contact: boss)"}
OVERPASS = ["https://overpass-api.de/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter",
            "https://overpass.private.coffee/api/interpreter",
            "https://overpass.osm.ch/api/interpreter"]

CATS = {
    "dentist": 'nwr["amenity"="dentist"]',
    "doctor": 'nwr["amenity"="doctors"]',
    "clinic": 'nwr["amenity"="clinic"]',
    "lawyer": 'nwr["office"="lawyer"]',
    "real_estate": 'nwr["office"="estate_agent"]',
    "salon": 'nwr["shop"="hairdresser"]',
    "gym": 'nwr["leisure"="fitness_centre"]',
    "restaurant": 'nwr["amenity"="restaurant"]',
    "cafe": 'nwr["amenity"="cafe"]',
    "hotel": 'nwr["tourism"="hotel"]',
    "pharmacy": 'nwr["amenity"="pharmacy"]',
    "veterinary": 'nwr["amenity"="veterinary"]',
    "car_repair": 'nwr["shop"="car_repair"]',
    "accountant": 'nwr["office"="accountant"]',
    "insurance": 'nwr["office"="insurance"]',
    "chiropractor": 'nwr["healthcare"="chiropractor"]',
    "car_wash": 'nwr["shop"="car_wash"]',
    "car_detailing": 'nwr["shop"="car_detailing"]',
    # big-business / money categories
    "hospital": 'nwr["amenity"="hospital"]',
    "university": 'nwr["amenity"="university"]',
    "company": 'nwr["office"="company"]',
    "events": 'nwr["amenity"="events_venue"]',
    "travel": 'nwr["office"="travel_agent"]',
    "mall": 'nwr["shop"="mall"]',
    "co_working": 'nwr["office"="coworking"]',
    "it_company": 'nwr["office"="it"]',
}

# DEEP SWEEP — "each and every business" mode: broad POI queries that
# capture EVERY named business regardless of category (shop/office/
# amenity/leisure/tourism/craft). Used for exhaustive area scrapes.
DEEP_KEYS = ["shop", "office", "amenity", "leisure", "tourism", "craft"]

def nominatim(place):
    q = urllib.parse.urlencode({"q": place, "format": "json", "limit": 1})
    req = urllib.request.Request(f"https://nominatim.openstreetmap.org/search?{q}",
                                 headers=UA)
    d = json.loads(urllib.request.urlopen(req, timeout=30).read())
    if not d:
        raise SystemExit(f"Cannot find place: {place}")
    return float(d[0]["lat"]), float(d[0]["lon"]), d[0].get("display_name", place)

def overpass(query):
    data = urllib.parse.urlencode({"data": query}).encode()
    for ep in OVERPASS:
        try:
            req = urllib.request.Request(ep, data=data, headers=UA)
            return json.loads(urllib.request.urlopen(req, timeout=90).read())
        except Exception as e:
            print(f"  overpass {ep} failed: {e}")
    return {"elements": []}

def scrape(place, categories, deep=False):
    lat, lon, disp = nominatim(place)
    delta = 0.25  # ~25km box around center
    s, n = lat - delta, lat + delta
    w, e = lon - delta, lon + delta
    print(f"Area: {disp}  bbox=({s:.3f},{w:.3f},{n:.3f},{e:.3f})")
    seen = set(); rows = []
    for cat in categories:
        tag = CATS.get(cat)
        if not tag:
            print(f"  skip unknown category {cat}"); continue
        q = (f'[out:json][timeout:60];('
             f'{tag}({s},{w},{n},{e}););'
             f'out center tags;')
        print(f"  querying {cat} ...", end=" ", flush=True)
        d = overpass(q)
        n_new = 0
        for el in d.get("elements", []):
            t = el.get("tags", {})
            name = t.get("name") or t.get("brand")
            if not name:
                continue
            addr_pre = " ".join(filter(None, [
                t.get("addr:housenumber", ""), t.get("addr:street", "")]))
            key = (name.lower() + "|" + addr_pre.lower()
                   + "|" + cat)  # same name at different addresses = different leads
            if key in seen:
                continue
            seen.add(key)
            phone = t.get("phone") or t.get("contact:phone") or ""
            site = t.get("website") or t.get("contact:website") or ""
            email = t.get("email") or t.get("contact:email") or ""
            fb = t.get("contact:facebook") or t.get("facebook") or ""
            insta = t.get("contact:instagram") or t.get("instagram") or ""
            hours = t.get("opening_hours") or ""
            brand = t.get("brand") or ""
            operator = t.get("operator") or ""
            addr = " ".join(filter(None, [
                t.get("addr:housenumber", ""), t.get("addr:street", ""),
                t.get("addr:city", ""), t.get("addr:state", ""),
                t.get("addr:postcode", "")])).strip()
            # keep leads with ANY contact path (site OR phone OR email OR socials)
            if not (site or phone or email or fb or insta):
                continue
            rows.append({"name": name, "phone": phone, "email": email,
                         "website": site, "facebook": fb, "instagram": insta,
                         "address": addr,
                         "category": cat,
                         "hours": hours, "brand": brand,
                         "operator": operator,
                         "rating": "", "place_id": el.get("id", "")})
            n_new += 1
        print(f"{n_new} new")
        time.sleep(3)  # be polite to overpass
    if deep:
        # broad sweep: EVERY named POI with a contact-ish tag
        for key in DEEP_KEYS:
            q = (f'[out:json][timeout:90];'
                 f'nwr["name"]["{key}"]({s},{w},{n},{e});'
                 f'out center tags;')
            print(f"  deep-sweep {key} ...", end=" ", flush=True)
            d = overpass(q)
            n_new = 0
            for el in d.get("elements", []):
                t = el.get("tags", {})
                name = t.get("name") or t.get("brand")
                if not name:
                    continue
                addr_pre = " ".join(filter(None, [
                    t.get("addr:housenumber", ""), t.get("addr:street", "")]))
                cat = t.get(key) or key  # bare value -> dedupes vs CATS
                dkey = (name.lower() + "|" + addr_pre.lower() + "|" + cat)
                if dkey in seen:
                    continue
                seen.add(dkey)
                phone = t.get("phone") or t.get("contact:phone") or ""
                site = t.get("website") or t.get("contact:website") or ""
                email = t.get("email") or t.get("contact:email") or ""
                fb = t.get("contact:facebook") or t.get("facebook") or ""
                insta = (t.get("contact:instagram") or t.get("instagram")
                         or t.get("contact:instagram") or "")
                if not (site or phone or email or fb or insta):
                    continue
                addr = " ".join(filter(None, [
                    t.get("addr:housenumber", ""), t.get("addr:street", ""),
                    t.get("addr:city", ""), t.get("addr:state", ""),
                    t.get("addr:postcode", "")])).strip()
                rows.append({"name": name, "phone": phone, "email": email,
                             "website": site, "facebook": fb,
                             "instagram": insta, "address": addr,
                             "category": cat,
                             "hours": t.get("opening_hours") or "",
                             "brand": t.get("brand") or "",
                             "operator": t.get("operator") or "",
                             "rating": "", "place_id": el.get("id", "")})
                n_new += 1
            print(f"{n_new} new")
            time.sleep(3)
    safe = "".join(c if c.isalnum() else "_" for c in place)[:40]
    out = LEADS / f"osm_{safe}.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["name","phone","email","website",
                                          "facebook","instagram","address",
                                          "category","hours","brand",
                                          "operator","rating","place_id"])
        w.writeheader(); w.writerows(rows)
    print(f"Saved {len(rows)} leads -> {out}")

if __name__ == "__main__":
    place = sys.argv[1] if len(sys.argv) > 1 else "Austin, Texas, USA"
    cats = (sys.argv[2].split(",") if len(sys.argv) > 2
            else ["dentist","lawyer","real_estate","salon","gym",
                  "accountant","chiropractor","veterinary"])
    deep = "--deep" in sys.argv
    scrape(place, cats, deep=deep)
