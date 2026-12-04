"""Access to CCTV frames.

The app ships ~1,500 sample frames in data/samples/ (enough for the online version).
To browse EVERY frame (every ~10 minutes, all days), put the original `cctv_images.zip` (1.6 GB, from the course Drive)
in the `data/` folder, or set the environment variable BKK_IMAGES_ZIP to its path. Nothing else is needed:
the app reads frames straight out of the zip.
"""
from __future__ import annotations

import io
import os
import re
import zipfile
from pathlib import Path

import streamlit as st
from PIL import Image

DATA = Path(__file__).resolve().parents[1] / "data"
_PAT = re.compile(r"(\d{8})_(\d{6})\.(jpe?g|png)$", re.I)


def zip_path() -> Path | None:
    for p in [os.environ.get("BKK_IMAGES_ZIP"), DATA / "cctv_images.zip", DATA.parent / "cctv_images.zip"]:
        if p and Path(p).exists():
            return Path(p)
    return None


@st.cache_resource(show_spinner="Indexing the full image archive (first time only)…")
def _index(path: str) -> dict:
    """image id (camera_YYYYMMDD_HHMMSS) -> name inside the zip."""
    out = {}
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            parts = info.filename.split("/")
            m = _PAT.search(parts[-1])
            if m and len(parts) >= 2 and not info.is_dir():
                out.setdefault(f"{parts[-2]}_{m.group(1)}_{m.group(2)}", info.filename)
    return out


def full_archive_available() -> bool:
    return zip_path() is not None


@st.cache_resource
def _sample_zips() -> dict:
    """image id -> sample zip. The online version packs data/samples/ into data/samples_*.zip (fewer files to upload)."""
    out = {}
    for zp in sorted(DATA.glob("samples_*.zip")):
        with zipfile.ZipFile(zp) as z:
            for n in z.namelist():
                if n.lower().endswith(".jpg"):
                    out[Path(n).stem] = (str(zp), n)
    return out


def open_frame(image: str) -> Image.Image | None:
    """Sample frame from data/samples (folder or zips), or any frame from the full archive if it is present."""
    p = DATA / "samples" / f"{image}.jpg"
    if p.exists():
        return Image.open(p).convert("RGB")
    hit = _sample_zips().get(image)
    if hit:
        with zipfile.ZipFile(hit[0]) as z:
            return Image.open(io.BytesIO(z.read(hit[1]))).convert("RGB")
    zp = zip_path()
    if zp is None:
        return None
    name = _index(str(zp)).get(image)
    if name is None:
        return None
    with zipfile.ZipFile(zp) as z:
        data = z.read(name)
    end = data.rfind(b"\xff\xd9")                      # drop the HTML trailer stuck to the JPEGs
    return Image.open(io.BytesIO(data[:end + 2] if end > 0 else data)).convert("RGB")
