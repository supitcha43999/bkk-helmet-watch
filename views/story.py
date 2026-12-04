"""About → Project story: what we did, in the order it happened, with the obstacles we hit."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from lib.data import AMBER, BLUE, GREEN, GREY, RED, component_card, header, load, plotly_style
from lib.icons import TONES


CHAPTER_TONE = {"01": "grey", "02": "blue", "03": "blue", "04": "teal", "05": "violet", "06": "violet", "07": "violet", "08": "pink", "09": "gold"}


def chapter(num: str, title: str, intro: str = "", tone: str | None = None):
    strong, soft = TONES[tone or CHAPTER_TONE.get(num, "blue")]
    st.markdown(f"<div class='chapter'><span class='num'>{num}</span><span class='ttl'>{title}</span></div>",
                unsafe_allow_html=True)
    if intro:
        st.markdown(intro)


def tiles(items):
    st.markdown("<div class='tiles'>" + "".join(f"<div class='tile'><b>{v}</b><span>{k}</span></div>" for v, k in items) + "</div>",
                unsafe_allow_html=True)


def obstacle(title: str, text: str):
    st.markdown(f"<div class='obstacle'><div class='lab'>OBSTACLE</div><div class='h'>{title}</div>{text}</div>", unsafe_allow_html=True)


def steps(items):
    st.markdown("<div class='steps'>" + "".join(f"<div class='step'><b>{t}</b><br>{d}</div>" for t, d in items) + "</div>",
                unsafe_allow_html=True)


def render():
    cams, frames, samples, boxes, news, res, acc = load()
    header("Project story", "From 61,319 raw CCTV frames to a helmet dashboard: what we did, what we tried, what went wrong and what we learned. "
                            "Written in the order it happened.")

    c = st.columns(4)
    for col, (t, d) in zip(c, [("Data engineering", "Chapters 2–4: indexing, quality checks, camera selection, web scraping"),
                               ("Data science", "Chapters 5–7: our own labels, a two-stage model, statistics"),
                               ("Visualisation", "Chapter 8: this Streamlit dashboard"),
                               ("Insights", "Chapter 9: what the data says, with honest caveats")]):
        component_card(col, t, d)

    # 01
    chapter("01", "The brief and the data",
            "The course project: take raw CCTV images and turn them into structured data and insight, using data engineering, data science, "
            "visualisation and web data. We chose one question the city can act on: **who rides a motorcycle without a helmet, when, and where?**")
    tiles([("61,319", "frames"), ("100", "BMA cameras"), ("7 days", "25–31 Aug 2026"), ("06:00–21:00", "capture window"),
           ("~10 min", "between frames"), ("352 × 288 px", "frame size")])
    st.markdown("There are no labels, no helmet counts and no rider positions, so everything had to be measured from pixels. "
                "Worse, a rider's head is only **8–15 pixels** tall. That single fact shaped every decision after this point.")

    # 02
    chapter("02", "Data engineering: from JPEGs to a trustworthy table", "Before any chart, we had to know which frames we could trust.")
    steps([("Rename and index every frame", "The Thai file names were too long to unzip, so every file became <i>camera_date_time.jpg</i>. "
                                            "0 unreadable files; 604–631 frames per camera."),
           ("Read the hidden HTML", "About 600 bytes of web-page HTML were stuck after the end of 60,813 JPEGs. It holds the real request time, "
                                    "which matched the file names to within ~3 seconds."),
           ("Flag bad frames", "Eight checks: file cut off, blank, test pattern, broken signal, frozen camera (identical image hash), blurry, "
                               "night (after 18:30) and odd size."),
           ("Keep what is usable", "49,034 of 61,319 frames (80%) pass every check. Night alone removes 17.6%.")])
    q = pd.Series({"Night (after 18:30)": 10816, "Frozen camera": 1104, "File cut off": 506, "Blank / outage": 505, "Blurry / fog": 81,
                   "Test pattern": 33, "Broken signal": 30})
    fig = go.Figure(go.Bar(x=q.values, y=q.index, orientation="h", marker_color=[GREY] + [BLUE] * 6, text=[f"{v:,}" for v in q.values],
                           textposition="outside"))
    fig.update_yaxes(autorange="reversed"); fig.update_xaxes(title="frames removed")
    with st.container(border=True):
        st.markdown("**What the quality checks found**")
        st.plotly_chart(plotly_style(fig, 300), use_container_width=True)
    o = st.columns(2)
    with o[0]:
        obstacle("The whole city went white at once", "At 07:00 on 26 and 28 August all 100 cameras sent a white frame at the same moment. "
                 "That is an outage of the central system, not 100 broken cameras, so we flag it instead of blaming a camera.")
    with o[1]:
        obstacle("Night lights fooled the test-pattern check", "Orange street lights pushed colour saturation as high as a test pattern. "
                 "Adding a brightness condition fixed the false alarms (camera 1063).")

    # 03
    chapter("03", "Choosing cameras where a helmet is visible",
            "Some cameras sit on footbridges and look far down the road. Riders there are a few pixels tall, so nobody can judge a helmet.")
    tiles([("100", "cameras"), ("81", "pass the size rule (riders ≥ 30 px)"), ("77", "after the team checked every camera"),
           ("67", "final, after labelling"), ("33,192", "daytime frames analysed")])
    obstacle("Cameras on the edge of the rule", "Many cameras had 1 or 2 large riders in 20 sample frames, so a new random sample could flip them. "
             "We fixed the list by hand after looking at every camera, so the selection is reproducible.")

    # 04
    chapter("04", "Web scraping: three public sources and the news",
            "Cameras tell us how many people ride, not why. We added context and joined it by camera location and hour.")
    st.dataframe(pd.DataFrame([
        ("Open-Meteo API", "Hourly rain at each camera", "camera + hour", "Does rain change traffic or helmet use?"),
        ("Wikipedia (MediaWiki API)", "146 BTS / MRT / Airport Link stations", "nearest station", "Do passengers cluster near stations?"),
        ("OpenStreetMap (Nominatim)", "738 schools, markets, temples, hospitals, police", "within 500 m", "Do surroundings matter?"),
        ("OpenStreetMap (Overpass)", "Traffic signals and pedestrian crossings", "within 100 m", "Map filters: traffic light, crossing"),
        ("Google News RSS", f"{len(news)} headlines for 25–31 Aug", "date", "Explain unusual days (Map → News)"),
    ], columns=["Source", "What we collected", "Joined by", "Why it matters"]), hide_index=True, use_container_width=True)

    # 05
    chapter("05", "Our own labels",
            "No dataset of tiny Bangkok CCTV images existed, so we built a labelling website and labelled 710 images as a team.")
    steps([("Round 1: random", "About 5 images per camera. Bare heads are rare (about 1 in 8), and the first model caught only 29% of them."),
           ("Round 2: targeted", "Images likely to contain bare heads, plus bikes with passengers, chosen with help from the round-1 model."),
           ("Roles", "Each head marked as driver, passenger or pedestrian. Every head started as 'unclear', so a person always made the call.")])
    obstacle("'Top head = driver' is wrong half the time", "Cameras see bikes coming towards them and going away. The simple rule was right only 42% "
             "of the time, so every driver/passenger result uses the roles we marked by hand.")

    # 06
    chapter("06", "The model: two stages beat one big detector")
    comp = acc["compare"].set_index("model")
    m = comp.drop(index=[i for i in comp.index if "model A" in i])
    names = {"R2_yolo11s_640": "YOLO 640", "R2_yolo11s_960": "YOLO 960", "R2_twostage": "Two-stage (ours)"}
    m = m.rename(index=lambda i: names.get(i, "Round 1 YOLO"))
    fig = go.Figure()
    fig.add_bar(x=m.index, y=m["no_helmet sens"], name="bare heads caught", marker_color=RED)
    fig.add_bar(x=m.index, y=m["clear heads found"], name="clear heads found", marker_color=BLUE)
    fig.add_bar(x=m.index, y=m["moto recall (IoU 0.3)"], name="motorcycles found", marker_color=GREY)
    fig.update_yaxes(tickformat=".0%", range=[0, 1])
    c = st.columns([1, 1.2], gap="medium")
    with c[0]:
        steps([("Find", "A detector (YOLO11s at 960 px) finds motorcycles and heads, all heads as one class."),
               ("Zoom", "Each head is cut out with a 30% margin and enlarged to 64 × 64."),
               ("Decide", "A classifier says helmet / no helmet / unclear; 'no helmet' if P ≥ 0.05, a threshold chosen on held-out cameras."),
               ("Test fairly", "18 whole cameras were kept out of training, because frames from one camera look almost the same.")])
    with c[1].container(border=True):
        st.markdown("**Tested on 18 cameras the model never saw**")
        st.plotly_chart(plotly_style(fig, 300), use_container_width=True)
    obstacle("The model over-counts bare heads", "A blurry head can look bare: the model says 19% while our labels say 11%. So helmet rates come from "
             "team labels, and the model is used to count riders, passengers and patterns.")

    # 07
    chapter("07", "Statistics", "Rates with 95% Wilson intervals; logistic regression with errors clustered by camera; rain tested with a "
                                "Poisson model comparing the same camera at the same hour.")

    # 08
    chapter("08", "This dashboard", "Built in Streamlit following the course's seven dashboard-design steps: purpose first, few clear metrics, "
                                    "chart types matched to the question, one colour meaning per colour, and pre-computed tables for speed.")

    # 09
    chapter("09", "What the data says")
    hr = res["human_rates"].set_index("group")
    tiles([(f"{hr.loc['all', 'no_helmet_rate']:.1%}", "riders without a helmet (team labels)"),
           (f"{hr.loc['role = passenger', 'no_helmet_rate']:.0%} vs {hr.loc['role = driver', 'no_helmet_rate']:.0%}", "passengers vs drivers"),
           ("44%", "of two-up bikes: helmet on the driver only"), ("08:00 · 17:00", "weekday peaks"), ("−3.3%", "motorcycles when it rains")])
    st.markdown("**Caveats:** one week in the rainy season, daylight only, 67 locations; time-of-day and weekend effects on helmet use are not "
                "significant; surroundings show links, not causes.")
    st.markdown("**What we learned:** look at the raw bytes when a library complains; label the hard cases on purpose; test on places the model "
                "has never seen; and let each data source do only the job it is good at.")
