"""Build every table the dashboard reads (run once, after scrape_web.py).

Inputs (all produced earlier in the project):
  --results  folder of bkk_results_round2.zip  (final/heads.parquet, final/motorcycles.parquet, models/*, weights/*.pt)
  --bundle   folder of bkk_colab_bundle.zip    (output/quality.csv, raw/rain_hourly.csv)
  --images   cctv_images.zip                   (raw CCTV images; only the sample frames are copied)
  --tables   folder of bkk_tables.zip          (copied to the Resource hub)

Outputs in data/:
  cameras.parquet   one row per camera: name, coordinates, district, landmark flags (scraped)
  frames.parquet    one row per analysed frame: riders, passengers, triple riding, bare heads (model)
  samples/*.jpg     ~1,500 sample frames (busiest frame of every camera-hour + condition examples + team-labelled)
  boxes.parquet     boxes on the sample frames: model (motorcycle / head + status) and team labels (heads)
  sample_accuracy.parquet  per sample frame: model confidence, and agreement with the team labels where they exist
  accuracy/*.csv, resources/*.csv, news.csv
"""
from __future__ import annotations

import argparse
import re
import shutil
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

APP = Path(__file__).resolve().parents[1]
DATA = APP / "data"


def frames_table(results: Path, bundle: Path, cams: list[str]) -> pd.DataFrame:
    q = pd.read_csv(bundle / "output" / "quality.csv", dtype={"camera_id": str}, usecols=["camera_id", "file", "timestamp", "usable"],
                    parse_dates=["timestamp"])
    q = q[q.usable & q.camera_id.isin(cams)].copy()
    q["image"] = q.file.str.split("/").str[1].str[:-4]
    M = pd.read_parquet(results / "final" / "motorcycles.parquet")
    M = M[M.n_heads > 0]
    bikes = M.groupby("image").agg(riders_bikes=("n_heads", "size"), pass2=("n_heads", lambda s: int((s >= 2).sum())),
                                   pass3=("n_heads", lambda s: int((s >= 3).sum())))
    H = pd.read_parquet(results / "final" / "heads.parquet", columns=["image", "status", "moto_id"])
    H = H[H.moto_id >= 0]
    heads = H.pivot_table(index="image", columns="status", values="moto_id", aggfunc="size", fill_value=0)
    heads = heads.reindex(columns=["helmet", "no_helmet", "unclear"], fill_value=0).add_prefix("heads_")
    rain = pd.read_csv(bundle / "raw" / "rain_hourly.csv", dtype={"camera_id": str}, parse_dates=["time"])
    rain["hour_ts"] = rain.time.dt.floor("h")
    f = q.rename(columns={"camera_id": "cam"})[["cam", "image", "timestamp"]].merge(bikes, left_on="image", right_index=True, how="left")
    f = f.merge(heads, left_on="image", right_index=True, how="left").fillna(0)
    f["hour_ts"] = f.timestamp.dt.floor("h")
    f = f.merge(rain[["camera_id", "hour_ts", "rain_mm"]].rename(columns={"camera_id": "cam"}), on=["cam", "hour_ts"], how="left")
    f["raining"] = f.rain_mm.fillna(0) >= 0.1
    f["date"] = f.timestamp.dt.strftime("%Y-%m-%d")
    f["hour"] = f.timestamp.dt.hour
    f["weekend"] = f.timestamp.dt.weekday >= 5
    for c in ["riders_bikes", "pass2", "pass3", "heads_helmet", "heads_no_helmet", "heads_unclear"]:
        f[c] = f[c].astype(int)
    return f.drop(columns=["hour_ts"]).sort_values(["cam", "timestamp"]).reset_index(drop=True)


def cameras_table(cams: pd.DataFrame) -> pd.DataFrame:
    osm = pd.read_csv(DATA / "raw" / "osm_landmarks.csv", dtype={"cam": str})
    dist = pd.read_csv(DATA / "raw" / "districts.csv", dtype={"cam": str})[["cam", "district"]]
    c = cams.merge(osm, on="cam").merge(dist, on="cam")
    c = c.rename(columns={"location_en": "name", "location": "name_th"})
    c["name"] = c.name.where(~c.name.str.contains("connect BMAcctv", na=True), c.name_th)
    c["lm_traffic_light"] = (c.view_type == "intersection") | (c.n_traffic_signals_100m > 0)
    c["lm_rail"] = c.km_to_rail <= 0.5
    c["lm_crossing"] = c.n_crossings_100m > 0
    c["lm_school"] = c.n_school > 0
    keep = ["cam", "name", "name_th", "location_detail_en", "latitude", "longitude", "district", "view_type", "km_to_rail", "nearest_station",
            "n_school", "n_market", "n_police", "near_police_box", "n_traffic_signals_100m", "n_crossings_100m",
            "lm_traffic_light", "lm_rail", "lm_crossing", "lm_school"]
    return c[keep]


