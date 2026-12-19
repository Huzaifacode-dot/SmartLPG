"""
Nearest LPG agency locator.

Sources, in order of trust:
  1. curated agencies in backend/data/lpg_locator.json (checked against the official IOCL locator)
  2. live OpenStreetMap data from the Overpass API (shop=gas or LPG brand names), tried across
     several public mirrors with short timeouts and an in-memory cache

The user's location is rounded to ~1 km before it is sent to Overpass or Nominatim, so no
exact home position leaves the server. Exact distances are computed locally.
If every mirror is down, the curated list is returned on its own and the response says so.
"""
import json
import math
import os
import re
import time
import urllib.parse
import urllib.request

DATA_FILE = os.path.join(os.path.dirname(__file__), "data", "lpg_locator.json")
USER_AGENT = "SmartLPG-student-project/1.0"
OVERPASS_MIRRORS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
)
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
CACHE_TTL = 6 * 3600
MIRROR_TIMEOUT = 7
TOTAL_BUDGET = 14
FAIL_COOLDOWN = 120
NEAREST_KM = 25

_cache = {}
_data = None


def _load():
    global _data
    if _data is None:
        with open(DATA_FILE, encoding="utf-8") as f:
            _data = json.load(f)
    return _data


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _cache_get(key):
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < CACHE_TTL:
        return hit[1]
    return None


def _cache_put(key, value):
    if len(_cache) > 200:
        _cache.clear()
    _cache[key] = (time.time(), value)


def _http_json(url, data=None, timeout=MIRROR_TIMEOUT):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read()
        if "json" not in (resp.headers.get("Content-Type") or ""):
            raise ValueError("non-JSON response")
        return json.loads(body.decode("utf-8"))


def detect_brand(text):
    t = str(text or "").lower()
    if re.search(r"indane|indian ?oil|iocl", t):
        return "indane"
    if re.search(r"\bhp\b|hpcl|hindustan petroleum", t):
        return "hp"
    if re.search(r"bharat|bpcl", t):
        return "bharat"
    return "other"


def channels_for(provider_text):
    d = _load()
    key = detect_brand(provider_text)
    p = d["providers"].get(key) or d["providers"]["indane"]
    return {"key": key if key in d["providers"] else "indane", **p}


def _overpass(lat_r, lon_r, radius_m):
    key = ("op", lat_r, lon_r, radius_m)
    cached = _cache_get(key)
    if cached is not None:
        return cached, "cache"
    down = _cache.get(("op-down",))
    if down and time.time() - down[0] < FAIL_COOLDOWN:
        raise RuntimeError(f"skipped: all mirrors failed {int(time.time() - down[0])}s ago ({down[1]})")
    query = f"""
    [out:json][timeout:10];
    (
      nwr["shop"="gas"](around:{radius_m},{lat_r},{lon_r});
      nwr["name"~"indane|hp gas|bharat ?gas|lpg",i]["amenity"!="fuel"](around:{radius_m},{lat_r},{lon_r});
    );
    out center tags 60;
    """
    data = urllib.parse.urlencode({"data": query}).encode()
    started = time.time()
    last_error = None
    for url in OVERPASS_MIRRORS:
        remaining = TOTAL_BUDGET - (time.time() - started)
        if remaining < 2:
            break
        try:
            res = _http_json(url, data=data, timeout=min(MIRROR_TIMEOUT, remaining))
            elements = res.get("elements", [])
            _cache_put(key, elements)
            return elements, urllib.parse.urlparse(url).netloc
        except Exception as e:  # mirror busy, timed out or returned HTML
            last_error = f"{urllib.parse.urlparse(url).netloc}: {e}"
    _cache[("op-down",)] = (time.time(), last_error or "unavailable")
    raise RuntimeError(last_error or "Overpass unavailable")


