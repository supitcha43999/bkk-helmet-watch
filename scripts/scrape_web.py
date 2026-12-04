"""Web scraping / APIs for the dashboard (run once; results are saved in data/raw/).

1. OpenStreetMap Overpass API  -> traffic signals and pedestrian crossings within 100 m of each camera
2. OpenStreetMap Nominatim API -> district (khet) of each camera, for the Location filter
3. Google News RSS search      -> news headlines for each day of the study week (25-31 Aug 2026)

Usage:  python scripts/scrape_web.py --cameras data/cameras_base.csv
Each step is skipped when its output file already exists (delete the file to fetch again).
"""
from __future__ import annotations

import argparse
import email.utils
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pandas as pd
import requests

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
HEADERS = {"User-Agent": "bkk-helmet-watch/1.0 (university data science course project)"}
OVERPASS = ["https://overpass.kumi.systems/api/interpreter", "https://overpass-api.de/api/interpreter"]


def get(url, method="GET", tries=4, **kw):
    """GET/POST with polite retries (rate limits and flaky mirrors)."""
    for i in range(tries):
        try:
            r = requests.request(method, url, headers=HEADERS, timeout=90, **kw)
            if r.status_code == 200:
                return r
            print(f"  HTTP {r.status_code} -> retry in {10 * (i + 1)} s")
        except requests.RequestException as e:
            print("  network error:", str(e)[:80])
        time.sleep(10 * (i + 1))
    return None


def meters(lat1, lon1, lat2, lon2):
    return np.hypot((lat1 - lat2) * 111_000, (lon1 - lon2) * 108_000)


# ---------------------------------------------------------------- 1. OSM landmarks
def scrape_osm(cams: pd.DataFrame) -> pd.DataFrame:
    out = RAW / "osm_landmarks.csv"
    if out.exists():
        return pd.read_csv(out, dtype={"cam": str})
    pad = 0.003
    bbox = f"{cams.latitude.min() - pad},{cams.longitude.min() - pad},{cams.latitude.max() + pad},{cams.longitude.max() + pad}"
    query = f"""[out:json][timeout:120];
    ( node[highway=traffic_signals]({bbox});
      node[highway=crossing]({bbox});
      node[footway=crossing]({bbox}); );
    out body;"""
    nodes = None
    for url in OVERPASS:
        r = get(url, method="POST", data={"data": query})
        if r is not None:
            nodes = r.json()["elements"]
            break
    if nodes is None:
        raise SystemExit("Overpass API not reachable")
    pts = pd.DataFrame([{"lat": n["lat"], "lon": n["lon"],
                         "kind": "traffic_signals" if n.get("tags", {}).get("highway") == "traffic_signals" else "crossing"} for n in nodes])
    print("OSM nodes:", pts.kind.value_counts().to_dict())
    rows = []
    for c in cams.itertuples():
        d = meters(pts.lat.values, pts.lon.values, c.latitude, c.longitude)
        near = pts[d <= 100]
        rows.append({"cam": c.cam, "n_traffic_signals_100m": int((near.kind == "traffic_signals").sum()),
                     "n_crossings_100m": int((near.kind == "crossing").sum())})
    df = pd.DataFrame(rows)
    df.to_csv(out, index=False)
    return df


# ---------------------------------------------------------------- 2. district (reverse geocoding)
def scrape_districts(cams: pd.DataFrame) -> pd.DataFrame:
    out = RAW / "districts.csv"
    if out.exists():
        return pd.read_csv(out, dtype={"cam": str})
    rows = []
    for c in cams.itertuples():
        r = get("https://nominatim.openstreetmap.org/reverse",
                params={"lat": c.latitude, "lon": c.longitude, "format": "jsonv2", "zoom": 14, "accept-language": "en"})
        a = (r.json().get("address", {}) if r is not None else {})
        district = a.get("city_district") or a.get("suburb") or a.get("county") or a.get("quarter") or ""
        rows.append({"cam": c.cam, "district": district.replace(" District", "").replace("Khet ", "").strip(),
                     "road": a.get("road", "")})
        time.sleep(1.1)                                               # Nominatim policy: max 1 request / second
    df = pd.DataFrame(rows)
    df.to_csv(out, index=False)
    return df


# ---------------------------------------------------------------- 3. news per day
QUERIES = {
    "traffic": "Bangkok traffic",
    "motorcycle": "Bangkok motorcycle",
    "helmet": "Thailand helmet motorcycle",
    "rain": "Bangkok rain flood",
    "จราจร": "จราจร กรุงเทพ",
    "หมวกกันน็อก": "หมวกกันน็อก",
}
TOPICS = {  # keyword -> topic shown in the dashboard
    "helmet": "helmet", "หมวก": "helmet", "motorcycle": "motorcycle", "motorbike": "motorcycle", "มอเตอร์ไซค์": "motorcycle",
    "จักรยานยนต์": "motorcycle", "rain": "weather", "flood": "weather", "storm": "weather", "ฝน": "weather", "น้ำท่วม": "weather",
    "traffic": "traffic", "จราจร": "traffic", "รถติด": "traffic", "accident": "accident", "crash": "accident", "อุบัติเหตุ": "accident",
    "police": "police", "ตำรวจ": "police", "BTS": "transit", "MRT": "transit", "รถไฟฟ้า": "transit",
}


def topic_of(title: str) -> str:
    low = title.lower()
    for k, t in TOPICS.items():
        if k.lower() in low:
            return t
    return "other"


def scrape_news(days: list[str]) -> pd.DataFrame:
    out = RAW / "news.csv"
    if out.exists():
        return pd.read_csv(out)
    rows = []
    for day in days:
        nxt = (pd.Timestamp(day) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
        for qname, q in QUERIES.items():
            thai = any("฀" <= ch <= "๿" for ch in q)
            params = {"q": f"{q} after:{day} before:{nxt}", "hl": "th" if thai else "en-US", "gl": "TH" if thai else "US",
                      "ceid": "TH:th" if thai else "US:en"}
            r = get("https://news.google.com/rss/search", params=params)
            if r is None:
                continue
            for it in ET.fromstring(r.content).iter("item"):
                title = it.findtext("title") or ""
                src = it.find("source")
                pub = email.utils.parsedate_to_datetime(it.findtext("pubDate"))
                local = pd.Timestamp(pub).tz_convert("Asia/Bangkok")
                rows.append({"date": local.strftime("%Y-%m-%d"), "time": local.strftime("%H:%M"), "query": qname,
                             "title": title.rsplit(" - ", 1)[0], "source": src.text if src is not None else "",
                             "link": it.findtext("link"), "topic": topic_of(title)})
            time.sleep(1.5)
        print(day, "->", sum(r["date"] == day for r in rows), "items")
    df = pd.DataFrame(rows).drop_duplicates("title")
    df = df[df.date.isin(days)].sort_values(["date", "time"])
    df.to_csv(out, index=False)
    return df


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cameras", default=str(RAW.parent / "cameras_base.csv"))
    args = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    cams = pd.read_csv(args.cameras, dtype={"cam": str})
    print(scrape_osm(cams).describe().round(2))
    print(scrape_districts(cams).district.value_counts().head(10))
    news = scrape_news([f"2026-08-{d}" for d in range(25, 32)])
    print(news.groupby(["date", "topic"]).size().unstack(fill_value=0))
