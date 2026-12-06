import hashlib
import json
import os
import re
import time
from datetime import datetime, timezone
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from pydantic import BaseModel, HttpUrl, ValidationError, field_validator

CACHE_DIR = "cache"
OUTPUT_DIR = "output"
HEADERS = {
    "User-Agent": "FlyRankInternship-A9/1.0 (+https://github.com/YUG634/polite-scraper)"
}
TIMEOUT = 10  # seconds


class BookRecord(BaseModel):
    title: str
    product_url: HttpUrl
    price_text: str
    price_gbp: float
    availability_text: str
    rating_text: str
    description: str | None = None
    source_page: HttpUrl
    fetched_at: str

    @field_validator("title", "price_text", "availability_text", "rating_text")
    @classmethod
    def must_not_be_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Field cannot be empty")
        return v


def get_cache_path(url: str, custom_name: str | None = None) -> str:
    os.makedirs(CACHE_DIR, exist_ok=True)
    if custom_name:
        return os.path.join(CACHE_DIR, custom_name)
    url_hash = hashlib.md5(url.encode("utf-8")).hexdigest()[:12]
    return os.path.join(CACHE_DIR, f"{url_hash}.html")


def fetch_page(url: str, stats: dict, cache_name: str | None = None, delay: float = 0.6) -> str | None:
    cache_path = get_cache_path(url, cache_name)

    if os.path.exists(cache_path):
        with open(cache_path, "r", encoding="utf-8") as f:
            html = f.read()
        stats["cache_hits"] += 1
        print(f"CACHE HIT | {len(html)} bytes | {url}")
        return html

    for attempt in range(2):  # Initial try + max 1 retry on timeout / 5xx
        time.sleep(delay)
        try:
            resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
            if resp.status_code == 200:
                resp.encoding = "utf-8"
                html = resp.text
                with open(cache_path, "w", encoding="utf-8") as f:
                    f.write(html)
                stats["pages_fetched"] += 1
                print(f"FETCH     | {len(html)} bytes | {url}")
                return html

            # Never retry 403 or 404
            if resp.status_code in (403, 404):
                print(f"SKIP ({resp.status_code}) | {url}")
                stats["failed_pages"] += 1
                return None

            # Retry once on 5xx server error
            if 500 <= resp.status_code < 600 and attempt == 0:
                print(f"RETRY ({resp.status_code}) | {url}")
                continue

            print(f"FAILED ({resp.status_code}) | {url}")
            stats["failed_pages"] += 1
            return None

        except requests.Timeout:
            if attempt == 0:
                print(f"RETRY (Timeout) | {url}")
                continue
            print(f"FAILED (Timeout) | {url}")
            stats["failed_pages"] += 1
            return None
        except requests.RequestException as exc:
            print(f"ERROR ({exc}) | {url}")
            stats["failed_pages"] += 1
            return None

    return None


def discover_books(stats: dict, max_pages: int = 3) -> list[tuple[str, str]]:
    current_url: str | None = "https://books.toscrape.com/catalogue/page-1.html"
    discovered: list[tuple[str, str]] = []
    seen_urls: set[str] = set()
    pages_visited = 0

    while current_url and pages_visited < max_pages:
        pages_visited += 1
        html = fetch_page(current_url, stats, cache_name=f"catalogue-page-{pages_visited}.html")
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

    stats["catalogue_pages"] = pages_visited
    return discovered


def extract_book_detail(book_url: str, source_page: str, stats: dict) -> dict | None:
    html = fetch_page(book_url, stats)
    if not html:
        return None

    soup = BeautifulSoup(html, "html.parser")
    product = soup.select_one("article.product_page")
    if not product:
        stats["failed_pages"] += 1
        return None

    title_el = product.select_one("div.product_main h1")
    price_el = product.select_one("div.product_main p.price_color")
    avail_el = product.select_one("div.product_main p.instock.availability")
    rating_el = product.select_one("div.product_main p.star-rating")
    desc_el = product.select_one("#product_description ~ p")

    rating_classes = (
        [c for c in (rating_el.get("class") or []) if c != "star-rating"]
        if rating_el
        else []
    )

    return {
        "title": title_el.get_text(strip=True) if title_el else "",
        "product_url": book_url,
        "price_text": price_el.get_text(strip=True) if price_el else "",
        "availability_text": " ".join(avail_el.get_text().split()) if avail_el else "",
        "rating_text": rating_classes[0] if rating_classes else "",
        "description": desc_el.get_text(strip=True) if desc_el else None,
        "source_page": source_page,
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def parse_price_gbp(price_text: str) -> float | None:
    match = re.search(r"(\d+\.\d+)", price_text)
    return float(match.group(1)) if match else None


def run_pipeline(include_fake_test_url: bool = False) -> None:
    start_dt = datetime.now(timezone.utc)
    start_perf = time.perf_counter()

    stats = {
        "start_time": start_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "duration_seconds": 0.0,
        "pages_fetched": 0,
        "cache_hits": 0,
        "catalogue_pages": 0,
        "discovered": 0,
        "unique_urls": 0,
        "detail_pages": 0,
        "valid_records": 0,
        "invalid_records": 0,
        "failed_pages": 0,
    }

    books = discover_books(stats, max_pages=3)
    stats["discovered"] = len(books)
    stats["unique_urls"] = len({book_url for book_url, _ in books})
    print(
        f"catalogue_pages={stats['catalogue_pages']} "
        f"discovered={stats['discovered']} unique_urls={stats['unique_urls']}"
    )

    if include_fake_test_url:
        books.append((
            "localtest://this-book-does-not-exist_99999/index.html",
            "https://books.toscrape.com/catalogue/page-1.html",
        ))

    valid_by_url: dict[str, dict] = {}
    errors: list[dict] = []

    for book_url, source_page in books:
        raw = extract_book_detail(book_url, source_page, stats)
        if not raw:
            continue

        if stats["detail_pages"] == 0:
            print(f"sample_raw_record={json.dumps(raw, ensure_ascii=False)}")
        stats["detail_pages"] += 1
        raw["price_gbp"] = parse_price_gbp(raw.get("price_text", ""))
        try:
            validated = BookRecord(**raw)
            rec = validated.model_dump(mode="json")
            valid_by_url[rec["product_url"]] = rec
        except ValidationError as exc:
            errors.append({"raw": raw, "error": exc.errors()})

    valid_records = list(valid_by_url.values())
    stats["valid_records"] = len(valid_records)
    stats["invalid_records"] = len(errors)
    stats["duration_seconds"] = round(time.perf_counter() - start_perf, 2)

    print(f"detail_pages={stats['detail_pages']}")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(os.path.join(OUTPUT_DIR, "books.json"), "w", encoding="utf-8") as f:
        json.dump(valid_records, f, indent=2, ensure_ascii=False)
    with open(os.path.join(OUTPUT_DIR, "errors.json"), "w", encoding="utf-8") as f:
        json.dump(errors, f, indent=2, ensure_ascii=False)
    with open(os.path.join(OUTPUT_DIR, "run-report.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)

    print(f"valid_records={stats['valid_records']}, errors={stats['invalid_records']}")


if __name__ == "__main__":
    run_pipeline()
