import hashlib
import os
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

CACHE_DIR = "cache"
HEADERS = {
    "User-Agent": "FlyRankInternship-A9/1.0 (+https://github.com/yourusername/your-repo)"
}
TIMEOUT = 10  # seconds


def get_cache_path(url: str, custom_name: str | None = None) -> str:
    os.makedirs(CACHE_DIR, exist_ok=True)
    if custom_name:
        return os.path.join(CACHE_DIR, custom_name)
    url_hash = hashlib.md5(url.encode("utf-8")).hexdigest()[:12]
    return os.path.join(CACHE_DIR, f"{url_hash}.html")


def fetch_page(url: str, cache_name: str | None = None, delay: float = 0.6) -> tuple[str | None, bool]:
    cache_path = get_cache_path(url, cache_name)

    if os.path.exists(cache_path):
        with open(cache_path, "r", encoding="utf-8") as f:
            html = f.read()
        print(f"CACHE HIT | {len(html)} bytes | {url}")
        return html, True

    time.sleep(delay)
    try:
        resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        if resp.status_code != 200:
            print(f"FAILED ({resp.status_code}) | {url}")
            return None, False

        resp.encoding = "utf-8"
        html = resp.text
        with open(cache_path, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"FETCH     | {len(html)} bytes | {url}")
        return html, False
    except requests.RequestException as exc:
        print(f"ERROR ({exc}) | {url}")
        return None, False


def discover_books(max_pages: int = 3) -> list[tuple[str, str]]:
    """Follows pagination up to max_pages and returns unique (book_url, source_page) pairs."""
    current_url: str | None = "https://books.toscrape.com/catalogue/page-1.html"
    discovered: list[tuple[str, str]] = []
    seen_urls: set[str] = set()
    pages_visited = 0

    while current_url and pages_visited < max_pages:
        pages_visited += 1
        html, _ = fetch_page(current_url, cache_name=f"catalogue-page-{pages_visited}.html")
        if not html:
            break

        soup = BeautifulSoup(html, "html.parser")

        for article in soup.select("article.product_pod h3 a"):
            href = article.get("href")
            if isinstance(href, str):
                abs_url = urljoin(current_url, href)
                if abs_url not in seen_urls:
                    seen_urls.add(abs_url)
                    discovered.append((abs_url, current_url))

        next_link = soup.select_one("li.next a")
        next_href = next_link.get("href") if next_link else None
        current_url = urljoin(current_url, next_href) if isinstance(next_href, str) else None

    print(f"catalogue_pages={pages_visited}, discovered={len(discovered)}, unique_urls={len(seen_urls)}")
    return discovered


if __name__ == "__main__":
    discover_books(max_pages=3)