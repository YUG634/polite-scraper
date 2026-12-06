import hashlib
import os
import time
import requests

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


if __name__ == "__main__":
    start_url = "https://books.toscrape.com/catalogue/page-1.html"
    fetch_page(start_url, cache_name="catalogue-page-1.html")