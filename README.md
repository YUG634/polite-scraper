# Polite Book Scraper

## Target classification (Stage 0)

The target is [Books to Scrape](https://books.toscrape.com/). Its home page identifies it as a sandbox and says, “We love being scraped!” This scraper visits only the first three catalogue pages (60 books) and collects each book's title, URL, price, availability, rating, description, source page, and fetch time. These public demonstration listings contain no account data or personal information, so this limited collection is appropriate for the site's stated practice purpose.

The one-time `https://books.toscrape.com/robots.txt` check on 2026-12-06 returned HTTP 404 (“Not Found”): no robots file found. A missing robots file is not permission by itself; this project is limited to the site's explicitly labeled practice sandbox.

> I will not reuse this code on another site without checking its rules and terms first.

## Quickstart

```powershell
python -m pip install -r requirements.txt
python src\main.py
```

This is the Python 3.10+ lane, using Requests, Beautiful Soup, and Pydantic. Run the command from the repository root. The scraper caches fetched HTML under `cache\` and writes its results under `output\`.

## Politeness and failure handling

- Identifies itself with `FlyRankInternship-A9/1.0` and the public repository URL in its User-Agent.
- Waits 0.6 seconds before each uncached request.
- Uses a 10-second timeout and retries once after a timeout or server-side 5xx response.
- Does not retry 403 or 404 responses.
- Reuses cached pages on subsequent runs.
- Limits discovery to the first three catalogue pages.
- Prints the catalogue/discovery counts, one raw record, and the detail-page count as run evidence.

To exercise failure handling without contacting the website for the fake page, run:

```powershell
python -c "import sys; sys.path.insert(0, 'src'); import main; main.run_pipeline(include_fake_test_url=True)"
```

The test URL uses an unsupported local-only scheme; Requests rejects it before opening a network connection. The report should show one failed page and retain all 60 valid records.

## Output schema

`output/books.json` is a JSON array of validated records. Each record contains:

| Field | Type |
| --- | --- |
| `title` | string |
| `product_url` | URL |
| `price_text` | string |
| `price_gbp` | number |
| `availability_text` | string |
| `rating_text` | string |
| `description` | string or null |
| `source_page` | URL |
| `fetched_at` | UTC timestamp string |

`output/errors.json` contains validation errors for records that could not be validated. `output/run-report.json` records the UTC start time, duration, pages fetched, cache hits, catalogue pages, discovered and unique URLs, detail pages, valid and invalid record counts, and failed page count.

## Latest run report

The clean run recorded in `output/run-report.json`:

```json
{
  "start_time": "2026-12-06T07:47:18Z",
  "duration_seconds": 0.52,
  "pages_fetched": 0,
  "cache_hits": 63,
  "catalogue_pages": 3,
  "discovered": 60,
  "unique_urls": 60,
  "detail_pages": 60,
  "valid_records": 60,
  "invalid_records": 0,
  "failed_pages": 0
}
```

## Implementation notes

A browser was unnecessary because the server sends the listing and book details in its HTML; using a browser would only add cost.

One limitation is that this run covers only three catalogue pages (60 books), not the full catalogue.

## Ethics

Use an official API when one is available. Never bypass logins, paywalls, access blocks, or other controls; collect only the fields needed for this exercise. This scraper is intended only for the public demonstration sandbox, avoids personal information, uses a modest request rate, and honors access-denied and missing-page responses.
