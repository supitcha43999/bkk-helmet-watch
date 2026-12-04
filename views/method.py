"""About → Data & method: seven steps from CCTV photo to dashboard, then where the web data comes from."""
import pandas as pd
import streamlit as st

from lib.data import header, load
from lib.nav import PAGES


def render():
    cams, frames, samples, boxes, news, res, acc = load()
    header("Data & method", "Four parts, seven steps: from CCTV photo to the numbers in this dashboard.")

    # four parts of the project, each with its steps: (part, colour, what the part does, [(title, big number, unit, sentence)])
    parts = [
        ("Data engineering", "#2F6FED", "Turn raw photos into a clean table.", [
            ("Collect", "61,319", "photos", "One photo about every 10 minutes from 100 BMA traffic cameras, 25–31 Aug 2026."),
            ("Clean", "49,034", "usable photos", "Removed broken, blank, frozen, blurry and night photos."),
            ("Choose cameras", f"{frames.cam.nunique()}", "cameras kept", "Only cameras close enough to see a rider's head."),
        ]),
        ("Data science", "#7048E8", "Teach a model to see helmets.", [
            ("Label", "710", "photos labelled", "The team marked motorcycles, heads, helmet or not, driver or passenger."),
            ("Train a model", "84%", "balanced accuracy", "Find motorcycles and heads, then zoom in on each head: helmet or not."),
        ]),
        ("Web scraping", "#0C8599", "Add context the photos cannot show.", [
            ("Add web data", "5", "web sources", "Rain, train stations, places, traffic lights and news, matched to each camera. Sources below ↓"),
        ]),
        ("Analysis", "#B7791F", "Count, compare and test.", [
            ("Analyse", f"{int(frames.riders_bikes.sum()):,}", "motorcycles", "Counted by the model; helmet rates come from the hand labels."),
        ]),
    ]
    n = 0
    for part, col, what, steps in parts:
        left, right = st.columns([1, 3.3], gap="medium")
        left.markdown(f"<div class='part' style='border-color:{col}'><div class='pn' style='color:{col}'>{part}</div>"
                      f"<div class='pw'>{what}</div></div>", unsafe_allow_html=True)
        cards = ""
        for t, big, unit, d in steps:
            n += 1
            cards += (f"<div class='scard'><div class='st'>Step {n} · <b>{t}</b></div>"
                      f"<div class='sb' style='color:{col}'>{big}<span>{unit}</span></div><div class='sd'>{d}</div></div>")
        right.markdown(f"<div class='sgrid'>{cards}</div>", unsafe_allow_html=True)
    st.page_link(PAGES["accuracy"], label="How accurate is the model? (step 5)", icon=":material/fact_check:")

    st.write("")
    st.markdown("<div class='part wide' style='border-color:#0C8599;background:#E3F5F8'><div class='pn' style='color:#0C8599'>"
                "Web scraping · step 6 in detail</div><div class='pw'>What we pulled, and from which website.</div></div>",
                unsafe_allow_html=True)
    st.dataframe(pd.DataFrame([
        ("Open-Meteo", "open-meteo.com", "Hourly rain at every camera", "Does rain change the number of riders?"),
        ("Wikipedia", "wikipedia.org", "146 BTS / MRT / Airport Link stations", "Map filter: near BTS / MRT"),
        ("OpenStreetMap", "nominatim.openstreetmap.org", "738 schools, markets, temples, hospitals; district of each camera",
         "Map filters: school, location"),
        ("OpenStreetMap", "overpass-api.de", "343 traffic signals, 7,062 crossings", "Map filters: traffic light, crossing"),
        ("Google News", "news.google.com (RSS)", f"{len(news)} headlines, 25–31 Aug", "News box on the Map"),
    ], columns=["Source", "Website", "What we pulled", "Used for"]), hide_index=True, use_container_width=True)

    st.markdown("### Good to know")
    c = st.columns(2)
    with c[0].container(border=True):
        st.markdown("**Two kinds of numbers**\n- **Rates** (10.5%, 53% vs 7%): heads checked by hand\n"
                    "- **Counts and patterns**: the model on every photo; its bare-head counts run high")
    with c[1].container(border=True):
        st.markdown("**Limits**\n- One week, daytime only, 67 places\n- Places show links, not causes")
