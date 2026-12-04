"""Add EVERY frame (~every 10 min) of each camera's peak hour to the online sample set, with model boxes.

The busiest-of-hour sample of the peak hour fixes the day; all frames of that camera in that hour on that day are added.
Run after build_data.py (same arguments as build_data.py for --results and --images):
    python scripts/add_peak_hour_frames.py --results <bkk_results_round2 folder> --images <cctv_images.zip>
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_data import DATA, copy_images, run_model, sample_accuracy  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True, type=Path)
    ap.add_argument("--images", required=True, type=Path)
    a = ap.parse_args()

    f = pd.read_parquet(DATA / "frames.parquet")
    s = pd.read_parquet(DATA / "samples.parquet")
    peak = f.groupby(["cam", "hour"]).riders_bikes.mean().reset_index().sort_values("riders_bikes").groupby("cam").tail(1)
    busy = s[s.reason.str.contains("busiest of hour")].merge(f[["image", "date", "hour"]], on="image")
    key = busy.merge(peak[["cam", "hour"]], on=["cam", "hour"])[["cam", "date", "hour"]]
    new = f.merge(key, on=["cam", "date", "hour"])[["image", "cam"]]
    new = new[~new.image.isin(set(s.image))].assign(reason="peak hour (every frame)", labelled=False)
    s.loc[s.image.isin(set(f.merge(key, on=["cam", "date", "hour"]).image)), "reason"] += ", peak hour (every frame)"
    print("new frames:", len(new))
    copy_images(new, a.images)
    mb = run_model(new, a.results)
    boxes = pd.concat([pd.read_parquet(DATA / "boxes.parquet"), mb], ignore_index=True)
    boxes.to_parquet(DATA / "boxes.parquet", index=False)
    pd.concat([s, new], ignore_index=True).to_parquet(DATA / "samples.parquet", index=False)
    sample_accuracy(boxes).to_parquet(DATA / "sample_accuracy.parquet", index=False)
    print("done")
