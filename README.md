# Bangkok Helmet Watch — Streamlit dashboard

## Put it online (Streamlit Community Cloud, free)

1. Create a **public** GitHub repository, e.g. `bkk-helmet-watch`.
2. Upload everything in this folder to the repository root (`streamlit_app.py` must sit at the top level, next to `requirements.txt`).
3. Go to https://share.streamlit.io, sign in with GitHub, click **Create app** → **Deploy a public app from GitHub**.
4. Repository: `<your-name>/bkk-helmet-watch` · Branch: `main` · Main file path: `streamlit_app.py` · Advanced settings: Python 3.12.
5. Click **Deploy**. The first start takes a few minutes; the link (`https://<name>.streamlit.app`) can be opened by anyone.

Sample photos are packed in `data/samples_1.zip` and `data/samples_2.zip` so the folder has under 100 files.

## Run

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Open http://localhost:8501. All the data the app needs is already in `data/`.

### Run on Google Colab

```python
!unzip -q -o /content/bkk_streamlit_app.zip -d /content
!pip -q install -r /content/streamlit_app/requirements.txt
import subprocess, time
subprocess.Popen(["streamlit", "run", "/content/streamlit_app/streamlit_app.py", "--server.port", "8501"])
time.sleep(10)
from google.colab.output import eval_js
print(eval_js("google.colab.kernel.proxyPort(8501)"))
```

## Pages (sidebar)

| Group | Page | File |
|---|---|---|
| Explore | Overview | `views/overview.py` |
| Explore | Map | `views/map_page.py` |
| Explore | Camera | `views/camera.py` |
| Data | Accuracy | `views/accuracy.py` |
| Data | Resource hub | `views/resources.py` |
| Data | Visualize | `views/visualize.py` |
| About | Project story | `views/story.py` |
| About | Data & method | `views/method.py` |
| Help | How to use (interactive walkthrough) | `views/how_to_use.py` + screenshots in `assets/howto/` |

Shared colours, filters, loading and drawing of boxes are in `lib/data.py`. Page order and the sidebar are in `streamlit_app.py` (`lib/nav.py` lets pages link to each other). The theme is in `.streamlit/config.toml`.

### Map page

| Element | How it works |
|---|---|
| **News** box | Headlines scraped from Google News for the selected date (`data/news.csv`) |
| **Date** slider | One day or the whole week |
| **Time of day** slider | Hour range |
| **Location** selector | Bangkok district |
| **Place type** checkboxes | From OpenStreetMap/Wikipedia data: traffic light/junction, ≤ 500 m from BTS/MRT, crossing ≤ 100 m, school ≤ 500 m |
| **Condition** selector | No helmet / carrying a passenger / triple riding |
| Map colours | Cameras are split into thirds for the chosen condition: red = high, yellow = medium, green = low. **Circle size** shows riders or cases |
| Clicking a camera | Opens a popup with the counts, scrollable sample frames with boxes, per-frame agreement with team labels, and overall accuracy |

## See every CCTV frame (local only)

The online version ships about 2,000 sample frames:
- the busiest frame of every camera-hour
- every frame of each camera's peak hour
- condition examples
- team-labelled frames

Online, the Camera page shows every frame of the camera's peak hour only. To browse **every** frame (every ~10 minutes, all days, with a day and hour picker) on your own computer, put the original `cctv_images.zip` (1.6 GB) in `data/`, or set `BKK_IMAGES_ZIP=/path/to/cctv_images.zip`. The app reads frames straight from the zip; model boxes are drawn only on the sample frames.

## Data (`data/`)

| File | Content |
|---|---|
| `cameras.parquet` | 67 cameras with name, coordinates, district and landmark flags |
| `frames.parquet` | 33,192 analysed frames: riders, passengers (2+), triple riding (3+), heads by status (model), rain |
| `samples.parquet`, `samples/*.jpg` | ~1,775 sample frames: the busiest frame per camera-hour, every frame of each camera's peak hour, condition examples and team-labelled frames |
| `boxes.parquet` | Boxes on the sample frames: model (motorcycle, head + status) and team labels |
| `sample_accuracy.parquet` | Per frame: model confidence, and the share of team heads found and agreeing |
| `news.csv` | News headlines for 25–31 Aug 2026 |
| `accuracy/` | Confusion matrix, method comparison and training curves |
| `resources/` | Every result table, offered for download on the Resource hub page |
| `raw/` | Raw web-scraping output |

## Rebuild the data (optional)

```bash
pip install -r requirements_build.txt
python scripts/scrape_web.py                     # OpenStreetMap landmarks + districts, Google News
python scripts/build_data.py --results <bkk_results_round2 folder> --bundle <bkk_colab_bundle folder> \
       --images <cctv_images.zip> --tables <bkk_tables folder>
```

`scripts/add_peak_hour_frames.py` (same arguments) adds every frame of each camera's peak hour. `build_data.py` runs the two-stage model from notebook 02 on the sample frames so it can save box coordinates. This takes about 20 minutes on a CPU.
