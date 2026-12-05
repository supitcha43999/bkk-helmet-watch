"""Map page: landmark + condition filters, green/yellow/red density map, news of the selected day, camera popup."""
import base64
import io

import numpy as np
import pandas as pd
import pydeck as pdk
import streamlit as st

from lib.icons import TONES, data_uri
from lib.data import (keep_tooltips_inside, CONDITIONS, DAYS, LANDMARKS, LEVEL_COLORS, apply_filters, camera_conditions, header, kpi, levels, load, draw_frame)

LANDMARK_ICONS = {"lm_traffic_light": ":material/traffic:", "lm_rail": ":material/train:", "lm_crossing": ":material/directions_walk:",
                  "lm_school": ":material/school:"}

TOPIC_LABEL = {"helmet": "Helmet", "motorcycle": "Motorcycle", "traffic": "Traffic", "weather": "Weather", "accident": "Accident",
               "police": "Police", "transit": "Transit", "other": "Bangkok"}


LOCAL = "Bangkok|BMA|Thai|Suvarnabhumi|Don Mueang|BTS|MRT|expressway|Sukhumvit|Ratchada|Rama |Silom|Pratunam|Chatuchak"
FOREIGN = "Iran|Hormuz|Gaza|Ukraine|Israel|PUBG|India|Pakistan|Maersk"


def sec(num: str, title: str, tone: str = "blue"):
    """Small numbered section title inside the filter panel; the number circle carries a soft colour."""
    strong, soft = TONES[tone]
    st.markdown(f"<div class='fsec'><span class='num' style='color:{strong};background:{soft}'>{num}</span><span>{title}</span></div>",
                unsafe_allow_html=True)


def news_box(news: pd.DataFrame, dates: list[str]):
    """Headlines scraped from Google News for the selected day(s) (scripts/scrape_web.py)."""
    n = news[news.date.isin(dates)].copy()
    local = n.title.str.contains(LOCAL, case=False, regex=True) & ~n.title.str.contains(FOREIGN, case=False, regex=True)
    n = n[local | n.title.str.contains("[\u0e00-\u0e7f]", regex=True)]          # keep Bangkok / Thai stories
    rel = n[n.topic != "other"]
    with st.container(key="map_news"):
        top = st.columns([3, 1])
        top[0].markdown("<div class='nhead'>News that day</div>", unsafe_allow_html=True)
        when = DAYS[dates[0]] if len(dates) == 1 else f"{len(dates)} days"
        top[1].caption(when)
        if n.empty:
            st.caption("No headlines found for this day.")
            return
        counts = rel.topic.value_counts()
        summary = ", ".join(f"{v} on {TOPIC_LABEL[k].lower()}" for k, v in counts.head(3).items()) or "no road-related stories"
        st.caption(f"{len(n)} headlines · {summary}")
        show = pd.concat([rel, n[n.topic == "other"]]).head(1)
        for r in show.itertuples():
            st.markdown(f"<div class='news-item'><span class='tag'>{TOPIC_LABEL[r.topic]}</span>"
                        f"<a href='{r.link}' target='_blank'>{r.title[:110]}</a><br><small>{r.source} · {DAYS.get(r.date, r.date)}</small></div>",
                        unsafe_allow_html=True)
        if len(n) > 1:
            with st.popover(f"All {len(n)} headlines", use_container_width=True):
                for r in pd.concat([rel, n[n.topic == "other"]]).itertuples():
                    st.markdown(f"<div class='news-item'><span class='tag'>{TOPIC_LABEL[r.topic]}</span>"
                                f"<a href='{r.link}' target='_blank'>{r.title}</a><br><small>{r.source} · {DAYS.get(r.date, r.date)}</small></div>",
                                unsafe_allow_html=True)


