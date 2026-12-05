"""Bangkok Helmet Watch — Streamlit dashboard.

Run:  streamlit run streamlit_app.py
Pages live in views/, shared data helpers in lib/data.py, data tables in data/ (built by scripts/build_data.py).
"""
import streamlit as st

st.set_page_config(page_title="Bangkok Helmet Watch", page_icon=":material/two_wheeler:", layout="wide")

from lib import cards  # noqa: E402  (bordered containers become white cards, see lib/cards.py)
cards.install()
cards.reset()

st.markdown("""
<style>
.block-container {padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1250px;}
div.page-title {font-size: 2.1rem; font-weight: 700; margin: 0.4rem 0 0.1rem 0; color: #1B2430;}
p.page-sub {color: #5C6670; font-size: 1.05rem; margin-bottom: 1.2rem;}
.chips span {display: inline-block; border: 1px solid #DDE2E8; border-radius: 999px; padding: 4px 12px; margin: 0 6px 6px 0;
             font-size: 0.82rem; color: #5C6670; background: #FFFFFF;}
.chips b {color: #1B2430; font-weight: 600; margin-left: 4px;}
.kpi {border: 1px solid #E3E7EC; border-radius: 14px; padding: 14px 18px; background: #FFFFFF; height: 100%;}
.kpi-l {font-size: 0.85rem; color: #5C6670;}
.kpi-v {font-size: 2.1rem; font-weight: 700; color: #1B2430; line-height: 1.25;}
.kpi-n {font-size: 0.78rem; color: #8B95A1;}
.note {background: #FFFFFF; border: 1px solid #DDE2E9; border-left: 4px solid #2F6FED; border-radius: 10px; padding: 10px 14px; color: #3D4752; font-size: 0.9rem;}
.legend span {display: inline-block; margin-right: 14px; font-size: 0.85rem; color: #3D4752;}
.legend i {display: inline-block; width: 12px; height: 12px; border-radius: 50%; margin-right: 6px; vertical-align: -1px;}
.fhead {display: flex; align-items: center; gap: 10px; font-size: 1.15rem; font-weight: 800; color: #1B2430; margin-bottom: 2px;}
.fhead .ic {background: #E8EFFE; border-radius: 10px; width: 34px; height: 34px; display: flex; align-items: center; justify-content: center;}
.fsec {display: flex; align-items: center; gap: 8px; font-weight: 700; font-size: 0.95rem; color: #1B2430; margin: 4px 0 4px;}
.fsec .num {font-size: 0.85rem; font-weight: 800; border-radius: 50%; width: 24px; height: 24px; display: inline-flex; align-items: center;
            justify-content: center; background: #E8EFFE; color: #2F6FED;}
.st-key-map_when, .st-key-map_filters, .st-key-map_rank {background: #FFFFFF; border: 1px solid #DDE2E9; border-radius: 14px; padding: 14px 16px;
  box-shadow: 0 1px 3px rgba(27,36,48,.06), 0 4px 14px rgba(27,36,48,.05);}
.st-key-map_when {border-top: 4px solid #2F6FED;}
.st-key-map_news {background: transparent; border: 1px dashed #CDD3DB; border-radius: 14px; padding: 10px 12px; font-size: 0.8rem; opacity: .92;}
.st-key-map_news .news-item {font-size: 0.76rem; border-bottom-color: #DDE2E9;}
.st-key-map_news .nhead {font-size: 0.82rem; font-weight: 700; color: #5C6670;}
[data-testid="stMain"] h3 {display: flex; align-items: center;}
[data-testid="stMain"] h3::before {content: ""; flex: 0 0 auto; width: 9px; height: 1em; background: #F76707; border-radius: 0 6px 6px 0; margin-right: 12px;}
.st-key-map_rank {margin-top: 10px;}
.gap {background: #FFFFFF; border: 1px solid #E3E7EC; border-left: 5px solid #8B95A1; border-radius: 10px; padding: 12px 16px;
       margin-bottom: 12px; font-size: 0.9rem; color: #3D4652;}
.gap b {color: #1B2430; font-size: 1rem;}
.gap .fix {margin-top: 8px; padding: 8px 10px; background: #E6F5E9; border-radius: 8px; color: #1B2430;}
.gap .fix b {color: #2B8A3E; font-size: 0.9rem;}
.tgrid {display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin: 6px 0 18px;}
@media (max-width: 1000px) {.tgrid {grid-template-columns: repeat(2, 1fr);}}
.member .mtop {height: 6px;}
.tnum {display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin: 4px 0 18px;}
.tnum div {background: #FFFFFF; border: 1px solid #DDE2E9; border-radius: 12px; padding: 12px 14px;}
.tnum b {display: block; font-size: 1.5rem; color: #1B2430; line-height: 1.1;}
.tnum span {font-size: 0.8rem; color: #5C6670;}
.tmatrix {width: 100%; border-collapse: separate; border-spacing: 0; background: #FFFFFF; border: 1px solid #DDE2E9; border-radius: 14px; overflow: hidden;}
.tmatrix th, .tmatrix td {padding: 10px 14px; font-size: 0.9rem; border-bottom: 1px solid #EEF1F4; text-align: center;}
.tmatrix th {background: #F7F8FA; color: #1B2430; font-weight: 700;}
.tmatrix td:first-child, .tmatrix th:first-child {text-align: left;}
.tmatrix tr:last-child td {border-bottom: none;}
.tmatrix .dot {display: inline-block; width: 14px; height: 14px; border-radius: 50%;}
.member {background: #FFFFFF; border: 1px solid #DDE2E9; border-radius: 16px; overflow: hidden; height: 100%;
          box-shadow: 0 2px 10px rgba(27,36,48,.05);}
.member img {width: 100%; aspect-ratio: 4 / 5; object-fit: cover; display: block;}
.member .mb {padding: 12px 16px 14px;}
.member .mrole {display: inline-block; font-size: 0.75rem; font-weight: 800; border-radius: 6px; padding: 2px 8px; margin-bottom: 8px;}
.member .mname {font-size: 1.08rem; font-weight: 800; color: #1B2430; line-height: 1.25;}
.member .mid {font-size: 0.82rem; color: #8B95A1; margin-bottom: 6px;}
.member ul {margin: 0; padding-left: 18px; font-size: 0.86rem; color: #3D4652;}
.member li {margin-bottom: 3px;}
.fnow {display: flex; align-items: center; flex-wrap: wrap; gap: 10px; background: #FFF6DB; border-left: 6px solid #F5A524;
        border-radius: 0 12px 12px 0; padding: 10px 18px; margin: 14px 0 12px;}
.fnow .lab {font-size: 0.78rem; font-weight: 800; letter-spacing: .06em; text-transform: uppercase; color: #9A6A00; margin-right: 6px;}
.fnow .v {font-size: 1.35rem; font-weight: 800; color: #1B2430;}
.fnow .dot {color: #8B95A1; font-size: 1.2rem;}
.rhead {display: flex; align-items: center; flex-wrap: wrap; gap: 8px; font-size: 1.15rem; font-weight: 800; color: #E03131; margin-bottom: 6px;}
.rhead::before {content: ""; width: 9px; height: 1.1em; background: var(--rc, #E03131); border-radius: 0 6px 6px 0; margin-right: 4px;}
.rhead span {font-size: 0.85rem; font-weight: 400; color: #8B95A1;}
.fdiv {border-top: 1px solid #EEF1F4; margin: 8px 0 4px;}
.news-item {padding: 6px 0; border-bottom: 1px solid #EEF1F4; font-size: 0.9rem;}
.news-item small {color: #8B95A1;}
.strip {display: flex; gap: 12px; overflow-x: auto; padding-bottom: 8px;}
.strip figure {flex: 0 0 300px; margin: 0;}
.strip img {width: 300px; border-radius: 8px;}
.strip figcaption {font-size: 0.78rem; color: #5C6670; margin-top: 4px;}
.chapter {display: flex; align-items: center; gap: 14px; margin: 2.2rem 0 0.4rem 0;}
.chapter::before {content: ""; flex: 0 0 auto; width: 9px; height: 1.9rem; background: #F76707; border-radius: 0 6px 6px 0; margin-right: -2px;}
.chapter .num {font-size: 1.9rem; font-weight: 800; color: #E03131; line-height: 1;}
.chapter .ttl {font-size: 1.55rem; font-weight: 700; color: #1B2430;}
.tiles {display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 10px; margin: 0.6rem 0 1rem 0;}
.tile {background: #FFFFFF; border: 1px solid #E3E7EC; border-left: 6px solid #FFC9A3; border-radius: 0 12px 12px 0; padding: 12px 14px;}
.tile b {display: block; font-size: 1.45rem; color: #1B2430;}
.tile span {font-size: 0.8rem; color: #5C6670;}
.obstacle {background: #FFF6E5; border-radius: 12px; padding: 12px 16px; margin: 8px 0;}
.obstacle .lab {font-size: 0.72rem; font-weight: 700; letter-spacing: .08em; color: #9A6A00;}
.obstacle .h {font-weight: 700; color: #1B2430; margin: 2px 0 4px 0;}
.steps {counter-reset: s; margin: 0.4rem 0 1rem 0;}
.step {background: #FFFFFF; border: 1px solid #E3E7EC; border-radius: 12px; padding: 10px 14px 10px 52px; margin-bottom: 8px; position: relative;}
.step::before {counter-increment: s; content: counter(s); position: absolute; left: 14px; top: 10px; width: 26px; height: 26px; border-radius: 50%;
               background: #2F6FED; color: #fff; font-weight: 700; text-align: center; line-height: 26px; font-size: 0.85rem;}
.step b {color: #1B2430;}
.howto .step::before {background: #F76707 !important; color: #FFFFFF !important;}
.flow {display: flex; flex-wrap: nowrap; overflow-x: auto; align-items: stretch; gap: 8px; margin: 0.6rem 0 1rem 0;}
.flow .box {flex: 1 1 0; min-width: 0; background: #FFFFFF; border: 1px solid #E3E7EC; border-radius: 12px; padding: 10px 12px; font-size: 0.85rem; color: #3D4752;}
.flow .box b {display: block; color: #1B2430; font-size: 0.95rem; margin-bottom: 2px;}
.flow .box.hl {background: #EEF3FE; border-color: #C9D8FB;}
.mnum {display: inline-flex; align-items: center; justify-content: center; width: 24px; height: 24px; border-radius: 50%;
        background: #E8EFFE; color: #2F6FED; font-weight: 800; font-size: 0.8rem; margin-bottom: 6px; flex: 0 0 auto;}
.mlist {background: #FFFFFF; border: 1px solid #E3E7EC; border-radius: 14px; padding: 4px 18px;}
.mrow {display: flex; gap: 14px; align-items: flex-start; padding: 12px 0; border-bottom: 1px solid #EEF1F4; color: #3D4752; font-size: 0.95rem;}
.mrow:last-child {border-bottom: none;}
.mrow .mnum {margin: 2px 0 0;}
.mrow b {color: #1B2430;}
.mrow .mk {color: #2F6FED; font-weight: 700; margin-left: 8px; font-size: 0.88rem;}
.flowg {display: flex; gap: 8px; align-items: stretch; margin: 0.6rem 0 1rem 0;}
.flowg .grp {display: flex; flex-direction: column; min-width: 0;}
.flowg .grp .gl {font-size: 1.05rem; font-weight: 800; padding-bottom: 6px;
                 margin-bottom: 8px; border-bottom: 3px solid;}
.flowg .grp .flow {margin: 0; flex: 1;}
.flowg > .arrow {align-self: center; color: #8B95A1; font-size: 1.3rem; padding-top: 26px;}
.mtag {font-size: 0.72rem; font-weight: 700; border-radius: 6px; padding: 1px 7px; margin-left: 8px;}
.part {border-left: 6px solid; border-radius: 0 12px 12px 0; background: #FFFFFF; padding: 14px 16px; height: 100%; margin-bottom: 14px;}
.part.wide {height: auto; margin-bottom: 8px;}
.part .pn {font-size: 1.2rem; font-weight: 800; line-height: 1.2;}
.part .pw {font-size: 0.88rem; color: #5C6670; margin-top: 4px;}
.sgrid {display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 14px;}
@media (max-width: 900px) {.sgrid {grid-template-columns: 1fr;}}
.scard {background: #FFFFFF; border: 1px solid #E3E7EC; border-radius: 12px; padding: 12px 16px;}
.scard .st {font-size: 0.8rem; color: #8B95A1;}
.scard .st b {color: #1B2430; font-size: 0.95rem;}
.scard .sb {font-size: 1.7rem; font-weight: 800; line-height: 1.2; margin-top: 4px;}
.scard .sb span {font-size: 0.85rem; font-weight: 600; color: #5C6670; margin-left: 6px;}
.scard .sd {font-size: 0.86rem; color: #3D4652; margin-top: 2px;}
.flow .arrow {align-self: center; color: #8B95A1; font-size: 1.3rem;}
.kpi-c {text-align: center; padding: 16px 12px 12px; box-shadow: 0 2px 10px rgba(27,36,48,.05); min-height: 188px; border-radius: 14px;}
.kpi-c .kpi-v {font-size: 1.9rem; margin-top: 6px;}
.kpi-c .kpi-l {font-weight: 600; color: #3D4752;}
.ibadge {border-radius: 50%; display: flex; align-items: center; justify-content: center; margin: 0 auto;}
.chiprow {display: flex; flex-wrap: wrap; gap: 8px; margin: 6px 0 10px 0;}
.chipbox {display: flex; align-items: center; gap: 8px; border-radius: 12px; padding: 8px 12px; flex: 1 1 120px;}
.chipbox b {display: block; font-size: 1.25rem; line-height: 1.1;}
.chipbox span {font-size: 0.75rem; color: #5C6670;}
.noimg {height: 90px; border-radius: 8px; background: repeating-linear-gradient(45deg,#F1F3F6,#F1F3F6 10px,#E9ECF1 10px,#E9ECF1 20px);
        display: flex; align-items: center; justify-content: center; text-align: center; color: #8B95A1; font-size: 0.8rem;}
.page-head {display: flex; align-items: center; justify-content: flex-start; gap: 14px; margin: 0.4rem 0 0.1rem 0;}
.page-head div.page-title {margin: 0;}
.page-head .ibadge {margin: 0; flex: 0 0 auto;}
[data-testid="stSidebar"] {background: #F3F4F6; border-right: 1px solid #E3E7EC;}
[data-testid="stSidebarContent"] {display: flex; flex-direction: column;}
[data-testid="stSidebarHeader"] {order: 0;}
[data-testid="stSidebarUserContent"] {order: 1; padding-top: 0; padding-bottom: 0;}
[data-testid="stSidebarNav"] {order: 2;}
.brand {border-left: 6px solid #F76707; border-radius: 0 8px 8px 0; padding: 6px 0 6px 12px; margin: 0 0 22px;}
.brand .bl {display: block; font-size: 0.72rem; font-weight: 800; letter-spacing: .14em; color: #F76707;}
.brand .bn {display: block; font-size: 1.35rem; font-weight: 800; color: #1B2430; line-height: 1.15;}
.brand .bs {display: block; font-size: 0.76rem; color: #8B95A1; margin-top: 4px;}
[data-testid="stVerticalBlockBorderWrapper"], [class*="st-key-card_"] {background: #FFFFFF; border-radius: 14px; border-color: #DDE2E9 !important;
  box-shadow: 0 1px 3px rgba(27,36,48,.06), 0 4px 14px rgba(27,36,48,.05);}
h3 {color: #1B2430;}
.finding {background: #FFF6DB; border-radius: 14px; padding: 14px 16px; height: 100%; color: #3D4752;}
.finding .lab {font-size: 0.72rem; font-weight: 700; letter-spacing: .08em; color: #B7791F; margin-top: 6px;}
.finding .h {font-weight: 700; font-size: 1.15rem; color: #1B2430; margin: 2px 0 6px 0;}
.comp {border-radius: 14px; padding: 14px 16px; height: 100%; min-height: 150px;}
.comp .h {font-weight: 700; font-size: 1.02rem; margin: 6px 0 4px 0;}
.comp .d {font-size: 0.85rem; color: #3D4752;}
.gcard {background: #FFFFFF; border: 1px solid #E3E7EC; border-radius: 14px; padding: 16px 20px; box-shadow: 0 2px 10px rgba(27,36,48,.04);}
.gh {display: flex; align-items: center; gap: 10px; font-weight: 700; color: #1B2430; font-size: 1.05rem;}
.gbig {font-size: 2.6rem; font-weight: 800; line-height: 1.1; margin-top: 8px;}
.gnote {color: #5C6670; font-size: 0.85rem; margin-bottom: 10px;}
.gbar {display: flex; align-items: center; gap: 10px; margin: 6px 0;}
.gbar .gl {width: 90px; font-size: 0.85rem; color: #3D4752;}
.gbar .gt {flex: 1; background: #F1F3F6; border-radius: 6px; height: 14px; overflow: hidden;}
.gbar .gt div {height: 14px; border-radius: 6px;}
.gbar .gv {width: 52px; text-align: right; font-weight: 700; font-size: 0.9rem; color: #1B2430;}
.facts {display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 4px 0 14px;}
@media (max-width: 900px) {.facts {grid-template-columns: repeat(2, 1fr);}}
.fact {display: flex; gap: 12px; align-items: center; border-radius: 12px; padding: 12px 16px; border: 1px solid #E3E7EC; background: #FFFFFF;}
.fact svg {flex: 0 0 auto;}
.fact .fic {flex: 0 0 auto; width: 42px; height: 42px; border-radius: 50%; display: flex; align-items: center; justify-content: center;}
.fact b {display: block; font-size: 1.5rem; line-height: 1.1; color: #1B2430;}
.fact span {font-size: 0.82rem; color: #5C6670;}
.finding .fh {display: flex; align-items: center; gap: 8px; font-weight: 700; color: #1B2430;}
.finding .fbig {font-size: 2rem; font-weight: 800; color: #B7791F; line-height: 1.1; margin-top: 8px;}
.finding .fline {font-size: 0.88rem; color: #5C6670;}
.gfoot {font-size: 0.82rem; color: #5C6670; margin-top: 8px;}
.tag {display: inline-block; font-size: 0.72rem; padding: 1px 8px; border-radius: 999px; background: #EEF3FE; color: #2F6FED; margin-right: 6px;}
</style>""", unsafe_allow_html=True)

