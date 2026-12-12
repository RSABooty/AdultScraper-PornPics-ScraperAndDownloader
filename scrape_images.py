import csv
import os
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup

INPUT_CSV = "performers.csv"
OUTPUT_DIR = "images"
GALLERY_PREFIX = "https://www.pornpics.com/galleries/"
MAX_WORKERS = 10

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    )
}

print_lock = threading.Lock()


def fetch_bytes(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def get_performer_slug(url: str) -> str:
    parts = [p for p in urlparse(url).path.split("/") if p]
    return parts[-1] if parts else "unknown"


def get_image_extension(img_url: str) -> str:
    path = urlparse(img_url).path.lower()
    for ext in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
        if path.endswith(ext):
            return ".jpg" if ext == ".jpeg" else ext
    return ".jpg"


def extract_first_two_gallery_images(html: str, page_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    images = []
    seen_galleries = set()

    for a in soup.find_all("a", href=True):
        gallery_url = urljoin(page_url, a["href"]).split("#")[0]
        if not gallery_url.startswith(GALLERY_PREFIX):
            continue
        if gallery_url in seen_galleries:
            continue

        img = a.find("img")
        if not img:
            continue

        img_src = img.get("data-src") or img.get("data-original") or img.get("src")
        if not img_src or img_src.startswith("data:"):
            continue

        seen_galleries.add(gallery_url)
        images.append(urljoin(page_url, img_src))

        if len(images) == 2:
            break

    return images


def process_performer(url: str) -> tuple[str, int, str]:
    slug = get_performer_slug(url)
    expected_1 = os.path.join(OUTPUT_DIR, f"{slug} - 1.jpg")
    expected_2 = os.path.join(OUTPUT_DIR, f"{slug} - 2.jpg")

    # Skip if both already exist (resumable)
    if os.path.exists(expected_1) and os.path.exists(expected_2):
        return slug, 2, "skipped (already exists)"

    try:
        html = fetch_bytes(url).decode("utf-8", errors="replace")
        img_urls = extract_first_two_gallery_images(html, url)

        saved = 0
        for idx, img_url in enumerate(img_urls, start=1):
            ext = get_image_extension(img_url)
            out_path = os.path.join(OUTPUT_DIR, f"{slug} - {idx}{ext}")
            if os.path.exists(out_path):
                saved += 1
                continue
            img_data = fetch_bytes(img_url)
            with open(out_path, "wb") as f:
                f.write(img_data)
            saved += 1

        return slug, saved, "ok"
    except Exception as exc:
        return slug, 0, f"error: {exc}"


def main() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    with open(INPUT_CSV, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        urls = [row["url"].strip() for row in reader if row.get("url", "").strip()]

    total = len(urls)
    print(f"Loaded {total} performer URLs from {INPUT_CSV}.")
    print(f"Saving images to '{OUTPUT_DIR}/' using {MAX_WORKERS} workers...\n")

    completed = 0
    total_saved = 0

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(process_performer, url): url for url in urls}
        for future in as_completed(futures):
            slug, saved, status = future.result()
            completed += 1
            total_saved += saved
            if status != "skipped (already exists)":
                with print_lock:
                    print(f"[{completed}/{total}] {slug}: {saved} image(s) ({status})")


    print(f"\nDone! Processed {total} performers, {total_saved} images saved/verified in '{OUTPUT_DIR}/'.")


if __name__ == "__main__":
    main()