def _osm_to_agency(el):
    tags = el.get("tags", {})
    lat = el.get("lat") or (el.get("center") or {}).get("lat")
    lon = el.get("lon") or (el.get("center") or {}).get("lon")
    if lat is None or lon is None:
        return None
    name = tags.get("name") or tags.get("brand") or "LPG shop (unnamed)"
    parts = [tags.get(k) for k in ("addr:housenumber", "addr:street", "addr:suburb", "addr:city") if tags.get(k)]
    return {
        "id": f"osm-{el.get('type')}-{el.get('id')}",
        "name": name,
        "brand": detect_brand(" ".join([name, tags.get("brand", ""), tags.get("operator", "")])),
        "address": ", ".join(parts) or None,
        "phone": tags.get("phone") or tags.get("contact:phone"),
        "opening_hours": tags.get("opening_hours"),
        "lat": float(lat),
        "lon": float(lon),
        "approx": False,
        "source": "OpenStreetMap",
        "osm_url": f"https://www.openstreetmap.org/{el.get('type')}/{el.get('id')}",
    }


def nearby(lat, lon, radius_km=5.0, brand=None, use_osm=True):
    lat, lon = float(lat), float(lon)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Invalid coordinates")
    radius_km = max(0.5, min(float(radius_km), 15.0))
    d = _load()

    results, beyond = [], {}
    for a in d["agencies"]:
        dist = haversine_km(lat, lon, a["lat"], a["lon"])
        item = {**a, "distance_km": round(dist, 2), "verified": a.get("verified", True)}
        if dist <= radius_km:
            results.append(item)
        elif dist <= NEAREST_KM and dist < beyond.get(a["brand"], item)["distance_km"] + 1e-9:
            beyond[a["brand"]] = item

    osm_status = {"used": False}
    if use_osm:
        # Round to 2 decimals (~1.1 km) before leaving the server; widen radius to compensate
        lat_r, lon_r = round(lat, 2), round(lon, 2)
        try:
            elements, origin = _overpass(lat_r, lon_r, int((radius_km + 1.5) * 1000))
            osm_status = {"used": True, "origin": origin, "count": len(elements)}
            for el in elements:
                a = _osm_to_agency(el)
                if not a:
                    continue
                dist = haversine_km(lat, lon, a["lat"], a["lon"])
                if dist > radius_km:
                    continue
                dup = any((haversine_km(a["lat"], a["lon"], r["lat"], r["lon"]) < 0.15 and a["brand"] in (r["brand"], "other")) or
                          r["name"].lower()[:8] == a["name"].lower()[:8] for r in results)
                if not dup:
                    results.append({**a, "distance_km": round(dist, 2), "verified": False})
        except Exception as e:
            osm_status = {"used": False, "error": "Live OpenStreetMap search is unavailable right now; showing the verified list only.",
                          "detail": str(e)[:200]}

    # A company with nothing inside the radius still gets its nearest known agency, marked as farther away
    have = {r["brand"] for r in results}
    results += [{**a, "outside_radius": True} for b, a in beyond.items() if b not in have]

    if brand and brand != "all":
        results = [r for r in results if r["brand"] == brand]
    results.sort(key=lambda r: r["distance_km"])
    for r in results:
        r["directions_url"] = f"https://www.openstreetmap.org/directions?route={lat:.5f}%2C{lon:.5f}%3B{r['lat']:.5f}%2C{r['lon']:.5f}"
        r["locator_url"] = d["providers"].get(r["brand"], {}).get("locator_url")
    return {"origin": {"lat": lat, "lon": lon}, "radius_km": radius_km, "agencies": results, "osm": osm_status}


def geocode(query):
    q = re.sub(r"\s+", " ", str(query or "")).strip()[:120]
    if len(q) < 3:
        raise ValueError("Type at least 3 characters of an area or locality.")
    key = ("geo", q.lower())
    cached = _cache_get(key)
    if cached is not None:
        return cached
    url = NOMINATIM_URL + "?" + urllib.parse.urlencode({"q": q, "format": "jsonv2", "countrycodes": "in", "limit": 5})
    res = _http_json(url, timeout=8)
    out = [{"label": r.get("display_name"), "lat": round(float(r["lat"]), 5), "lon": round(float(r["lon"]), 5)} for r in res]
    _cache_put(key, out)
    return out


def info(provider_text=""):
    d = _load()
    return {
        "default_home": d["default_home"],
        "emergency": d["emergency"],
        "your_provider": channels_for(provider_text),
        "providers": d["providers"],
        "note": d["_note"],
    }
