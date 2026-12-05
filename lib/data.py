"""Data loading, filters and shared helpers for every page."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image, ImageDraw

from lib.icons import TONES, badge, svg
from lib.images import open_frame

DATA = Path(__file__).resolve().parents[1] / "data"

# ---------------------------------------------------------------- colours (one meaning each, used on every page)
BLUE, RED, AMBER, GREEN, GREY, INK = "#2F6FED", "#E5484D", "#F5A524", "#30A46C", "#8B95A1", "#1B2430"
LEVEL_COLORS = {"low": [48, 164, 108], "medium": [245, 165, 36], "high": [229, 72, 77]}      # green / yellow / red
STATUS_COLORS = {"helmet": (48, 164, 108), "no_helmet": (229, 72, 77), "unclear": (245, 165, 36), "motorcycle": (47, 111, 237)}

DAYS = {"2026-08-25": "Tue 25 Aug", "2026-08-26": "Wed 26 Aug", "2026-08-27": "Thu 27 Aug", "2026-08-28": "Fri 28 Aug",
        "2026-08-29": "Sat 29 Aug", "2026-08-30": "Sun 30 Aug", "2026-08-31": "Mon 31 Aug"}

LANDMARKS = {  # column in cameras.parquet -> label (scraped from OpenStreetMap + Wikipedia)
    "lm_traffic_light": "Traffic light / junction",
    "lm_rail": "Near BTS / MRT station (≤ 500 m)",
    "lm_crossing": "Pedestrian crossing (≤ 100 m)",
    "lm_school": "School nearby (≤ 500 m)",
}

CONDITIONS = {
    "no_helmet": {"label": "No helmet", "icon": ":material/do_not_disturb_on:", "unit": "% of clear rider heads",
                  "note": "Model estimate (over-counts bare heads): use it to compare places. True city-wide rate from team labels: 10.5%."},
    "pass2": {"label": "Carrying a passenger", "icon": ":material/group:", "unit": "% of ridden motorcycles", "note": ""},
    "pass3": {"label": "Triple riding", "icon": ":material/groups:", "unit": "per 1,000 ridden motorcycles", "note": ""},
}


@st.cache_data
def load():
    cams = pd.read_parquet(DATA / "cameras.parquet")
    frames = pd.read_parquet(DATA / "frames.parquet")
    samples = pd.read_parquet(DATA / "samples.parquet")
    boxes = pd.read_parquet(DATA / "boxes.parquet")
    acc = pd.read_parquet(DATA / "sample_accuracy.parquet")
    news = pd.read_csv(DATA / "news.csv")
    res = {p.stem: pd.read_csv(p) for p in sorted((DATA / "resources").glob("*.csv"))}
    accuracy = {
        "confusion": pd.read_csv(DATA / "accuracy" / "det_head_confusion.csv", index_col=0),
        "compare": pd.read_csv(DATA / "accuracy" / "detector_compare.csv"),
        "best": json.loads((DATA / "accuracy" / "det_best.json").read_text()),
        "train": {p.stem.replace("train_", ""): pd.read_csv(p) for p in (DATA / "accuracy").glob("train_*.csv")},
    }
    dup = cams.name.duplicated(keep=False)                                   # same junction, different direction
    cams.loc[dup, "name"] = cams.loc[dup, "name"] + " (" + cams.loc[dup, "location_detail_en"].fillna("").str.slice(0, 45) + ")"
    frames = frames.merge(cams[["cam", "name", "district"]], on="cam", how="left")
    samples = samples.merge(frames[["image", "timestamp", "date", "hour", "riders_bikes", "pass2", "pass3", "heads_no_helmet"]], on="image", how="left")
    samples = samples.merge(acc, on="image", how="left")
    samples["heldout"] = samples.cam.isin(set(accuracy["best"]["val_cams"]))   # camera never used in training
    return cams, frames, samples, boxes, news, res, accuracy


def cam_label(row) -> str:
    return f"{row['name']} · #{row['cam']} · {row['district']}"


# ---------------------------------------------------------------- shared filter state (date, hours, days) shown as chips
def global_filters():
    """Date / hour / day-type filters kept in session_state so every page uses the same selection."""
    ss = st.session_state
    ss.setdefault("f_days", list(DAYS))
    ss.setdefault("f_hours", (6, 18))
    ss.setdefault("f_daytype", "All")
    return ss.f_days, ss.f_hours, ss.f_daytype


def filter_panel():
    """Popover with the shared filters + a row of chips that shows what is active (like the reference site)."""
    days, hours, daytype = global_filters()
    left, right = st.columns([5, 1.1])
    with right.popover("Filters", icon=":material/tune:", use_container_width=True):
        st.multiselect("Dates", list(DAYS), format_func=DAYS.get, key="f_days")
        st.slider("Hours", 6, 18, key="f_hours")
        st.radio("Days", ["All", "Weekdays", "Weekends"], key="f_daytype", horizontal=True)
    d = st.session_state.f_days
    dtxt = "none" if not d else (f"{DAYS[d[0]][4:]} – {DAYS[d[-1]][4:]}" if len(d) == 7 else f"{len(d)} day(s)")
    h = st.session_state.f_hours
    left.markdown(
        f'<div class="chips"><span>Dates <b>{dtxt}</b></span><span>Hours <b>{h[0]:02d}:00–{h[1]:02d}:59</b></span>'
        f'<span>Days <b>{st.session_state.f_daytype}</b></span></div>', unsafe_allow_html=True)


def apply_filters(frames: pd.DataFrame) -> pd.DataFrame:
    days, hours, daytype = global_filters()
    f = frames[frames.date.isin(days) & frames.hour.between(*hours)]
    if daytype == "Weekdays":
        f = f[~f.weekend]
    elif daytype == "Weekends":
        f = f[f.weekend]
    return f


# ---------------------------------------------------------------- per-camera condition values + green / yellow / red levels
def camera_conditions(f: pd.DataFrame) -> pd.DataFrame:
    g = f.groupby("cam").agg(frames=("image", "size"), bikes=("riders_bikes", "sum"), pass2=("pass2", "sum"), pass3=("pass3", "sum"),
                             helmet=("heads_helmet", "sum"), no_helmet=("heads_no_helmet", "sum"))
    g["riders_per_frame"] = g.bikes / g.frames
    g["v_pass2"] = 100 * g.pass2 / g.bikes.replace(0, np.nan)
    g["v_pass3"] = 1000 * g.pass3 / g.bikes.replace(0, np.nan)
    g["v_no_helmet"] = 100 * g.no_helmet / (g.helmet + g.no_helmet).replace(0, np.nan)
    g["n_pass2"], g["n_pass3"], g["n_no_helmet"] = g.pass2, g.pass3, g.no_helmet
    return g.reset_index()


def levels(values: pd.Series) -> pd.Series:
    """Split cameras into thirds: low (green), medium (yellow), high (red)."""
    v = values.astype(float)
    if v.notna().sum() < 3:
        return pd.Series("medium", index=v.index)
    lo, hi = v.quantile([1 / 3, 2 / 3])
    return pd.Series(np.select([v <= lo, v <= hi], ["low", "medium"], "high"), index=v.index).where(v.notna(), "low")


# ---------------------------------------------------------------- images with boxes
@st.cache_data(max_entries=400)
def draw_frame(image: str, show_team: bool = False, scale: int = 2) -> Image.Image | None:
    """Frame enlarged x scale with boxes (model boxes exist for the sample frames; other frames are shown without boxes)."""
    im = open_frame(image)
    if im is None:
        return None
    im = im.resize((im.width * scale, im.height * scale), Image.BICUBIC)
    b = load()[3]
    b = b[(b.image == image) & (b.source == ("team" if show_team else "model"))]
    d = ImageDraw.Draw(im)
    for r in b.sort_values("kind", ascending=False).itertuples():
        color = STATUS_COLORS["motorcycle"] if r.kind == "motorcycle" else STATUS_COLORS.get(r.status, STATUS_COLORS["unclear"])
        d.rectangle([r.x1 * scale, r.y1 * scale, r.x2 * scale, r.y2 * scale], outline=color, width=1 if r.kind == "motorcycle" else 3)
    return im


PAGE_ICONS = {  # page title -> (icon, tone) shown next to the title
    "Overview": ("bike", "blue"), "Map": ("nohelmet", "blue"), "Camera profile": ("camera", "blue"), "Data accuracy": ("target", "blue"),
    "Data resource hub": ("camera", "blue"), "Data visualize": ("peak", "blue"), "Project story": ("rider", "blue"),
    "Data & method": ("target", "blue"), "How to use": ("head", "blue"),
}


def header(title: str, subtitle: str):
    icon, tone = PAGE_ICONS.get(title, ("bike", "blue"))
    st.markdown(f"<div class='page-head'>{badge(icon, tone, 52)}<div class='page-title'>{title}</div></div><p class='page-sub'>{subtitle}</p>",
                unsafe_allow_html=True)


def kpi(col, label: str, value: str, note: str = "", icon: str | None = None, tone: str = "blue"):
    """Stat card. With an icon the card is centred: icon badge on top, big value in the tone colour, label and note below."""
    if icon is None:
        col.markdown(f"<div class='kpi'><div class='kpi-l'>{label}</div><div class='kpi-v'>{value}</div>"
                     f"<div class='kpi-n'>{note}</div></div>", unsafe_allow_html=True)
        return
    strong, soft = TONES[tone]
    calm = tone in ("blue", "grey")                      # counts: calm card; problems (red) and busiest/quietest hour stand out
    top = "#C9D8FB" if tone == "blue" else ("#D5DAE0" if tone == "grey" else strong)
    vcol = "#1B2430" if calm else strong
    col.markdown(f"<div class='kpi kpi-c' style='border-top:4px solid {top}'>{badge(icon, tone)}"
                 f"<div class='kpi-v' style='color:{vcol}'>{value}</div><div class='kpi-l'>{label}</div>"
                 f"<div class='kpi-n'>{note}</div></div>", unsafe_allow_html=True)


COMPONENTS = {  # project component -> (icon, tone); same colours on Project story and Data & method
    "Data engineering": ("camera", "blue"), "Web scraping": ("globe", "teal"), "Data science": ("target", "violet"),
    "Visualisation": ("chart", "pink"), "Insights": ("bulb", "gold"),
}


def component_card(col, name: str, text: str):
    icon, tone = COMPONENTS[name]
    strong, soft = TONES[tone]
    col.markdown(f"<div class='comp' style='background:{soft}'>{svg(icon, strong, 30)}<div class='h' style='color:{strong}'>{name}</div>"
                 f"<div class='d'>{text}</div></div>", unsafe_allow_html=True)


def chips(items):
    """Row of small boxed facts with icons: items = [(icon, tone, value, label), ...]."""
    html = "".join(f"<div class='chipbox' style='background:{TONES[t][1]}'>{svg(i, TONES[t][0], 26)}"
                   f"<div><b style='color:{TONES[t][0]}'>{v}</b><span>{l}</span></div></div>" for i, t, v, l in items)
    st.markdown(f"<div class='chiprow'>{html}</div>", unsafe_allow_html=True)


def plotly_style(fig, height=340):
    fig.update_layout(template="plotly_white", height=height, margin=dict(l=10, r=10, t=30, b=10), font=dict(family="Inter, sans-serif", size=13),
                      paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title=None))
    return fig


_TOOLTIP_JS = """
<script>
// Map hover cards: if a card would spill past the right or bottom edge of the map, flip it to the left / above the cursor.
(function () {
  const doc = window.parent.document;
  if (doc.__bkkTooltipFix) return;
  doc.__bkkTooltipFix = true;
  const RE = /translate\\(\\s*(-?[\\d.]+)px,\\s*(-?[\\d.]+)px\\)/;
  function fix(t) {
    const host = t.closest('[data-testid="stDeckGlJsonChart"]');
    const m = RE.exec(t.style.transform || "");
    if (!host || !m) return;
    const x = +m[1], y = +m[2], W = host.clientWidth, H = host.clientHeight, w = t.offsetWidth, h = t.offsetHeight;
    let nx = x, ny = y;
    if (x + w > W - 6) nx = Math.max(4, x - w - 16);
    if (y + h > H - 6) ny = Math.max(4, y - h - 16);
    if (nx !== x || ny !== y) t.style.transform = "translate(" + nx + "px, " + ny + "px)";
  }
  new MutationObserver(ms => ms.forEach(m => {
    if (m.target.classList && m.target.classList.contains("deck-tooltip")) fix(m.target);
  })).observe(doc.body, {attributes: true, attributeFilter: ["style"], subtree: true});
})();
</script>
"""


def keep_tooltips_inside():
    """Call once on a page with a pydeck map: keeps hover cards inside the map near its edges."""
    import streamlit.components.v1 as components
    components.html(_TOOLTIP_JS, height=0)
