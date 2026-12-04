"""Overview: four headline numbers, the two main questions, and three findings in one line each."""
import streamlit as st

from lib.icons import TONES, svg
from lib.data import header, load


def group_card(icon, tone, title, big, big_note, bars, foot):
    """One question per card: a big answer, then simple bars that break it down."""
    strong, soft = TONES[tone]
    rows = "".join(f"<div class='gbar'><span class='gl'>{lab}</span><div class='gt'><div style='width:{min(v, 100):.0f}%;background:{col}'></div></div>"
                   f"<span class='gv'>{v:.1f}%</span></div>" for lab, v, col in bars)
    return (f"<div class='gcard'><div class='gh'>{svg(icon, strong, 28)}<span>{title}</span></div>"
            f"<div class='gbig' style='color:{strong}'>{big}</div><div class='gnote'>{big_note}</div>{rows}"
            f"<div class='gfoot'>{foot}</div></div>")


def render():
    cams, frames, samples, boxes, news, res, acc = load()
    header("Overview", "Who rides a motorcycle in Bangkok without a helmet, and when and where? "
                       "Measured from one week of BMA traffic-camera photos.")

    hr = res["human_rates"].set_index("group")
    bikes = frames.riders_bikes.sum()
    ps, dr = hr.loc["role = passenger", "no_helmet_rate"], hr.loc["role = driver", "no_helmet_rate"]
    one = 100 * (1 - frames.pass2.sum() / bikes)
    two = 100 * (frames.pass2.sum() - frames.pass3.sum()) / bikes
    three = 100 * frames.pass3.sum() / bikes
    wd = frames[~frames.weekend].groupby("hour").riders_bikes.mean()
    am, pm = int(wd.loc[:11].idxmax()), int(wd.loc[12:].idxmax())

    # ---- 1. four headline numbers: number + 2-3 words, nothing else
    facts = [("camera", "blue", f"{frames.cam.nunique()}", "cameras"),
             ("chart", "blue", f"{len(frames):,}", "photos analysed"),
             ("bike", "blue", f"{int(bikes):,}", "motorcycles counted"),
             ("target", "grey", "84%", "model accuracy")]
    st.markdown("<div class='facts'>" + "".join(
        f"<div class='fact' style='border-top:3px solid {TONES[tn][0]}33'>"
        f"<span class='fic' style='background:{TONES[tn][1]}'>{svg(i, TONES[tn][0], 24)}</span><div><b>{v}</b><span>{lab}</span></div></div>"
        for i, tn, v, lab in facts) + "</div>", unsafe_allow_html=True)

    # ---- 2. the two questions
    g = st.columns(2, gap="medium")
    g[0].markdown(group_card(
        "nohelmet", "red", "Who rides without a helmet?", f"{hr.loc['all', 'no_helmet_rate']:.1%}", "of all riders",
        [("Drivers", 100 * dr, "#8B95A1"), ("Passengers", 100 * ps, "#E03131")],
        f"Passengers: about {ps / dr:.0f}× the drivers' rate."), unsafe_allow_html=True)
    g[1].markdown(group_card(
        "two", "blue", "How many people on one motorcycle?", f"1 in {round(100 / (two + three))}",
        "carries a passenger",
        [("1 rider", one, "#BFD2FA"), ("2 riders", two, "#7FA5F5"), ("3+ riders", three, "#2F6FED")],
        f"{int(frames.pass3.sum()):,} motorcycles carried 3 or more."), unsafe_allow_html=True)

    # ---- 3. findings: one big number, one headline, one short line
    st.markdown("### What we found")
    items = [("two", f"{ps:.0%}", "Passengers skip the helmet", f"of passengers ride without a helmet; drivers only {dr:.0%}"),
             ("peak", f"{am:02d}:00 & {pm:02d}:00", "Two rush hours", "busiest hours on weekdays"),
             ("three", f"{three:.1f}%", "Triple riding is rare", "of motorcycles carry 3+ people")]
    ins = st.columns(3, gap="medium")
    for col, (icon, big, h, line) in zip(ins, items):
        col.markdown(f"<div class='finding'><div class='fh'>{svg(icon, '#B7791F', 22)}<span>{h}</span></div>"
                     f"<div class='fbig'>{big}</div><div class='fline'>{line}</div></div>", unsafe_allow_html=True)
    st.write("")
    st.caption("Helmet rates come from 950 heads checked by hand; counts come from the model on every photo. "
               "Next: open the Map to see where, then a Camera for hour-by-hour detail.")