def pick_samples(f: pd.DataFrame, results: Path) -> pd.DataFrame:
    picks = []
    # busiest frame of every camera x hour (Camera page: "frame at hour")
    b = f.sort_values("riders_bikes", ascending=False).drop_duplicates(["cam", "hour"])
    picks.append(b.assign(reason="busiest of hour"))
    # condition examples for the Map popup
    for col, why in [("pass3", "triple riding"), ("heads_no_helmet", "bare head"), ("pass2", "passenger")]:
        g = f[f[col] > 0].sort_values([col, "riders_bikes"], ascending=False).groupby("cam").head(3)
        picks.append(g.assign(reason=why))
    # frames labelled by the team (lets us show accuracy per image)
    hum = pd.read_csv(results / "final" / "human_heads.csv", dtype={"cam": str})
    lab = f[f.image.isin(set(hum.image))]
    picks.append(lab.groupby("cam").head(6).assign(reason="team-labelled"))
    s = pd.concat(picks)
    s = s.groupby("image").agg(reason=("reason", lambda r: ", ".join(dict.fromkeys(r))), cam=("cam", "first")).reset_index()
    s["labelled"] = s.image.isin(set(hum.image))
    return s


def copy_images(samples: pd.DataFrame, images_zip: Path):
    out = DATA / "samples"
    out.mkdir(parents=True, exist_ok=True)
    pat = re.compile(r"(\d{8})_(\d{6})\.(jpe?g|png)$", re.I)
    want = set(samples.image)
    with zipfile.ZipFile(images_zip) as z:
        for info in z.infolist():
            parts = info.filename.split("/")
            m = pat.search(parts[-1])
            if not m or len(parts) < 2:
                continue
            key = f"{parts[-2]}_{m.group(1)}_{m.group(2)}"
            if key in want and not (out / f"{key}.jpg").exists():
                data = z.read(info)
                end = data.rfind(b"\xff\xd9")                         # drop the HTML trailer found in notebook 01
                (out / f"{key}.jpg").write_bytes(data[:end + 2] if end > 0 else data)
    print("sample images:", len(list(out.glob("*.jpg"))))


def run_model(samples: pd.DataFrame, results: Path) -> pd.DataFrame:
    """Two-stage model from notebook 02 on the sample frames, keeping box coordinates."""
    import cv2
    from ultralytics import YOLO
    det = YOLO(str(results / "weights" / "cctv_head_det.pt"))
    cls = YOLO(str(results / "weights" / "cctv_head_cls.pt"))
    t_no = float(pd.read_json(results / "models" / "det_best.json", typ="series")["t_no_helmet"])
    rows = []
    for k, image in enumerate(samples.image):
        path = DATA / "samples" / f"{image}.jpg"
        img = cv2.imread(str(path))
        if img is None:
            continue
        r = det.predict(img, imgsz=960, conf=0.25, device="cpu", verbose=False)[0]
        for b, c, cf in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(), r.boxes.conf.tolist()):
            kind = det.names[int(c)]
            row = {"image": image, "source": "model", "kind": kind, "x1": b[0], "y1": b[1], "x2": b[2], "y2": b[3], "det_conf": cf,
                   "status": None, "p_no_helmet": np.nan, "p_status": np.nan}
            if kind == "head":
                x1, y1, x2, y2 = b
                m = 0.3 * max(x2 - x1, y2 - y1)
                crop = img[int(max(0, y1 - m)):int(y2 + m) + 1, int(max(0, x1 - m)):int(x2 + m) + 1]
                p = {cls.names[i]: float(v) for i, v in enumerate(cls.predict(crop, imgsz=64, device="cpu", verbose=False)[0].probs.data.tolist())}
                s = "no_helmet" if p["no_helmet"] >= t_no else max(["helmet", "unclear"], key=lambda c: p[c])
                row.update(status=s, p_no_helmet=p["no_helmet"], p_status=p[s])
            rows.append(row)
        if k % 200 == 0:
            print(k, "/", len(samples))
    return pd.DataFrame(rows)