@st.dialog("Camera details", width="large")
def camera_popup(cam: str, cond: str, f: pd.DataFrame):
    cams, frames, samples, boxes, news, res, acc = load()
    c = cams.set_index("cam").loc[cam]
    g = f[f.cam == cam]
    st.markdown(f"#### {c['name']}")
    st.caption(f"Camera #{cam} · {c['district']} · {len(g):,} frames in your filter")
    k = st.columns(3)
    bikes = g.riders_bikes.sum()
    clear = g.heads_helmet.sum() + g.heads_no_helmet.sum()
    kpi(k[0], "Bare heads (model)", f"{100 * g.heads_no_helmet.sum() / max(clear, 1):.1f}%", f"{int(g.heads_no_helmet.sum()):,} heads · estimate",
        icon="nohelmet", tone="red")
    kpi(k[1], "With a passenger (2+)", f"{100 * g.pass2.sum() / max(bikes, 1):.1f}%", f"{int(g.pass2.sum()):,} motorcycles", icon="two", tone="blue")
    kpi(k[2], "Triple riding (3+)", f"{int(g.pass3.sum()):,}", f"{1000 * g.pass3.sum() / max(bikes, 1):.1f} per 1,000 motorcycles",
        icon="three", tone="blue")
    st.write("")

    reason = {"pass3": "triple riding", "no_helmet": "bare head", "pass2": "passenger"}[cond]
    s = samples[samples.cam == cam].copy()
    s["match"] = s.reason.str.contains(reason)
    s = pd.concat([s[s.match].sort_values(f"{'heads_no_helmet' if cond == 'no_helmet' else cond}", ascending=False).head(5),
                   s[~s.match & s.labelled & s.heldout].head(2), s[~s.match & s.labelled & ~s.heldout].head(1)]).drop_duplicates("image")
    st.markdown(f"**Sample frames** · *{reason}* examples first · scroll sideways for more")
    cards = []
    for r in s.itertuples():
        im = draw_frame(r.image)
        if im is None:
            continue
        buf = io.BytesIO(); im.save(buf, format="JPEG", quality=85)
        cap = f"{pd.Timestamp(r.timestamp):%a %d %b %H:%M} · {int(r.riders_bikes)} bikes"
        if r.labelled and not np.isnan(r.found):
            where = "test camera" if r.heldout else "training camera"
            cap += (f"<br><b>Team check ({where}):</b> {r.found:.0%} heads found · {r.status_agree:.0%} status agree"
                    if not np.isnan(r.status_agree) else "")
        elif not np.isnan(r.mean_status_conf):
            cap += f"<br>Model confidence {r.mean_status_conf:.0%}"
        cards.append(f"<figure><img src='data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode()}'/><figcaption>{cap}</figcaption></figure>")
    st.markdown("<div class='strip'>" + "".join(cards) + "</div>", unsafe_allow_html=True)
    st.markdown("<div class='legend'><span><i style='background:#30A46C'></i>helmet</span><span><i style='background:#E5484D'></i>no helmet</span>"
                "<span><i style='background:#F5A524'></i>unclear</span><span><i style='background:#2F6FED'></i>motorcycle</span></div>", unsafe_allow_html=True)
    lab = s[s.labelled & s.status_agree.notna() & s.heldout]
    st.markdown(
        "<div class='note'><b>How accurate is this?</b> On 18 cameras the model never saw: motorcycles found <b>85%</b>, "
        "clear heads found <b>84%</b>, helmet status balanced accuracy <b>84%</b> (bare heads caught 76%, helmets correct 93%). "
        "Blurry heads are sometimes called bare, so bare-head counts are estimates."
        + (f" On the {len(lab)} team-labelled frames above from test cameras, the model agreed with the team on "
           f"<b>{lab.status_agree.mean():.0%}</b> of the heads it found." if len(lab) else "")
        + " Frames from training cameras were seen during training, so their team check looks better than it really is."
        + "</div>", unsafe_allow_html=True)


TIP = {  # condition -> (tooltip field, icon, tone, label)
    "no_helmet": ("t_nh", "nohelmet", "red", "no helmet (model)"),
    "pass2": ("t_p2", "two", "blue", "with a passenger"),
    "pass3": ("t_p3", "three", "blue", "triple riding / 1,000"),
}


def tooltip_html(cond: str) -> str:
    """Hover card: the chosen condition big in a coloured box, the other two small, plus traffic."""
    field, ic, tone, lab = TIP[cond]
    strong, soft = TONES[tone]
    big = (f"<div style='background:{soft};border-radius:10px;padding:10px 12px;display:flex;align-items:center;gap:10px;margin:8px 0'>"
           f"<img src='{data_uri(ic, strong, 40)}'/><div><div style='font-size:30px;font-weight:800;color:{strong};line-height:1'>{{{field}}}</div>"
           f"<div style='font-size:12px;color:#5C6670'>{lab}</div></div></div>")
    small = ""
    for k, (f2, ic2, tone2, lab2) in TIP.items():
        if k == cond:
            continue
        s2, soft2 = TONES[tone2]
        small += (f"<div style='flex:1;background:{soft2};border-radius:8px;padding:6px 8px;display:flex;align-items:center;gap:6px'>"
                  f"<img src='{data_uri(ic2, s2, 22)}'/><div><b style='color:{s2};font-size:16px'>{{{f2}}}</b>"
                  f"<div style='font-size:10px;color:#5C6670'>{lab2}</div></div></div>")
    s3, soft3 = TONES["blue"]
    small += (f"<div style='flex:1;background:{soft3};border-radius:8px;padding:6px 8px;display:flex;align-items:center;gap:6px'>"
              f"<img src='{data_uri('bike', s3, 22)}'/><div><b style='color:{s3};font-size:16px'>{{t_rpf}}</b>"
              f"<div style='font-size:10px;color:#5C6670'>riders / frame</div></div></div>")
    return (f"<div style='width:260px;font-family:sans-serif'><div style='font-weight:700;font-size:14px'>{{name}}</div>"
            f"<div style='font-size:11px;color:#8B95A1'>#{{cam}} · {{district}}</div>{big}<div style='display:flex;gap:6px'>{small}</div>"
            f"<div style='font-size:11px;color:#8B95A1;margin-top:8px'>Click for photos and details</div></div>")


