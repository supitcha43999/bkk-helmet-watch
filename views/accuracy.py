"""Data accuracy: confusion matrix, headline metrics, method comparison, threshold, per-frame agreement."""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from lib.data import AMBER, BLUE, GREEN, GREY, RED, header, kpi, load, plotly_style


def render():
    cams, frames, samples, boxes, news, res, acc = load()
    header("Data accuracy", "How well the model works, how we tested it fairly, and what we do where it is weak.")

    st.markdown("### How we tested it")
    st.markdown("""<div class='steps'>
<div class='step'><b>Whole cameras held out.</b> 18 cameras were never used in training. Photos from one camera look almost the same,
so a random split of photos would score too high.</div>
<div class='step'><b>Threshold tuned elsewhere.</b> The bare-head threshold was picked on a separate set of training cameras,
not on the 18 test cameras.</div>
<div class='step'><b>People are the reference.</b> Every score compares the model with heads our team labelled by hand.</div>
<div class='step'><b>Balanced accuracy, not plain accuracy.</b> 9 in 10 riders wear a helmet, so a model that always says
'helmet' would already get ~90%. Balanced accuracy averages both groups.</div></div>""", unsafe_allow_html=True)

    st.markdown("### Results on the 18 test cameras")

    cm = acc["confusion"]
    g = lambda r, c: int(cm.loc[r, c]) if (r in cm.index and c in cm.columns) else 0
    TP, FN, TN, FP = g("no_helmet", "no_helmet"), g("no_helmet", "helmet"), g("helmet", "helmet"), g("helmet", "no_helmet")
    sens, spec = TP / (TP + FN), TN / (TN + FP)
    comp = acc["compare"].set_index("model")
    two = comp.loc["R2_twostage"]
    k = st.columns(4)
    kpi(k[0], "Motorcycles found", f"{two['moto recall (IoU 0.3)']:.0%}", f"public model: {comp.loc['model A (public)', 'moto recall (IoU 0.3)']:.0%}", icon="bike", tone="blue")
    kpi(k[1], "Clear heads found", f"{two['clear heads found']:.0%}", "heads the team could judge", icon="head", tone="blue")
    kpi(k[2], "Balanced accuracy", f"{(sens + spec) / 2:.0%}", f"bare heads caught {sens:.0%} · helmets correct {spec:.0%}", icon="target", tone="grey")
    kpi(k[3], "Wrongly called bare", f"{FP / (TN + FP):.0%}", f"{FP} of {TN + FP} riders who DID wear a helmet", icon="nohelmet", tone="red")
    st.write("")

    st.markdown("### How far we improved it")
    r1 = comp.loc[[i for i in comp.index if i.startswith("R1")][0]]
    pub = comp.loc["model A (public)"]
    steps = [("Motorcycles found", pub["moto recall (IoU 0.3)"], "public model", two["moto recall (IoU 0.3)"]),
             ("Clear heads found", r1["clear heads found"], "our round 1", two["clear heads found"]),
             ("Bare heads caught", r1["no_helmet sens"], "our round 1", two["no_helmet sens"])]
    fig = go.Figure()
    fig.add_bar(y=[s[0] for s in steps], x=[s[1] for s in steps], orientation="h", name="before", marker_color="#C9CFD6",
                text=[f"{s[1]:.0%} ({s[2]})" for s in steps], textposition="inside", insidetextanchor="start")
    fig.add_bar(y=[s[0] for s in steps], x=[s[3] for s in steps], orientation="h", name="final two-stage model", marker_color=BLUE,
                text=[f"{s[3]:.0%}" for s in steps], textposition="inside", insidetextanchor="end")
    fig.update_layout(barmode="group", legend=dict(orientation="h", y=1.15))
    fig.update_xaxes(tickformat=".0%", range=[0, 1]); fig.update_yaxes(autorange="reversed")
    c = st.columns([1.6, 1], gap="medium")
    with c[0].container(border=True):
        st.plotly_chart(plotly_style(fig, 280), use_container_width=True)
        st.caption("Round 1 was tested on a different, smaller set of cameras (only 7 bare heads), so its numbers are a rough "
                   "starting point, not an exact like-for-like comparison.")
    with c[1]:
        st.markdown("""<div class='steps'>
<div class='step'><b>Labelled the hard cases on purpose.</b> Round 2 added photos likely to contain bare heads and passengers.</div>
<div class='step'><b>Two stages instead of one.</b> Find every head first, then zoom in to judge the helmet.</div>
<div class='step'><b>Bigger input (960 px).</b> Heads are only 8–15 pixels tall, so more detail helps.</div></div>""",
                    unsafe_allow_html=True)

    c = st.columns([1, 1.15], gap="medium")
    with c[0].container(border=True):
        st.markdown("**Confusion matrix (heads)**")
        norm = cm.div(cm.sum(axis=1), axis=0)
        fig = px.imshow(norm, text_auto=".0%", color_continuous_scale="Blues", zmin=0, zmax=1, aspect="auto",
                        labels=dict(x="model said", y="team label", color="share"))
        fig.update_traces(customdata=cm.values, hovertemplate="team %{y} → model %{x}: %{customdata} heads (%{z:.0%})<extra></extra>")
        fig.update_layout(coloraxis_showscale=False)
        st.plotly_chart(plotly_style(fig, 330), use_container_width=True)
        st.caption("Rows = what the team saw. 'missed' = head not found by the detector.")
    with c[1].container(border=True):
        st.markdown("**Plain-language summary**")
        st.markdown(f"""
| | |
|---|---|
| **True positive** (bare head caught) | {TP} |
| **False negative** (bare head called helmet) | {FN} |
| **True negative** (helmet called helmet) | {TN} |
| **False positive** (helmet called bare) | {FP} |
| Sensitivity · specificity | {sens:.1%} · {spec:.1%} |
| Plain accuracy (helmet vs no helmet) | {(TP + TN) / (TP + TN + FP + FN):.1%} |
| Accuracy if we always said "helmet" | {(TN + FP) / (TP + TN + FP + FN):.1%} |
""")
        st.caption("Plain accuracy looks high only because most riders wear a helmet, so we report balanced accuracy.")

    c = st.columns(2, gap="medium")
    with c[0].container(border=True):
        st.markdown("**Three methods compared**")
        m = comp.drop(index=[i for i in comp.index if "model A" in i]).copy()
        m["balanced"] = (m["no_helmet sens"] + m["helmet spec"]) / 2
        names = {"R2_yolo11s_640": "YOLO 640", "R2_yolo11s_960": "YOLO 960", "R2_twostage": "Two-stage (ours)"}
        m = m.rename(index=lambda i: names.get(i, "Round 1 YOLO"))
        fig = go.Figure()
        for metric, lab, col in [("moto recall (IoU 0.3)", "motorcycles found", GREY), ("no_helmet sens", "bare heads caught", RED),
                                 ("helmet spec", "helmets correct", GREEN), ("balanced", "balanced accuracy", BLUE)]:
            fig.add_bar(x=m.index, y=m[metric], name=lab, marker_color=col)
        fig.update_yaxes(tickformat=".0%", range=[0, 1.05])
        st.plotly_chart(plotly_style(fig, 330), use_container_width=True)
    with c[1].container(border=True):
        st.markdown("**Choosing the bare-head threshold**")
        st.caption("Tuned on separate training cameras, not on the 18 test cameras, so the test result stays fair.")
        T = np.round(np.arange(0.05, 0.96, 0.05), 2)
        se = [0.76, 0.71, 0.71, 0.71, 0.71, 0.65, 0.65, 0.65, 0.59, 0.59, 0.59, 0.59, 0.59, 0.53, 0.53, 0.47, 0.41, 0.35, 0.29]
        sp = [0.94, 0.96, 0.97, 0.97, 0.97, 0.97, 0.97, 0.97, 0.97, 0.97, 0.97, 0.97, 0.97, 0.97, 0.99, 0.99, 0.99, 0.99, 0.99]
        fig = go.Figure()
        fig.add_scatter(x=T, y=se, name="sensitivity", line=dict(color=RED, width=3))
        fig.add_scatter(x=T, y=sp, name="specificity", line=dict(color=GREEN, width=3))
        fig.add_vline(x=acc["best"]["t_no_helmet"], line_dash="dash", annotation_text=f"chosen T = {acc['best']['t_no_helmet']}")
        fig.update_xaxes(title="P(no helmet) needed to call a head bare"); fig.update_yaxes(tickformat=".0%", range=[0, 1.02])
        st.plotly_chart(plotly_style(fig, 330), use_container_width=True)

    st.markdown("### Limits, and how we handle them")
    nh_called = TP + FP + g("unclear", "no_helmet")
    gaps = [
        ("Small test set", f"Only {TP + FN} bare heads in the test cameras: bare heads caught {sens:.0%} (95% CI 61–86%), "
                           f"helmets correct {spec:.0%} (90–95%).",
         "We report the intervals, and compare methods on the same test set."),
        ("The model over-counts bare heads", f"Of {TP + FP} clear heads it called bare, {TP} really were ({TP / (TP + FP):.0%}); "
                                              f"with unclear heads, {TP} of {nh_called} ({TP / nh_called:.0%}). So the map shows ~19%, the truth is ~10.5%.",
         "Helmet rates in reports come from 950 heads checked by hand. The model is used for counts and patterns."),
        ("Camera ranking is weak", f"Model vs team bare-head rate by camera: ρ = {acc['best'].get('camera_spearman', 0.2):.2f} "
                                   f"(p = {acc['best'].get('camera_spearman_p', 0.26):.2f}). Each camera has only ~5 hand-labelled photos, "
                                   "so the reference itself is noisy.",
         "The map's no-helmet colours are labelled as a guide for where to look, not a ranking."),
        ("Not scored here", "Counting riders per motorcycle (passengers, triple riding) is not scored on its own. The best of three "
                            "methods was picked on the same 18 cameras, so scores may be slightly optimistic.",
         "Next step: label a fresh set of cameras and score passenger counts directly."),
    ]
    c = st.columns(2, gap="medium")
    for i, (t, d, fix) in enumerate(gaps):
        c[i % 2].markdown(f"<div class='gap'><b>{t}</b><br>{d}<div class='fix'><b>What we do:</b> {fix}</div></div>", unsafe_allow_html=True)
    st.write("")

    st.markdown("### Agreement on individual frames")
    lab = samples[samples.labelled & samples.found.notna() & samples.heldout]   # test cameras only (never used in training)
    c = st.columns([1.2, 1], gap="medium")
    with c[0].container(border=True):
        fig = px.histogram(lab, x="status_agree", nbins=10, color_discrete_sequence=[BLUE])
        fig.update_xaxes(title="share of found heads where model and team agree", tickformat=".0%")
        fig.update_yaxes(title="frames")
        st.plotly_chart(plotly_style(fig, 280), use_container_width=True)
    with c[1]:
        kpi(st, "Team-labelled frames, test cameras", f"{len(lab)}", "cameras the model never saw in training")
        st.write("")
        kpi(st, "Heads found (average per frame)", f"{lab.found.mean():.0%}", "team heads the model also found")
        st.write("")
        kpi(st, "Status agreement (average)", f"{lab.status_agree.mean():.0%}", "helmet / no helmet match, where the head was found")

    with st.expander("Training curves"):
        fig = go.Figure()
        for name, d in acc["train"].items():
            d.columns = [x.strip() for x in d.columns]
            col = "metrics/mAP50(B)" if "metrics/mAP50(B)" in d else "metrics/accuracy_top1"
            fig.add_scatter(x=d.epoch, y=d[col], name=f"{name} ({col.split('/')[1]})")
        fig.update_xaxes(title="epoch")
        st.plotly_chart(plotly_style(fig, 320), use_container_width=True)