def team_boxes(results: Path, images: set) -> pd.DataFrame:
    h = pd.read_csv(results / "final" / "human_heads.csv")
    h = h[h.image.isin(images)]
    return pd.DataFrame({"image": h.image, "source": "team", "kind": "head", "x1": h.x, "y1": h.y1, "x2": h.x + h.w,
                         "y2": h.y1 + h.head_px, "status": h.status, "role": h.role})


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    return inter / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter + 1e-9)


def sample_accuracy(boxes: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for image, g in boxes.groupby("image"):
        mh = g[(g.source == "model") & (g.kind == "head")]
        th = g[(g.source == "team") & g.status.isin(["helmet", "no_helmet"]) & (g.role != "not on bike")]
        row = {"image": image, "model_heads": len(mh), "model_bikes": int(((g.source == "model") & (g.kind == "motorcycle")).sum()),
               "mean_det_conf": g[g.source == "model"].det_conf.mean(), "mean_status_conf": mh.p_status.mean(),
               "team_clear_heads": len(th), "found": np.nan, "status_agree": np.nan}
        if len(th):
            found = agree = 0
            for t in th.itertuples():
                best = max(((iou((t.x1, t.y1, t.x2, t.y2), (m.x1, m.y1, m.x2, m.y2)), m.status) for m in mh.itertuples()), default=(0, None))
                if best[0] >= 0.3:
                    found += 1
                    agree += best[1] == t.status
            row.update(found=found / len(th), status_agree=agree / max(found, 1) if found else np.nan)
        rows.append(row)
    return pd.DataFrame(rows)


def copy_accuracy_and_resources(results: Path, tables: Path):
    acc = DATA / "accuracy"; res = DATA / "resources"
    acc.mkdir(exist_ok=True); res.mkdir(exist_ok=True)
    for f in ["det_head_confusion.csv", "detector_compare.csv", "det_best.json"]:
        shutil.copy(results / "models" / f, acc / f)
    for f in (results / "models" / "runs").glob("*/results.csv"):
        shutil.copy(f, acc / f"train_{f.parent.name}.csv")
    for f in ["human_rates.csv", "human_logit.csv", "human_bike_combos.csv", "model_vs_human.csv", "model_logit.csv", "riders_per_bike.csv",
              "rain_effect.csv", "traffic_by_camera.csv", "traffic_by_hour.csv", "passengers.csv", "driver_rule.csv", "rate_by_condition.csv"]:
        shutil.copy(results / "final" / f, res / f)
    for f in tables.glob("*.csv"):
        shutil.copy(f, res / f.name)
    for f in (DATA / "raw").glob("*.csv"):
        shutil.copy(f, res / f"scraped_{f.name}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True, type=Path)
    ap.add_argument("--bundle", required=True, type=Path)
    ap.add_argument("--images", required=True, type=Path)
    ap.add_argument("--tables", required=True, type=Path)
    ap.add_argument("--skip-model", action="store_true", help="reuse data/boxes.parquet")
    a = ap.parse_args()

    base = pd.read_csv(DATA / "cameras_base.csv", dtype={"cam": str})
    cams = cameras_table(base)
    cams.to_parquet(DATA / "cameras.parquet", index=False)
    f = frames_table(a.results, a.bundle, list(cams.cam))
    f.to_parquet(DATA / "frames.parquet", index=False)
    print("frames:", len(f), "| cameras:", f.cam.nunique())

    s = pick_samples(f, a.results)
    s.to_parquet(DATA / "samples.parquet", index=False)
    copy_images(s, a.images)
    if not a.skip_model:
        mb = run_model(s, a.results)
        boxes = pd.concat([mb, team_boxes(a.results, set(s.image))], ignore_index=True)
        boxes.to_parquet(DATA / "boxes.parquet", index=False)
    boxes = pd.read_parquet(DATA / "boxes.parquet")
    sample_accuracy(boxes).to_parquet(DATA / "sample_accuracy.parquet", index=False)
    copy_accuracy_and_resources(a.results, a.tables)
    shutil.copy(DATA / "raw" / "news.csv", DATA / "news.csv")
    print("done")
