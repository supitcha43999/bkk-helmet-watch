"""How to use: pick a goal, follow a short illustrated walkthrough, try the colours, then jump to the right page."""
import re
from pathlib import Path

import numpy as np
import pydeck as pdk
import streamlit as st

from lib.data import CONDITIONS, LEVEL_COLORS, camera_conditions, draw_frame, header, levels, load
from lib.nav import PAGES

BOLD = re.compile(r"[*][*](.+?)[*][*]")
ITAL = re.compile(r"[*](.+?)[*]")
IMG = Path(__file__).resolve().parents[1] / "assets" / "howto"

# goal -> (page key, list of steps). Each step: screenshot, title, numbered hints matching the red badges on the screenshot.
GUIDES = {
    "Find hotspots on the map": ("map", [
        ("map_top.jpg", "Choose when and where", [
            "**News**: headlines from the day you pick. Useful when a day looks unusual.",
            "**Date**: slide to one day, or keep *All week*.",
            "**Time of day**: drag both ends, e.g. 07:00–09:00 for the morning rush.",
            "**Location**: zoom to one district."]),
        ("map_filters.jpg", "Choose what to look for", [
            "**1 · Place type**: all ticked at the start (every camera). Untick a kind of place to hide cameras that are only near it.",
            "**2 · Condition**: no helmet, carrying a passenger, or triple riding. The map colours change with it.",
            "**How to read the map**: red / yellow / green levels, and circle size by number of riders (how busy) or number of cases.",
            "**Hover** a circle for a quick card with the numbers, **click** it for photos. Red = high, yellow = medium, green = low."]),
        ("map_popup.jpg", "Read the popup", [
            "**Big numbers with icons**: bare heads, passengers and triple riding at this camera in your filters.",
            "**Sample frames**: scroll sideways. Green box = helmet, red = no helmet, yellow = unclear, blue = motorcycle.",
            "**How accurate is this?** The model's accuracy, so you know how far to trust the boxes."]),
    ]),
    "Study one camera": ("camera", [
        ("camera_top.jpg", "Pick a camera and read the summary", [
            "**Filters**: dates, hours and weekday/weekend for the whole page.",
            "**Camera list**: type a road, junction, district or camera number.",
            "**…or click a dot on the map.** The black dot is the camera you are looking at.",
            "**Key numbers** with icons: riders per frame, passengers, triple riding, bare heads, "
            "busiest hour (orange) and quietest hour (green)."]),
        ("camera_frame.jpg", "See the peak hour, frame by frame", [
            "**Photos from this camera**: the switch picks *Peak hour · every 10 minutes* or *One photo per hour*.",
            "**Peak hour**: the date and time in the orange banner, then every photo from that hour.",
            "**Hour summary**: motorcycles, passengers, triple riding and bare heads in that hour.",
            "**One card per frame** (about every 10 minutes) with its own counts. Green box = helmet, red = no helmet.",
            "**Download** this camera's hourly data as a CSV file."]),
    ]),
    "See the big picture": ("overview", [
        ("overview.jpg", "Start on Overview", [
            "Four key numbers at the top: overall no-helmet rate, passengers vs drivers, passengers and triple riding.",
            "Two charts: how many people ride on one motorcycle, and who rides without a helmet.",
            "Three findings in plain words."]),
    ]),
    "Check how accurate it is": ("accuracy", [
        ("accuracy.jpg", "Open Data → Accuracy", [
            "Headline measures: motorcycles found, heads found, balanced accuracy, false alarms.",
            "Confusion matrix: rows are what the team saw, columns are what the model said.",
            "Comparison of three methods and how the bare-head threshold was chosen."]),
    ]),
    "Download the data": ("resources", [
        ("resources.jpg", "Open Data → Resource hub", [
            "Search for a table, or browse by group.",
            "Open a table to preview it, then press **Download CSV**.",
            "References and sample CCTV frames are at the bottom."]),
    ]),
}


def walkthrough(goal: str):
    page_key, steps = GUIDES[goal]
    key = f"howto_step_{goal}"
    i = min(st.session_state.get(key, 0), len(steps) - 1)
    img, title, hints = steps[i]
    with st.container(border=True):
        top = st.columns([3, 1])
        top[0].markdown(f"**Step {i + 1} of {len(steps)} · {title}**")
        top[0].progress((i + 1) / len(steps))
        with top[1]:
            st.page_link(PAGES[page_key], label=f"Open {PAGES[page_key].title}", icon=":material/arrow_forward:")
        c = st.columns([1.7, 1], gap="large")
        c[0].image(str(IMG / img), use_container_width=True)
        with c[1]:
            html = "".join("<div class='step'>" + ITAL.sub(r"<i>\1</i>", BOLD.sub(r"<b>\1</b>", h)) + "</div>" for h in hints)
            st.markdown("<div class='steps'>" + html + "</div>", unsafe_allow_html=True)
            nav = st.columns(2)
            if nav[0].button("← Back", key=f"b_{key}", disabled=i == 0, use_container_width=True):
                st.session_state[key] = i - 1
                st.rerun()
            if nav[1].button("Next →", key=f"n_{key}", disabled=i == len(steps) - 1, type="primary", use_container_width=True):
                st.session_state[key] = i + 1
                st.rerun()


