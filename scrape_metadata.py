import csv
import os
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from bs4 import BeautifulSoup

INPUT_CSV = "performers.csv"
OUTPUT_CSV = "performer-metadata.csv"
MAX_WORKERS = 10

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    )
}

print_lock = threading.Lock()


def fetch_html(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_additional_info(html: str) -> dict[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    container = soup.find("div", class_="card-additional-info")
    if not container:
        return {}

    data: dict[str, str] = {}
    unparsed_lines: list[str] = []

    # Check common item containers (li, tr, p, div) or fall back to text lines
    items = container.find_all(["li", "tr", "p"])
    if not items:
        items = [
            child for child in container.find_all("div", recursive=False)
            if child.get_text(strip=True)
        ]

    if items:
        for item in items:
            # Handle 2+ child spans/tds (e.g. label + value)
            cells = item.find_all(["span", "td", "th", "strong", "b"], recursive=False)
            if len(cells) >= 2:
                key = cells[0].get_text(" ", strip=True).rstrip(":")
                val = " ".join(c.get_text(" ", strip=True) for c in cells[1:]).strip()
                if key:
                    data[key] = val
                    continue

            text = item.get_text(" ", strip=True)
            if ":" in text:
                key, val = text.split(":", 1)
                key = key.strip()
                val = val.strip()
                if key:
                    data[key] = val
                    continue

            if text:
                unparsed_lines.append(text)
    else:
        for line in container.get_text("\n", strip=True).splitlines():
            line = line.strip()
            if not line:
                continue
            if ":" in line:
                key, val = line.split(":", 1)
                key = key.strip()
                val = val.strip()
                if key:
                    data[key] = val
                    continue
            unparsed_lines.append(line)

    if unparsed_lines:
        data["additional_info"] = " | ".join(unparsed_lines)

    return data


def process_performer(url: str) -> tuple[str, dict[str, str], str]:
    try:
        html = fetch_html(url)
        info = parse_additional_info(html)
        return url, info, "ok" if info else "no card-additional-info found"
    except Exception as exc:
        return url, {}, f"error: {exc}"


def load_existing_records(path: str) -> dict[str, dict[str, str]]:
    existing: dict[str, dict[str, str]] = {}
    if not os.path.exists(path):
        return existing

    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            url = (row.get("url") or "").strip()
            if url:
                existing[url] = {k: v for k, v in row.items() if k != "url" and v != ""}
    return existing


def main() -> None:
    with open(INPUT_CSV, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        urls = [row["url"].strip() for row in reader if row.get("url", "").strip()]

    records = load_existing_records(OUTPUT_CSV)
    pending_urls = [u for u in urls if u not in records]

    print(f"Loaded {len(urls)} performer URLs from {INPUT_CSV}.")
    print(f"Already scraped: {len(records)} | Remaining: {len(pending_urls)}")

    if pending_urls:
        completed = 0
        total_pending = len(pending_urls)

        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = {executor.submit(process_performer, url): url for url in pending_urls}
            for future in as_completed(futures):
                url, info, status = future.result()
                records[url] = info
                completed += 1
                if completed % 100 == 0 or completed == total_pending or status.startswith("error"):
                    with print_lock:
                        print(f"[Scraped {completed}/{total_pending}] {url} -> {status}")

    # Collect all field names in order of appearance, keeping 'url' first
    fieldnames = ["url"]
    seen_fields = {"url"}
    for url in urls:
        for key in records.get(url, {}):
            if key not in seen_fields:
                seen_fields.add(key)
                fieldnames.append(key)

    print(f"\nWriting records to {OUTPUT_CSV}...")
    print(",".join(fieldnames))

    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for idx, url in enumerate(urls, start=1):
            row = {"url": url}
            row.update(records.get(url, {}))
            writer.writerow(row)
            f.flush()
            print(f"[{idx}/{len(urls)}] {row}")

    print(f"\nDone! Saved {len(urls)} records to {OUTPUT_CSV} with columns: {fieldnames}")


if __name__ == "__main__":
    main()
