<div align="center">

# PornPics Performer Scraper

**A lightweight, resumable Python scraping pipeline for collecting performer directory links, profile metadata, and gallery thumbnails.**

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![BeautifulSoup4](https://img.shields.io/badge/parser-BeautifulSoup4-4B8BBE)](https://www.crummy.com/software/BeautifulSoup/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](./LICENSE)

[Overview](#overview) • [Pipeline](#pipeline) • [Installation](#installation) • [Usage](#usage) • [Portable Executable](#portable-executable-windows) • [Configuration](#configuration) • [License](#license)

</div>

---

## Overview

This repository contains three standalone Python scripts that work together as a sequential data-collection pipeline:

1. **Directory Crawler** (`scrape_pornpics.py`) — Crawls the A–Z performer index and exports unique profile URLs to `performers.csv`.
2. **Metadata Scraper** (`scrape_metadata.py`) — Concurrently fetches each performer's profile page, extracts structured attributes from `.card-additional-info`, and writes `performer-metadata.csv`.
3. **Thumbnail Downloader** (`scrape_images.py`) — Concurrently downloads the first two distinct gallery thumbnail images per performer into `images/`.

### Key Features

- **Minimal dependencies** — Uses Python's standard library (`urllib.request`, `csv`, `concurrent.futures`) plus `beautifulsoup4`.
- **Concurrent execution** — Metadata and image scrapers run with a 10-worker `ThreadPoolExecutor` by default.
- **Safely resumable** — Both `scrape_metadata.py` and `scrape_images.py` detect existing outputs and skip already-processed performers on re-runs.
- **Dynamic schema** — `scrape_metadata.py` automatically discovers all profile attribute columns across performers and aligns them into a unified CSV.

---

## Pipeline

```mermaid
flowchart LR
    A["scrape_pornpics.py<br/>(A–Z Index)"] --> B[("performers.csv")]
    B --> C["scrape_metadata.py<br/>(10 workers)"]
    B --> D["scrape_images.py<br/>(10 workers)"]
    C --> E[("performer-metadata.csv")]
    D --> F[("images/<slug> - 1..2.<ext>")]
```

---

## Project Structure

```text
.
├── scrape_pornpics.py       # Step 1: Crawl A–Z performer directory -> performers.csv
├── scrape_metadata.py       # Step 2: Scrape profile metadata -> performer-metadata.csv
├── scrape_images.py         # Step 3: Download first 2 gallery thumbnails -> images/
├── requirements.txt         # Python dependencies
├── .gitignore               # Ignores venvs, caches, CSV outputs, and images/
├── .gitattributes           # Cross-platform line-ending normalization
├── LICENSE                  # MIT License
└── README.md
```

---

## Installation

> [!NOTE]
> Python **3.10+** is recommended (the scripts use built-in generic type hints such as `list[str]` and `dict[str, str]`).

1. **Clone the repository**

   ```bash
   git clone https://github.com/<your-username>/<your-repo>.git
   cd <your-repo>
   ```

2. **Create and activate a virtual environment**

   <details>
   <summary>Windows (PowerShell)</summary>

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   </details>

   <details>
   <summary>macOS / Linux</summary>

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   </details>

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

---

## Usage

Run the scripts in order from the repository root.

### Step 1: Crawl Performer Links

```bash
python scrape_pornpics.py
```

- Iterates through `/pornstars/list/a/` to `/pornstars/list/z/` with a `0.5s` delay between requests.
- Extracts unique `/pornstars/<slug>/` profile URLs.
- Writes `performers.csv` with a single `url` column.

### Step 2: Scrape Performer Metadata

```bash
python scrape_metadata.py
```

- Reads `performers.csv` and fetches each profile using `10` concurrent worker threads.
- Parses key-value fields inside `<div class="card-additional-info">` (supporting `li`, `tr`, `p`, child `div` elements, or colon-separated text lines).
- Writes `performer-metadata.csv` with `url` as the first column followed by all discovered fields.
- **Resume behavior:** Existing entries in `performer-metadata.csv` are loaded at startup and skipped.

### Step 3: Download Gallery Thumbnails

```bash
python scrape_images.py
```

- Reads `performers.csv` and fetches each profile using `10` concurrent worker threads.
- Finds the first `2` distinct `/galleries/` links containing an `<img>` (`data-src`, `data-original`, or `src`).
- Saves images to `images/<slug> - 1.<ext>` and `images/<slug> - 2.<ext>` (normalizing `.jpeg` to `.jpg`).
- **Resume behavior:** Performers whose `1.jpg` and `2.jpg` files already exist are skipped.

---

## Portable Executable (Windows)

If you have the standalone `pornpics-scraper.exe` binary (for example, in `dist/pornpics-scraper.exe` or downloaded from a GitHub Release), you can run the entire pipeline without installing Python or `beautifulsoup4`.

> [!NOTE]
> `dist/` is excluded by `.gitignore` so compiled binaries are not committed to the repository. Upload `pornpics-scraper.exe` to **GitHub Releases** if you want to distribute it alongside the source code.

### Interactive Mode

Double-click `pornpics-scraper.exe` or run it with no arguments to open an interactive menu:

```powershell
.\dist\pornpics-scraper.exe
```

```text
PornPics Performer Scraper
--------------------------
1) Crawl performer links (performers.csv)
2) Scrape performer metadata (performer-metadata.csv)
3) Download gallery thumbnails (images/)
4) Run full pipeline (1 -> 2 -> 3)
q) Quit
```

### CLI Mode

Run from the directory where you want `performers.csv`, `performer-metadata.csv`, and `images/` created:

```powershell
# Step 1: Crawl A–Z performer links -> performers.csv
.\dist\pornpics-scraper.exe links

# Step 2: Scrape profile metadata -> performer-metadata.csv
.\dist\pornpics-scraper.exe metadata --workers 10

# Step 3: Download first 2 gallery thumbnails per performer -> images/
.\dist\pornpics-scraper.exe images --workers 10

# Run all 3 steps sequentially
.\dist\pornpics-scraper.exe all --workers 10
```

| Command | Description | Options |
| :--- | :--- | :--- |
| `links` | Crawl A–Z performer directory into `performers.csv` | — |
| `metadata` | Scrape performer profile metadata into `performer-metadata.csv` | `--workers N` (default: `10`) |
| `images` | Download first 2 gallery thumbnails per performer into `images/` | `--workers N` (default: `10`) |
| `all` | Run `links` → `metadata` → `images` sequentially | `--workers N` (default: `10`) |

---

## Configuration

Each script exposes its settings as top-level constants so you can tune paths and concurrency without modifying logic:

| Script | Constant | Default | Description |
| :--- | :--- | :--- | :--- |
| `scrape_pornpics.py` | `OUTPUT_CSV` | `"performers.csv"` | Output file for crawled performer URLs |
| `scrape_metadata.py` | `INPUT_CSV` | `"performers.csv"` | Input CSV containing `url` column |
| `scrape_metadata.py` | `OUTPUT_CSV` | `"performer-metadata.csv"` | Output CSV for scraped profile attributes |
| `scrape_metadata.py` | `MAX_WORKERS` | `10` | Thread pool size for profile requests |
| `scrape_images.py` | `INPUT_CSV` | `"performers.csv"` | Input CSV containing `url` column |
| `scrape_images.py` | `OUTPUT_DIR` | `"images"` | Directory where thumbnails are saved |
| `scrape_images.py` | `MAX_WORKERS` | `10` | Thread pool size for page & image downloads |

---

## Responsible Use

This project is provided for educational and personal archival purposes. Please respect the target site's terms of service, robots policy, and rate limits when running concurrent requests.

---

## License

Distributed under the MIT License. See [LICENSE](./LICENSE) for more information.
