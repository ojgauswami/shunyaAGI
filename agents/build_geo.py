"""
build_geo — regenerates KV 'geo' from actual leads/osm_*.csv files.
Runs after every pipeline/deep scrape so the LIVE OPS map ALWAYS shows
real counts (fixes the stale-geo bug where Dubai showed 0).

Geo entry format (dash.html): {name, country, region, lat, lon, leads}
Regions: IN GCC EU NA SEA OC LATAM AFR CAsia

Env: CF_TOKEN, CF_ACCOUNT_ID, CF_KV_ID  (+ Nominatim for geocoding,
     cached in state/geo_cache.json)
"""
import csv, json, os, time, urllib.request, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEADS = ROOT / "leads"
CACHE = ROOT / "state" / "geo_cache.json"
UA = {"User-Agent": "lead-research/1.0 (contact: boss)"}

TOKEN = os.environ.get("CF_TOKEN", "")
ACC = os.environ.get("CF_ACCOUNT_ID", "")
KV = os.environ.get("CF_KV_ID", "")
API = (f"https://api.cloudflare.com/client/v4/accounts/{ACC}"
       f"/storage/kv/namespaces/{KV}")

# country-name substring -> (region code)
REGION = [
    ("india", "IN"),
    ("emirates", "GCC"), ("uae", "GCC"), ("qatar", "GCC"),
    ("saudi", "GCC"), ("bahrain", "GCC"), ("kuwait", "GCC"),
    ("oman", "GCC"),
    ("kingdom", "EU"), ("germany", "EU"), ("france", "EU"),
    ("netherlands", "EU"), ("spain", "EU"), ("italy", "EU"),
    ("belgium", "EU"), ("austria", "EU"), ("switzerland", "EU"),
    ("sweden", "EU"), ("norway", "EU"), ("denmark", "EU"),
    ("finland", "EU"), ("poland", "EU"), ("portugal", "EU"),
    ("united states", "NA"), ("usa", "NA"), ("canada", "NA"),
    ("australia", "OC"), ("new zealand", "OC"),
    ("singapore", "SEA"), ("malaysia", "SEA"), ("indonesia", "SEA"),
    ("philippines", "SEA"), ("vietnam", "SEA"), ("thailand", "SEA"),
    ("hong kong", "SEA"), ("taiwan", "SEA"), ("south korea", "SEA"),
    ("japan", "SEA"), ("bangladesh", "SEA"), ("pakistan", "SEA"),
    ("sri lanka", "SEA"), ("nepal", "SEA"),
    ("kenya", "AFR"), ("nigeria", "AFR"), ("south africa", "AFR"),
    ("ghana", "AFR"), ("ethiopia", "AFR"), ("egypt", "AFR"),
    ("morocco", "AFR"), ("tanzania", "AFR"),
    ("brazil", "LATAM"), ("mexico", "LATAM"), ("colombia", "LATAM"),
    ("argentina", "LATAM"), ("chile", "LATAM"), ("peru", "LATAM"),
    ("uzbekistan", "CAsia"), ("kazakhstan", "CAsia"),
    ("georgia", "CAsia"), ("armenia", "CAsia"), ("azerbaijan", "CAsia"),
]


def place_from_file(fp):
    """osm_SG_Highway__Ahmedabad__Gujarat__India.csv -> place string"""
    stem = fp.stem[4:] if fp.stem.startswith("osm_") else fp.stem
    return ", ".join(p.replace("_", " ") for p in stem.split("__"))


def region_of(country):
    c = (country or "").lower()
    for k, r in REGION:
        if k in c:
            return r
    return "NA"


def geocode(place, cache):
    if place in cache:
        return cache[place]
    q = urllib.parse.urlencode({"q": place, "format": "json", "limit": 1})
    try:
        req = urllib.request.Request(
            f"https://nominatim.openstreetmap.org/search?{q}",
            headers=UA)
        d = json.loads(urllib.request.urlopen(req, timeout=20).read())
        if d:
            r = {"lat": float(d[0]["lat"]), "lon": float(d[0]["lon"]),
                 "country": d[0].get("address", {}).get("country", ""),
                 "display": d[0].get("display_name", place)}
        else:
            r = None
    except Exception:
        r = None
    cache[place] = r or {"lat": 0, "lon": 0, "country": "", "display": ""}
    time.sleep(1.1)  # nominatim rate limit
    return cache[place]


def main():
    if not all([TOKEN, ACC, KV]):
        print("CF env missing"); return
    CACHE.parent.mkdir(exist_ok=True)
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    geo = []
    files = sorted(LEADS.glob("osm_*.csv"))
    for fp in files:
        place = place_from_file(fp)
        try:
            n = max(0, sum(1 for _ in fp.open(encoding="utf-8")) - 1)
        except Exception:
            continue
        if n == 0:
            continue
        g = geocode(place, cache)
        parts = place.split(", ")
        geo.append({
            "name": parts[0] if parts else place,
            "country": g.get("country") or (parts[-1] if parts else ""),
            "region": region_of(g.get("country") or
                                (parts[-1] if parts else "")),
            "lat": g.get("lat", 0), "lon": g.get("lon", 0),
            "leads": n,
        })
        print(f"  {place[:45]:45s} -> {n} leads "
              f"({g.get('country','?')})")
    CACHE.write_text(json.dumps(cache))
    # drop ungeocoded (lat=0 AND no country) entries — they'd pin to ocean
    geo = [g for g in geo if g["lat"] or g["lon"] or g["country"]]
    payload = json.dumps(geo, ensure_ascii=False).encode()
    req = urllib.request.Request(
        f"{API}/values/geo", method="PUT", data=payload,
        headers={"Authorization": f"Bearer {TOKEN}",
                 "Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=30).read()
        print(f"geo KV updated: {len(geo)} areas, "
              f"{sum(g['leads'] for g in geo)} total leads")
    except Exception as e:
        print("KV put failed:", e)


if __name__ == "__main__":
    main()
