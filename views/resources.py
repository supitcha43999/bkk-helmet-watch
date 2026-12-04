"""Resource hub: every table, scraped data, references and CCTV samples, grouped and downloadable."""
import pandas as pd
import streamlit as st

from lib.data import DATA, header, load, draw_frame

GROUPS = {
    "Headline results (team labels)": {
        "human_rates": "No-helmet rate by group with 95% CI (950 clear heads)",
        "human_logit": "Logistic regression: passenger, time of day, weekend (clustered by camera)",
        "human_bike_combos": "Helmet combinations on bikes with a passenger (112 bikes)",
        "kpi_summary": "Key numbers used on the Overview page",
    },
    "Model results (every frame)": {
        "camera_summary": "One row per camera: traffic, passengers, best 2-hour window",
        "camera_hour": "Camera × hour × weekday/weekend traffic",
        "traffic_by_camera": "Motorcycles with riders per frame, by camera",
        "traffic_by_hour": "Motorcycles with riders per frame, by hour",
        "riders_per_bike": "1 / 2 / 3+ riders per motorcycle",
        "passengers": "Passengers and triple riding by time band and near schools",
        "rain_effect": "Rain vs traffic (Poisson regression)",
        "rate_by_condition": "Bare-head rate by condition (model)",
        "model_logit": "Logistic regression on model detections",
        "station_passengers": "Passengers near BTS / MRT stations",
        "enforcement_plan": "Top-10 cameras and the best checkpoint window",
    },
    "Model quality": {
        "model_accuracy_summary": "Sensitivity, specificity, balanced accuracy and more",
        "model_vs_human": "Model rate vs team-label rate by group",
        "driver_rule": "How often 'top head = driver' is right",
        "demo_heads": "Example model output, one row per head",
        "demo_bikes": "Example model output, one row per motorcycle",
        "demo_images": "Example model output, one row per frame",
    },
    "Web scraping & APIs": {
        "scraped_news": "Google News headlines for 25–31 Aug 2026 (Map page News box)",
        "scraped_osm_landmarks": "OpenStreetMap: traffic signals and crossings within 100 m of each camera",
        "scraped_districts": "OpenStreetMap Nominatim: district of each camera",
    },
    "Reference": {"data_dictionary": "What every column means"},
}

REFERENCES = [
    ("BMA traffic CCTV images (course dataset)", "61,319 images, 100 cameras, 25–31 Aug 2026"),
    ("Open-Meteo Historical Weather API", "https://open-meteo.com/"),
    ("Wikipedia (MediaWiki API) — Bangkok rail station categories", "https://en.wikipedia.org/w/api.php"),
    ("OpenStreetMap — Nominatim and Overpass APIs", "https://www.openstreetmap.org/"),
    ("Google News RSS search", "https://news.google.com/"),
    ("Ultralytics YOLO11 (detector and classifier)", "https://docs.ultralytics.com/"),
    ("Public rider model used for camera selection", "https://github.com/code-by-abrar/Bike-helmet-detection"),
]


def render():
    cams, frames, samples, boxes, news, res, acc = load()
    header("Data resource hub", "Every table behind the dashboard, the web-scraped data, our references and sample CCTV frames.")
    q = st.text_input("Search tables", placeholder="e.g. passenger, rain, camera")
    for group, items in GROUPS.items():
        st.markdown(f"### {group}")
        for key, desc in items.items():
            if key not in res or (q and q.lower() not in (key + desc).lower()):
                continue
            d = res[key]
            with st.expander(f"**{key}.csv** · {desc} · {len(d):,} rows"):
                st.dataframe(d.head(200), use_container_width=True, hide_index=True)
                st.download_button("Download CSV", d.to_csv(index=False).encode(), f"{key}.csv", "text/csv", key=f"dl_{key}",
                                   icon=":material/download:")

    st.markdown("### Dashboard tables")
    c = st.columns(3)
    for col, (name, d) in zip(c, [("cameras", cams), ("frames", frames.drop(columns=["name"])), ("sample_frames", samples)]):
        col.download_button(f"{name}.csv · {len(d):,} rows", d.to_csv(index=False).encode(), f"{name}.csv", "text/csv", key=f"dl_t_{name}",
                            icon=":material/download:", use_container_width=True)

    st.markdown("### References")
    for name, link in REFERENCES:
        st.markdown(f"- **{name}** — {link}")

    st.markdown("### CCTV sample frames")
    st.caption("Model boxes: green = helmet, red = no helmet, amber = unclear, blue = motorcycle")
    pick = samples[samples.reason.str.contains("triple|bare")].sample(min(9, len(samples)), random_state=1)
    cols = st.columns(3)
    for i, r in enumerate(pick.itertuples()):
        im = draw_frame(r.image)
        if im is not None:
            cols[i % 3].image(im, caption=f"#{r.cam} · {pd.Timestamp(r.timestamp):%a %d %b %H:%M} · {r.reason}", use_container_width=True)
