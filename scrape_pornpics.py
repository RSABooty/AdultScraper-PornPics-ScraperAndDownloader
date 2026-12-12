import csv
import string
import time
from urllib.parse import urljoin, urlparse
import urllib.request
from bs4 import BeautifulSoup

BASE_URL = "https://www.pornpics.com"
LIST_URLS = [f"{BASE_URL}/pornstars/list/{letter}/" for letter in string.ascii_lowercase]
OUTPUT_CSV = "performers.csv"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    )
}


def fetch_html(url: str) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def extract_performer_links(html: str, source_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    links = []
    seen = set()

    for a in soup.find_all("a", href=True):
        full_url = urljoin(source_url, a["href"]).split("#")[0]
        parsed = urlparse(full_url)
        # Keep links directly under /pornstars/<name>/ (excluding /pornstars/list/...)
        path_parts = [p for p in parsed.path.split("/") if p]
        if (
            parsed.netloc.endswith("pornpics.com")
            and len(path_parts) == 2
            and path_parts[0] == "pornstars"
            and path_parts[1] != "list"
        ):
            if full_url not in seen:
                seen.add(full_url)
                links.append(full_url)

    return links


def main() -> None:
    all_links = []
    seen_global = set()

    for url in LIST_URLS:
        print(f"Crawling {url} ...")
        try:
            html = fetch_html(url)
            links = extract_performer_links(html, url)
            added = 0
            for link in links:
                if link not in seen_global:
                    seen_global.add(link)
                    all_links.append(link)
                    added += 1
            print(f"  Found {len(links)} links ({added} new)")
        except Exception as exc:
            print(f"  Error crawling {url}: {exc}")
        time.sleep(0.5)

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["url"])
        for link in all_links:
            writer.writerow([link])

    print(f"\nDone! Saved {len(all_links)} unique performer links to {OUTPUT_CSV}.")


if __name__ == "__main__":
    main()