def render():
    cams, frames, samples, boxes, news, res, acc = load()
    header("Map", "Where do riders go without a helmet or carry extra passengers? Pick a day, a place type and a condition.")

    # ---- top row: news + date/time + location
    top = st.columns([2.3, 1], gap="medium")
    with top[0], st.container(key="map_when"):
        st.markdown("<div class='fhead'><span class='ic'>"
                    "<svg width='20' height='20' viewBox='0 0 24 24' fill='none' stroke='#2F6FED' stroke-width='2.2' stroke-linecap='round'>"
                    "<circle cx='12' cy='12' r='8.5'/><path d='M12 7.5v4.5l3 2'/></svg></span>When & where</div>", unsafe_allow_html=True)
        day_opts = ["All week"] + list(DAYS)
        day = st.select_slider("Date", day_opts, value=st.session_state.get("map_day", "All week"),
                               format_func=lambda d: DAYS.get(d, d), key="map_day")
        c2 = st.columns([1.3, 1])
        hours = c2[0].slider("Time of day", 6, 18, (6, 18), format="%d:00", key="map_hours")
        districts = sorted(cams.district.dropna().unique())
        district = c2[1].multiselect("Location (districts)", districts, key="map_district", placeholder="All of Bangkok")
    dates = list(DAYS) if day == "All week" else [day]
    with top[1]:
        news_box(news, dates)

    # ---- filters (left) + map (right)
    when = "All week" if day == "All week" else DAYS[day]
    where = "All of Bangkok" if not district else ", ".join(district[:2]) + (f" +{len(district) - 2}" if len(district) > 2 else "")
    st.markdown(f"<div class='fnow'><span class='lab'>Showing</span><span class='v'>{when}</span><span class='dot'>·</span>"
                f"<span class='v'>{hours[0]:02d}:00–{hours[1]:02d}:59</span><span class='dot'>·</span><span class='v'>{where}</span></div>",
                unsafe_allow_html=True)
    left, right = st.columns([1.3, 3], gap="large")
    with left, st.container(key="map_filters"):
        st.markdown("<div class='fhead'><span class='ic'>"
                    "<svg width='20' height='20' viewBox='0 0 24 24' fill='none' stroke='#2F6FED' stroke-width='2.2' stroke-linecap='round'>"
                    "<path d='M4 7h9M17 7h3M4 17h3M11 17h9'/><circle cx='15' cy='7' r='2'/><circle cx='9' cy='17' r='2'/></svg></span>Filters</div>", unsafe_allow_html=True)
        with st.container(key="mf_place"):
            sec("1", "Place type", "red")
            chosen = [k for k, lab in LANDMARKS.items() if st.checkbox(f"{LANDMARK_ICONS[k]} {lab}", value=True, key=f"lm_{k}")]
        st.markdown("<div class='fdiv'></div>", unsafe_allow_html=True)
        with st.container(key="mf_cond"):
            sec("2", "Condition", "red")
            cond = st.radio("Condition", list(CONDITIONS), key="map_cond", label_visibility="collapsed",
                            format_func=lambda k: f"{CONDITIONS[k]['icon']} {CONDITIONS[k]['label']}")
        st.markdown("<div class='fdiv'></div>", unsafe_allow_html=True)
        with st.container(key="mf_key"):
            sec("3", "Circle size", "red")
            size = st.radio("Circle size", ["Number of riders", "Number of cases"], key="map_size", label_visibility="collapsed",
                            help="Riders = how busy the camera is. Cases = how many no-helmet / passenger / triple-riding cases it saw.")
            st.markdown("<div class='legend'><span><i style='background:#E5484D'></i>High</span><span><i style='background:#F5A524'></i>Medium</span>"
                        "<span><i style='background:#30A46C'></i>Low</span></div>", unsafe_allow_html=True)

    f = frames[frames.date.isin(dates) & frames.hour.between(*hours)]
    cc = camera_conditions(f).merge(cams, on="cam")
    # all boxes ticked = every camera; untick a place type to drop cameras that are only near that kind of place
    lm = list(LANDMARKS)
    keep = cc[chosen].any(axis=1) if chosen else pd.Series(False, index=cc.index)
    if len(chosen) == len(lm):                       # everything ticked = every camera, also the 2 near none of these places
        keep |= ~cc[lm].any(axis=1)
    cc = cc[keep]
    if district:
        cc = cc[cc.district.isin(district)]
    with right:
        if cc.empty:
            st.info("No camera matches these filters. Tick at least one place type, or choose another location.")
            return
        val = f"v_{cond}"
        cc["level"] = levels(cc[val])
        cc["color"] = cc.level.map(LEVEL_COLORS).apply(lambda c: c + [220])
        base = cc.bikes if size == "Number of riders" else cc[f"n_{cond}"].astype(float)
        cc["radius"] = 90 + 260 * np.sqrt(base / max(base.max(), 1))
        cc["value_txt"] = cc[val].map(lambda v: "–" if pd.isna(v) else f"{v:.1f}")
        cc["count"] = cc[f"n_{cond}"].astype(int)
        cc["t_nh"] = cc.v_no_helmet.map(lambda v: "–" if pd.isna(v) else f"{v:.0f}%")
        cc["t_p2"] = cc.v_pass2.map(lambda v: "–" if pd.isna(v) else f"{v:.0f}%")
        cc["t_p3"] = cc.v_pass3.map(lambda v: "–" if pd.isna(v) else f"{v:.0f}")
        cc["t_rpf"] = cc.riders_per_frame.map(lambda v: f"{v:.1f}")
        lat, lon, zoom = (cc.latitude.mean(), cc.longitude.mean(), 11.2 if not district else (13 if len(district) == 1 else 12))
        layers = []
        layers.append(pdk.Layer("ScatterplotLayer", cc, id="cams", get_position="[longitude, latitude]", get_radius="radius",
                                get_fill_color="color", pickable=True, stroked=True, get_line_color=[255, 255, 255], line_width_min_pixels=1.5,
                                auto_highlight=True, opacity=0.95))
        unit = CONDITIONS[cond]["unit"]
        deck = pdk.Deck(map_style="light", initial_view_state=pdk.ViewState(latitude=lat, longitude=lon, zoom=zoom),
                        layers=layers, tooltip={"html": tooltip_html(cond), "style": {"backgroundColor": "white", "color": "#1B2430",
                                                "borderRadius": "12px", "boxShadow": "0 6px 24px rgba(0,0,0,.18)", "padding": "12px"}})
        keep_tooltips_inside()
        ev = st.pydeck_chart(deck, on_select="rerun", selection_mode="single-object", key="map_deck", height=560)
        if CONDITIONS[cond]["note"]:
            st.caption(CONDITIONS[cond]["note"])
        sel = (ev.selection.objects.get("cams") or [None])[0] if ev and ev.selection else None
        if sel:
            st.session_state.map_cam = sel["cam"]
            if sel["cam"] != st.session_state.get("_last_popup"):
                st.session_state._last_popup = sel["cam"]
                camera_popup(sel["cam"], cond, f)
        if st.session_state.get("map_cam") in set(cc.cam):
            name = cc.set_index("cam").loc[st.session_state.map_cam, "name"]
            if st.button(f"Show details: {name}", icon=":material/open_in_new:"):
                camera_popup(st.session_state.map_cam, cond, f)

    # ---- ranking under the map
    rank = st.container(key="map_rank")
    with rank:
        rc = "#E03131" if cond == "no_helmet" else "#2F6FED"           # red = no helmet, blue = passengers / triple riding
        st.markdown(f"<div class='rhead' style='--rc:{rc};color:{rc}'>Top 10 cameras · {CONDITIONS[cond]['label'].lower()}"
                    f"<span>{unit}</span></div>", unsafe_allow_html=True)
        if cond == "no_helmet":
            st.caption("Rough guide only: the model's no-helmet ranking of cameras is weak (see Data → Accuracy). "
                       "Use it to pick places worth checking.")
    t = cc.sort_values(val, ascending=False).head(10)[["name", "district", val, f"n_{cond}", "bikes", "level"]]
    t.columns = ["Camera", "District", CONDITIONS[cond]["label"], "Count", "Ridden motorcycles", "Level"]
    rank.dataframe(t, hide_index=True, use_container_width=True,
                 column_config={CONDITIONS[cond]["label"]: st.column_config.NumberColumn(format="%.1f")})
