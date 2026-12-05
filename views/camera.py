"""Camera page: pick a camera on the map or in the list, then see its rhythm, rider mix, unusual hours and every frame."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import pydeck as pdk
import streamlit as st

from lib.data import (keep_tooltips_inside, AMBER, BLUE, DAYS, GREEN, GREY, RED, apply_filters, cam_label, chips, draw_frame, filter_panel, header, kpi, load,
                      plotly_style)
from lib.icons import TONES, svg
from lib.images import full_archive_available

VIOLET, ORANGE = "#7048E8", "#F76707"


def camera_picker(cams: pd.DataFrame, frames: pd.DataFrame) -> str:
    """Map + searchable list, kept in sync. Click a dot or pick from the list."""
    ids = cams.sort_values("name").cam.tolist()
    labels = {r["cam"]: cam_label(r) for r in cams.to_dict("records")}
    st.session_state.setdefault("cam_pick", st.session_state.get("map_cam", "118") if st.session_state.get("map_cam", "118") in ids else ids[0])

    top = st.container()          # the list sits on top, but is drawn after the map so a click on the map can update it
    with st.container():
        traffic = frames.groupby("cam").riders_bikes.mean().rename("rpf")
        m = cams.merge(traffic, left_on="cam", right_index=True)
        sel = st.session_state.cam_pick
        m["color"] = [[27, 36, 48, 255] if c == sel else [47, 111, 237, 170] for c in m.cam]
        m["radius"] = [420 if c == sel else 120 + 40 * r for c, r in zip(m.cam, m.rpf)]
        m["rpf_txt"] = m.rpf.round(1)
        focus = m[m.cam == sel].iloc[0]
        deck = pdk.Deck(map_style="light", initial_view_state=pdk.ViewState(latitude=focus.latitude, longitude=focus.longitude, zoom=11.3),
                        layers=[pdk.Layer("ScatterplotLayer", m, id="pick", get_position="[longitude, latitude]", get_radius="radius",
                                          get_fill_color="color", pickable=True, stroked=True, get_line_color=[255, 255, 255],
                                          line_width_min_pixels=1.5, auto_highlight=True)],
                        tooltip={"html": "<div style='font-size:17px;font-weight:800;line-height:1.25;max-width:260px'>{name}</div>"
                                         "<div style='font-size:12px;color:#5C6670;margin:2px 0 6px'>#{cam} · {district}</div>"
                                         "<div style='font-size:13px'><b style='color:#2F6FED;font-size:16px'>{rpf_txt}</b> riders / frame</div>"
                                         "<div style='font-size:11px;color:#8B95A1;margin-top:4px'>click to open</div>",
                                 "style": {"backgroundColor": "white", "color": "#1B2430", "borderRadius": "10px", "padding": "10px 12px",
                                           "boxShadow": "0 6px 20px rgba(0,0,0,.18)"}})
        keep_tooltips_inside()
        ev = st.pydeck_chart(deck, on_select="rerun", selection_mode="single-object", key="cam_map", height=420)
        hit = (ev.selection.objects.get("pick") or [None])[0] if ev and ev.selection else None
        if hit and hit["cam"] != st.session_state.get("_cam_last_click"):
            st.session_state._cam_last_click = hit["cam"]
            st.session_state.cam_pick = hit["cam"]
            st.rerun()
    with top:
        st.selectbox("Camera", ids, key="cam_pick", format_func=labels.get, label_visibility="collapsed",
                     placeholder="Search a road, junction or district")
        st.caption(":material/touch_app: Type to search, or click a dot on the map · ● black = selected")
    return st.session_state.cam_pick


def frame_browser(cam: str, frames: pd.DataFrame, samples: pd.DataFrame, by_h: pd.Series):
    """Every frame (~every 10 minutes) of the camera's peak hour. With the full image archive present, any day and hour can be chosen."""
    fc = frames[frames.cam == cam]
    sampled = set(samples.image)
    full = samples[(samples.cam == cam) & samples.reason.str.contains("every frame")]          # the hour shipped with every photo
    if full_archive_available():
        c = st.columns([1.2, 2])
        days = [d for d in DAYS if d in set(fc.date)]
        best = full.date.mode().iloc[0] if len(full) else days[0]
        day = c[0].selectbox("Day", days, index=days.index(best), format_func=DAYS.get, key=f"fb_day_{cam}")
        hours = sorted(fc[fc.date == day].hour.unique())
        peak = int(full.hour.mode().iloc[0]) if len(full) and int(full.hour.mode().iloc[0]) in hours else hours[0]
        hour = c[1].select_slider("Hour", hours, value=peak, format_func=lambda h: f"{h:02d}:00", key=f"fb_hour_{cam}")
    else:
        if full.empty:
            return
        day, hour = full.date.mode().iloc[0], int(full.hour.mode().iloc[0])
        strong, soft = TONES["orange"]
        st.markdown(f"<div style='display:flex;align-items:center;gap:16px;background:{soft};border-radius:14px;padding:14px 20px;margin:4px 0 10px'>"
                    f"{svg('peak', strong, 44)}<div><div style='font-size:0.78rem;font-weight:700;letter-spacing:.06em;color:{strong}'>"
                    f"BUSIEST SINGLE HOUR OF THE WEEK</div>"
                    f"<div style='font-size:1.9rem;font-weight:800;color:#1B2430;line-height:1.15'>{DAYS[day]} · "
                    f"<span style='color:{strong}'>{hour:02d}:00–{hour:02d}:59</span></div></div></div>", unsafe_allow_html=True)
        st.caption("One photo about every 10 minutes, with the model's boxes. The 'Peak hour' card above is the average over all days, "
                   "so it can differ by an hour. Photo times are download times; the clock printed on some cameras is a few minutes off.")
    g = fc[(fc.date == day) & (fc.hour == hour)].sort_values("timestamp")

    chips([("bike", "blue", f"{int(g.riders_bikes.sum())}", "motorcycles with riders this hour"),
           ("two", "blue", f"{int(g.pass2.sum())}", "with a passenger"),
           ("three", "blue", f"{int(g.pass3.sum())}", "triple riding"),
           ("nohelmet", "red", f"{int(g.heads_no_helmet.sum())}", "bare heads (model)")])

    shown = [(r, draw_frame(r.image)) for r in g.itertuples()]
    shown = [(r, im) for r, im in shown if im is not None]                     # only frames that have a photo
    cols = st.columns(3)
    for i, (r, im) in enumerate(shown):
        with cols[i % 3].container(border=True):
            st.image(im, use_container_width=True)
            st.markdown(f"**{pd.Timestamp(r.timestamp):%H:%M}**")
            chips([("bike", "blue", f"{r.riders_bikes}", "riders"), ("two", "blue", f"{r.pass2}", "2+"),
                   ("three", "blue", f"{r.pass3}", "3+"), ("nohelmet", "red", f"{r.heads_no_helmet}", "bare")])