def try_it():
    """A small live map: change the condition and see how the colours move."""
    cams, frames, *_ = load()
    c = st.columns([1, 2.2], gap="large")
    with c[0]:
        cond = st.radio("Condition", list(CONDITIONS), format_func=lambda k: CONDITIONS[k]["label"], key="howto_cond")
        st.markdown("<div class='legend'><span><i style='background:#E5484D'></i>High</span><span><i style='background:#F5A524'></i>Medium</span>"
                    "<span><i style='background:#30A46C'></i>Low</span></div>", unsafe_allow_html=True)
        st.caption("Each circle is one camera. Cameras are split into three equal groups for the condition you pick: "
                   "the top third is red, the middle yellow, the bottom green. Bigger circle = more riders.")
    cc = camera_conditions(frames).merge(cams, on="cam")
    cc["level"] = levels(cc[f"v_{cond}"])
    cc["color"] = cc.level.map(LEVEL_COLORS).apply(lambda x: x + [220])
    cc["radius"] = 90 + 260 * np.sqrt(cc.bikes / cc.bikes.max())
    deck = pdk.Deck(map_style="light", initial_view_state=pdk.ViewState(latitude=13.76, longitude=100.54, zoom=10.6),
                    layers=[pdk.Layer("ScatterplotLayer", cc, get_position="[longitude, latitude]", get_radius="radius", get_fill_color="color",
                                      pickable=True, stroked=True, get_line_color=[255, 255, 255], line_width_min_pixels=1)],
                    tooltip={"text": "{name}\nlevel: {level}"})
    with c[1]:
        st.pydeck_chart(deck, height=330)
        counts = cc.level.value_counts()
        st.caption(f"{counts.get('high', 0)} red · {counts.get('medium', 0)} yellow · {counts.get('low', 0)} green cameras")


def render():
    header("How to use", "Pick what you want to do. We'll show you where to click, step by step.")

    goal = st.pills("I want to…", list(GUIDES), default="Find hotspots on the map", key="howto_goal",
                    help="Choose a goal to see a short illustrated walkthrough")
    if goal:
        walkthrough(goal)

    st.markdown("### Try it: what do the colours mean?")
    try_it()

    st.markdown("### Boxes on the CCTV frames")
    _, _, samples, *_ = load()
    s = samples[samples.reason.str.contains("bare") & samples.reason.str.contains("triple")]
    s = s if len(s) else samples
    r = s.sort_values("riders_bikes", ascending=False).iloc[0]
    c = st.columns([1.5, 1], gap="large")
    im = draw_frame(r.image)
    if im is not None:
        c[0].image(im, use_container_width=True)
    with c[1]:
        st.markdown("""<div class='steps'>
<div class='step'><b style='color:#2F6FED'>Blue</b> box: a motorcycle</div>
<div class='step'><b style='color:#30A46C'>Green</b> box: head with a helmet</div>
<div class='step'><b style='color:#E5484D'>Red</b> box: head without a helmet</div>
<div class='step'><b style='color:#F5A524'>Yellow</b> box: head too small or blurry to judge</div></div>""", unsafe_allow_html=True)
        st.caption("Heads are only 8–15 pixels tall, so some boxes will be wrong. See Data → Accuracy for how often.")

    st.markdown("### What the colours mean")
    st.markdown("""<div class='steps'>
<div class='step'><b style='color:#2F6FED'>Blue cards and charts</b>: how many riders, passengers and triple riders (traffic).</div>
<div class='step'><b style='color:#E03131'>Red</b>: riders without a helmet, the safety problem we track.</div>
<div class='step'><b style='color:#5C6670'>Grey</b>: how sure the model is (confidence, heads found).</div>
<div class='step'><b>Map only</b>: red / yellow / green = high / medium / low compared with the other cameras.</div></div>""",
                unsafe_allow_html=True)

    st.markdown("### Which numbers can I trust?")
    c = st.columns(2)
    with c[0].container(border=True):
        st.markdown("#### :material/verified: Team labels → rates")
        st.markdown("10.5% of riders, 53% of passengers and 7% of drivers ride without a helmet. These come from 950 heads checked by hand. "
                    "**Use these in reports.**")
    with c[1].container(border=True):
        st.markdown("#### :material/smart_toy: Model → counts and patterns")
        st.markdown("Riders, passengers, triple riding and time/place patterns come from the model on all 33,192 frames. "
                    "**Bare-head numbers are estimates** (the model over-counts about 1.8×).")

    st.markdown("### Questions")
    faq = [
        ("Why does the map say 'no helmet' is around 19% when the overview says 10.5%?",
         "The map uses the model, which calls some blurry heads bare. The overview uses heads the team checked by hand. "
         "Use the map to compare places and the overview for the real rate."),
        ("Why is a camera red on one condition and green on another?",
         "Colours are relative to the other cameras for the chosen condition. A busy junction can have many passengers but few triple riders."),
        ("The popup did not open again when I clicked the same camera.",
         "Press the 'Show details' button under the map, or click another camera first."),
        ("Why are there no night-time numbers?", "Frames after 18:30 were removed because helmets cannot be seen in the dark."),
        ("Can I use the data?", "Yes. Data → Resource hub has every table as a CSV, and the Camera page downloads one camera's hourly data."),
    ]
    for q, a in faq:
        with st.expander(q):
            st.write(a)
