"""About → Team: who we are, who led which part, and the project in numbers. Edit TEAM and PARTS to change the content."""
import base64
from pathlib import Path

import streamlit as st

from lib.data import header
from lib.icons import TONES

IMG = Path(__file__).resolve().parents[1] / "assets" / "team"

# photo, name, student ID, role, colour, three main tasks (kept about the same length)
TEAM = [
    ("1.jpg", "Supitcha Chantawarang", "6838309321", "Data engineering & modelling", "blue", [
        "Cleaned and prepared all 61,319 CCTV images",
        "Built and trained the two-stage helmet model",
        "Tested model accuracy and ran the statistics",
    ]),
    ("2.jpg", "Jitpinan Pho-oncharoon", "6838035321", "Dashboard design & presentation", "pink", [
        "Created the dashboard concept and page flow",
        "Designed the UX/UI and wrote all page content",
        "Built the slides and gave the presentation",
    ]),
    ("3.jpg", "Jasmin Langhein", "6838033021", "Dashboard development & web scraping", "teal", [
        "Built the interactive dashboard in Streamlit",
        "Scraped five web sources with Chutirada",
        "Linked the web data to the map and filters",
    ]),
    ("4.jpg", "Chutirada Santivorapong", "6838071921", "Product lead, insights & web scraping", "gold", [
        "Led the direction and kept it focused on users",
        "Scraped web data and shaped the city's advice",
        "Planned, recorded and edited the project video",
    ]),
]

# part of the project -> who led it (index into TEAM)
PARTS = [
    ("Data engineering (cleaning, camera selection)", [0]),
    ("Helmet model and accuracy", [0]),
    ("Web scraping (5 sources)", [2, 3]),
    ("Dashboard concept and UX/UI", [1]),
    ("Dashboard development", [2]),
    ("Insights and recommendations", [3]),
    ("Slides and presentation", [1]),
    ("Video", [3]),
]

NUMBERS = [("61,319", "CCTV images handled"), ("710", "images labelled by hand"), ("5", "web sources scraped"),
           ("2", "model stages, 84% balanced accuracy"), ("10", "dashboard pages")]


def photo_uri(file: str) -> str:
    return "data:image/jpeg;base64," + base64.b64encode((IMG / file).read_bytes()).decode()


def render():
    header("Team", "Four members, each leading one part of the project.")

    st.markdown("<div class='tnum'>" + "".join(f"<div><b>{v}</b><span>{k}</span></div>" for v, k in NUMBERS) + "</div>",
                unsafe_allow_html=True)

    st.markdown("### Who we are")
    cards = ""
    for img, name, sid, role, tone, tasks in TEAM:
        strong, soft = TONES[tone]
        items = "".join(f"<li>{t}</li>" for t in tasks)
        cards += (f"<div class='member'><div class='mtop' style='background:{strong}'></div><img src='{photo_uri(img)}' alt='{name}'/>"
                  f"<div class='mb'><div class='mrole' style='color:{strong};background:{soft}'>{role}</div>"
                  f"<div class='mname'>{name}</div><div class='mid'>{sid}</div><ul>{items}</ul></div></div>")
    st.markdown(f"<div class='tgrid'>{cards}</div>", unsafe_allow_html=True)

    st.markdown("### Who led which part")
    head = "".join(f"<th>{n.split()[0]}</th>" for _, n, *_ in TEAM)
    rows = ""
    for part, leads in PARTS:
        cells = "".join(f"<td>{f'<span class=dot style=background:{TONES[TEAM[i][4]][0]}></span>' if i in leads else ''}</td>"
                        for i in range(len(TEAM)))
        rows += f"<tr><td>{part}</td>{cells}</tr>"
    st.markdown(f"<table class='tmatrix'><tr><th>Part of the project</th>{head}</tr>{rows}</table>", unsafe_allow_html=True)

    st.write("")
    st.caption("2190513 Data Science · Project 2026/1 · Bangkok Helmet Watch")