def render():
    cams, frames, samples, boxes, news, res, acc = load()
    filter_panel()
    header("Camera profile", "One camera in detail: when riders pass, how many carry passengers, unusual hours and every frame.")

    cam = camera_picker(cams, frames)
    c = cams.set_index("cam").loc[cam]
    all_cam = frames[frames.cam == cam]
    f = apply_filters(all_cam)
    if f.empty:
        st.warning("No frames for this camera in the current filters.")
        return
    bikes = f.riders_bikes.sum()
    by_h = f.groupby("hour").riders_bikes.mean()
    clear = f.heads_helmet.sum() + f.heads_no_helmet.sum()
    city_pass = 100 * frames.pass2.sum() / frames.riders_bikes.sum()

    k = st.columns(6)
    kpi(k[0], "Riders / frame", f"{f.riders_bikes.mean():.1f}", "motorcycles with riders", icon="bike", tone="blue")
    kpi(k[1], "With a passenger", f"{100 * f.pass2.sum() / max(bikes, 1):.1f}%", f"city {city_pass:.1f}%", icon="two", tone="blue")
    kpi(k[2], "Triple riding", f"{1000 * f.pass3.sum() / max(bikes, 1):.1f}", "per 1,000 motorcycles", icon="three", tone="blue")
    kpi(k[3], "Bare heads", f"{100 * f.heads_no_helmet.sum() / max(clear, 1):.0f}%", "of clear heads · model", icon="nohelmet", tone="red")
    kpi(k[4], "Peak hour", f"{int(by_h.idxmax()):02d}:00", f"{by_h.max():.1f} riders / frame", icon="peak", tone="orange")
    kpi(k[5], "Quietest hour", f"{int(by_h.idxmin()):02d}:00", f"{by_h.min():.1f} riders / frame", icon="quiet", tone="green")
    st.write("")

    city_rank = frames.groupby("cam").riders_bikes.mean().rank(ascending=False).get(cam, np.nan)
    pattern = "Morning peak" if by_h.idxmax() <= 10 else "Evening peak" if by_h.idxmax() >= 16 else "Daytime plateau"
    landmarks = [lab for col, lab in [("lm_traffic_light", "traffic light"), ("lm_rail", f"{c['km_to_rail']:.1f} km to {c['nearest_station']}"),
                                      ("lm_crossing", "crossing"), ("lm_school", "school nearby")] if c[col]]
    st.markdown(f"<div class='note'><b>{pattern}</b> · {c['district']} · traffic rank {int(city_rank)} of 67 · {len(all_cam):,} usable daytime frames"
                f"{' · ' + ', '.join(landmarks) if landmarks else ''}</div>", unsafe_allow_html=True)
    st.write("")

    g = st.columns([1.6, 1], gap="medium")
    with g[0].container(border=True):
        st.markdown("**Riders by hour**")
        fig = go.Figure()
        for wk, name, color in [(False, "Weekday", BLUE), (True, "Weekend", AMBER)]:
            s = f[f.weekend == wk].groupby("hour").riders_bikes.mean()
            if len(s):
                fig.add_scatter(x=s.index, y=s.values, mode="lines+markers", name=name, line=dict(color=color, width=3))
        city = apply_filters(frames).groupby("hour").riders_bikes.mean()
        fig.add_scatter(x=city.index, y=city.values, mode="lines", name="City average", line=dict(color=GREY, dash="dot"))
        fig.update_xaxes(title="Hour of day", dtick=2); fig.update_yaxes(title="Motorcycles with riders per frame", rangemode="tozero")
        st.plotly_chart(plotly_style(fig, 330), use_container_width=True)
    with g[1].container(border=True):
        st.markdown("**Riders per motorcycle (%)**")
        one = bikes - f.pass2.sum()
        mix = pd.Series({"1 rider": one, "2 riders": f.pass2.sum() - f.pass3.sum(), "3+ riders": f.pass3.sum()}) / max(bikes, 1) * 100
        fig = go.Figure(go.Bar(x=mix.index, y=mix.values, marker_color=["#2F6FED", "#7FA5F5", "#BFD2FA"], text=[f"{v:.1f}%" for v in mix.values], textposition="outside"))
        fig.update_yaxes(title="% of motorcycles", rangemode="tozero")
        st.plotly_chart(plotly_style(fig, 330), use_container_width=True)

    g = st.columns([1.6, 1], gap="medium")
    with g[0].container(border=True):
        st.markdown("**Bare heads by hour (model estimate)**")
        h = f.groupby("hour")[["heads_helmet", "heads_no_helmet"]].sum()
        rate = 100 * h.heads_no_helmet / (h.heads_helmet + h.heads_no_helmet).replace(0, np.nan)
        fig = go.Figure(go.Bar(x=rate.index, y=rate.values, marker_color=RED))
        fig.update_xaxes(title="Hour of day", dtick=2); fig.update_yaxes(title="% of clear rider heads", rangemode="tozero")
        st.plotly_chart(plotly_style(fig, 280), use_container_width=True)
        st.caption("The model over-counts bare heads about 1.8×; use this to compare hours, not as the true rate.")
    with g[1].container(border=True):
        st.markdown("**This camera vs the city**")
        cityf = apply_filters(frames)
        rows = [("Riders / frame", f.riders_bikes.mean(), cityf.riders_bikes.mean(), "{:.2f}"),
                ("With a passenger %", 100 * f.pass2.sum() / max(bikes, 1), 100 * cityf.pass2.sum() / cityf.riders_bikes.sum(), "{:.1f}"),
                ("Triple riding / 1,000", 1000 * f.pass3.sum() / max(bikes, 1), 1000 * cityf.pass3.sum() / cityf.riders_bikes.sum(), "{:.1f}"),
                ("Bare heads % (model)", 100 * f.heads_no_helmet.sum() / max(clear, 1),
                 100 * cityf.heads_no_helmet.sum() / (cityf.heads_helmet.sum() + cityf.heads_no_helmet.sum()), "{:.1f}")]
        for lab, v, cv, fmt in rows:
            arrow = "▲" if v > cv * 1.1 else "▼" if v < cv * 0.9 else "≈"
            color = RED if arrow == "▲" else GREEN if arrow == "▼" else GREY
            st.markdown(f"{lab}<br><b style='font-size:1.25rem'>{fmt.format(v)}</b> <span style='color:{color}'>{arrow}</span> "
                        f"<span style='color:#8B95A1'>city {fmt.format(cv)}</span>", unsafe_allow_html=True)

    # ---- unusual hours
    st.markdown("### Unusual hours")
    hh = f.groupby(["date", "hour"]).agg(riders=("riders_bikes", "mean"), frames=("image", "size")).reset_index()
    base = all_cam.groupby(["hour", "weekend"]).riders_bikes.agg(["mean", "std"]).reset_index()
    hh["weekend"] = pd.to_datetime(hh.date).dt.weekday >= 5
    hh = hh.merge(base, on=["hour", "weekend"])
    hh["z"] = (hh.riders - hh["mean"]) / (hh["std"] / np.sqrt(hh.frames)).replace(0, np.nan)
    odd = hh[hh.z.abs() >= 3].sort_values("z", key=abs, ascending=False).head(8)
    if odd.empty:
        st.caption("No hour stands out for this camera in the current filters.")
    else:
        odd = odd.assign(kind=np.where(odd.z > 0, "unusually busy", "unusually quiet"), day=odd.date.map(DAYS))
        st.dataframe(odd[["day", "hour", "kind", "riders", "mean", "z"]].rename(columns={"riders": "riders / frame", "mean": "usual for this hour"}),
                     hide_index=True, use_container_width=True,
                     column_config={"riders / frame": st.column_config.NumberColumn(format="%.2f"),
                                    "usual for this hour": st.column_config.NumberColumn(format="%.2f"), "z": st.column_config.NumberColumn(format="%.1f")})
        st.caption("z = how many standard errors this hour is from the camera's usual level at the same hour (|z| ≥ 3 shown). "
                   "Check the News box on the Map page for that day.")

    # ---- busiest frame of an hour (with model boxes) + every frame of that hour
    st.markdown("### Photos from this camera")
    view = st.segmented_control("Show", ["Peak hour · every 10 minutes", "One photo per hour"], default="Peak hour · every 10 minutes",
                                key=f"photo_view_{cam}", label_visibility="collapsed")
    if view == "One photo per hour":
        st.caption("The busiest photo of each hour across the whole week. Slide to change the hour.")
        s = samples[(samples.cam == cam) & samples.reason.str.contains("busiest of hour")].sort_values("hour")
        if s.empty:
            st.caption("No sample frames for this camera.")
        else:
            hrs = sorted(s.hour.dropna().astype(int).unique())
            pick = st.select_slider("Hour", hrs, value=int(by_h.idxmax()) if int(by_h.idxmax()) in hrs else hrs[0],
                                    format_func=lambda h: f"{h:02d}:00", key=f"busy_{cam}")
            r = s[s.hour == pick].iloc[0]
            cols = st.columns([1.6, 1])
            with cols[1]:
                st.markdown(f"#### {pd.Timestamp(r.timestamp):%a %d %b · %H:%M}")
                show_team = st.toggle("Show team labels instead of model boxes", value=False, disabled=not bool(r.labelled))
                chips([("bike", "blue", f"{int(r.riders_bikes)}", "motorcycles with riders"),
                       ("two", "blue", f"{int(r.pass2)}", "with a passenger"),
                       ("three", "blue", f"{int(r.pass3)}", "triple riding")])
                if not np.isnan(r.mean_status_conf):
                    chips([("head", "grey", f"{int(r.model_heads)}", "heads found"),
                           ("nohelmet", "red", f"{int(r.heads_no_helmet)}", "bare heads"),
                           ("target", "grey", f"{r.mean_status_conf:.0%}", "model confidence")])
                st.markdown("<div class='legend'><span><i style='background:#30A46C'></i>helmet</span><span><i style='background:#E5484D'></i>no helmet</span>"
                            "<span><i style='background:#F5A524'></i>unclear</span><span><i style='background:#2F6FED'></i>motorcycle</span></div>",
                            unsafe_allow_html=True)
            im = draw_frame(r.image, show_team=show_team)
            if im is not None:
                cols[0].image(im, use_container_width=True)
    else:
        frame_browser(cam, frames, samples, by_h)

    hourly = f.groupby(["date", "hour"]).agg(frames=("image", "size"), riders=("riders_bikes", "sum"), with_passenger=("pass2", "sum"),
                                             triple=("pass3", "sum"), heads_helmet=("heads_helmet", "sum"), heads_no_helmet=("heads_no_helmet", "sum"),
                                             raining=("raining", "max")).reset_index()
    st.download_button("Download this camera's hourly data (CSV)", hourly.to_csv(index=False).encode(), f"camera_{cam}_hourly.csv",
                       "text/csv", icon=":material/download:")
