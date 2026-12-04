"""Data visualize: every chart in one place (the Overview only shows the headline ones)."""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from lib.data import AMBER, BLUE, DAYS, GREEN, GREY, RED, apply_filters, filter_panel, header, load, plotly_style


def card(title, fig, caption="", height=340):
    with st.container(border=True):
        st.markdown(f"**{title}**")
        st.plotly_chart(plotly_style(fig, height), use_container_width=True)
        if caption:
            st.caption(caption)


def render():
    cams, frames, samples, boxes, news, res, acc = load()
    filter_panel()
    header("Data visualize", "All charts of the project. The filters above apply to the model-based charts.")
    f = apply_filters(frames)

    t1, t2, t3 = st.tabs(["When", "Where", "Who & conditions"])
    with t1:
        hm = f.groupby(["date", "hour"]).riders_bikes.mean().unstack()
        hm.index = hm.index.map(DAYS)
        fig = px.imshow(hm, color_continuous_scale="Blues", aspect="auto", labels=dict(x="hour", y="", color="riders / frame"))
        card("Riders per frame by day and hour", fig, "Darker = more motorcycles with riders")
        c = st.columns(2)
        with c[0]:
            p = f.groupby("hour")[["pass2", "pass3", "riders_bikes"]].sum()
            fig = go.Figure()
            fig.add_scatter(x=p.index, y=100 * p.pass2 / p.riders_bikes, name="2+ riders %", line=dict(color=AMBER, width=3))
            fig.add_scatter(x=p.index, y=1000 * p.pass3 / p.riders_bikes, name="3+ riders per 1,000", line=dict(color=RED, width=3))
            card("Passengers and triple riding by hour", fig)
        with c[1]:
            h = f.groupby("hour")[["heads_helmet", "heads_no_helmet"]].sum()
            fig = go.Figure(go.Bar(x=h.index, y=100 * h.heads_no_helmet / (h.heads_helmet + h.heads_no_helmet), marker_color=RED))
            fig.update_yaxes(title="% of clear heads")
            card("Bare heads by hour (model estimate)", fig, "Not significant in the team labels (p = 0.20)")
    with t2:
        top = f.groupby("cam").riders_bikes.mean().nlargest(15).rename("riders").reset_index().merge(cams[["cam", "name"]], on="cam")
        fig = px.bar(top.sort_values("riders"), x="riders", y="name", orientation="h", color_discrete_sequence=[BLUE])
        fig.update_yaxes(title=None); fig.update_xaxes(title="motorcycles with riders per frame")
        card("Busiest 15 cameras", fig, height=460)
        c = st.columns(2)
        with c[0]:
            d = f.groupby("cam")[["pass2", "riders_bikes"]].sum().reset_index().merge(cams, on="cam")
            d["share"] = 100 * d.pass2 / d.riders_bikes
            fig = px.scatter(d, x="km_to_rail", y="share", hover_name="name", log_x=True, color_discrete_sequence=[BLUE])
            fig.update_xaxes(title="km to nearest BTS / MRT (log)"); fig.update_yaxes(title="% bikes with a passenger")
            card("Passengers vs distance to a rail station", fig, "No clear pattern camera by camera (ρ = 0.08)")
        with c[1]:
            d = f.groupby("district")[["pass3", "riders_bikes"]].sum()
            d = (1000 * d.pass3 / d.riders_bikes).sort_values().tail(12)
            fig = go.Figure(go.Bar(x=d.values, y=d.index, orientation="h", marker_color=RED))
            fig.update_xaxes(title="triple riding per 1,000 motorcycles")
            card("Triple riding by district", fig)
    with t3:
        c = st.columns(2)
        with c[0]:
            hc = res["human_bike_combos"]
            fig = go.Figure(go.Bar(x=100 * hc.share, y=hc.combo, orientation="h", marker_color=[GREY, RED, GREY, GREY]))
            fig.update_xaxes(title="% of bikes with a passenger"); fig.update_yaxes(autorange="reversed")
            card("Helmet combinations on two-up bikes (team labels)", fig)
        with c[1]:
            r = f.groupby("raining").riders_bikes.mean()
            fig = go.Figure(go.Bar(x=["Dry", "Raining"], y=[r.get(False, np.nan), r.get(True, np.nan)], marker_color=[AMBER, BLUE]))
            fig.update_yaxes(title="riders per frame")
            card("Rain and traffic", fig, "Same camera, same hour: −3.3% motorcycles when raining (p = 0.004)")
        lg = res["model_logit"].copy()
        lg = lg[~lg.term.str.contains("band|Intercept")]
        fig = go.Figure(go.Scatter(x=lg.odds_ratio, y=lg.term, mode="markers", marker=dict(size=11, color=BLUE),
                                   error_x=dict(type="data", symmetric=False, array=lg.ci_high - lg.odds_ratio, arrayminus=lg.odds_ratio - lg.ci_low)))
        fig.add_vline(x=1, line_dash="dash", line_color=GREY)
        fig.update_xaxes(title="odds ratio of a bare head (model, clustered by camera)", type="log")
        card("Conditions linked to bare heads", fig, "Associations, not causes")