from lib.nav import PAGES  # noqa: E402
from views import overview, map_page, camera, accuracy, resources, visualize, how_to_use, story, method, team  # noqa: E402

with st.sidebar:
    st.markdown("<div class='brand'><span class='bl'>BANGKOK</span><span class='bn'>Helmet Watch</span>"
                "<span class='bs'>67 BMA CCTV cameras · 25–31 Aug 2026</span></div>", unsafe_allow_html=True)

PAGES.update({
    "overview": st.Page(overview.render, title="Overview", icon=":material/dashboard:", default=True),
    "map": st.Page(map_page.render, title="Map", icon=":material/map:", url_path="map"),
    "camera": st.Page(camera.render, title="Camera", icon=":material/videocam:", url_path="camera"),
    "accuracy": st.Page(accuracy.render, title="Accuracy", icon=":material/fact_check:", url_path="accuracy"),
    "resources": st.Page(resources.render, title="Resource hub", icon=":material/folder_open:", url_path="resources"),
    "visualize": st.Page(visualize.render, title="Visualize", icon=":material/insights:", url_path="visualize"),
    "story": st.Page(story.render, title="Project story", icon=":material/auto_stories:", url_path="story"),
    "method": st.Page(method.render, title="Data & method", icon=":material/menu_book:", url_path="method"),
    "team": st.Page(team.render, title="Team", icon=":material/group:", url_path="team"),
    "howto": st.Page(how_to_use.render, title="How to use", icon=":material/help:", url_path="how-to-use"),
})
pages = {
    "Explore": [PAGES["overview"], PAGES["map"], PAGES["camera"]],
    "Data": [PAGES["accuracy"], PAGES["resources"], PAGES["visualize"]],
    "About": [PAGES["story"], PAGES["method"], PAGES["team"]],
    "Help": [PAGES["howto"]],
}
st.navigation(pages, position="sidebar").run()
