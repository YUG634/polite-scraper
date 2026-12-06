# Polite Book Scraper

## Target classification

This project collects public product information from Books to Scrape, a static demonstration bookstore. The target is low risk: the pages are public, no account or access control is involved, and the fields collected are book listings rather than personal data.

> **Stage 0 pledge (verbatim):** The original Stage 0 pledge sentence was not included in the supplied workspace or conversation context. Replace this notice with the exact sentence before submission.

## Quickstart

```powershell
python -m pip install -r requirements.txt
python src/main.py
```

The scraper caches fetched HTML under `cache/` and writes its results under `output/`.

## Politeness and failure handling

- Waits 0.6 seconds before each uncached request.
- Uses a 10-second timeout and retries once after a timeout or server-side 5xx response.
- Does not retry 403 or 404 responses.
- Reuses cached pages on subsequent runs.
- Limits discovery to the first three catalogue pages.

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

`output/errors.json` contains validation errors for records that could not be validated. `output/run-report.json` records the UTC start time, duration, pages fetched, cache hits, valid and invalid record counts, and failed page count.

## Latest run report

The clean run recorded in `output/run-report.json`:

```json
{
  "start_time": "2026-12-06T07:34:49Z",
  "duration_seconds": 0.57,
  "pages_fetched": 0,
  "cache_hits": 63,
  "valid_records": 60,
  "invalid_records": 0,
  "failed_pages": 0
}
```

## Implementation notes

A browser was unnecessary because the listing and book details are present in the server-rendered HTML, which can be parsed directly with Beautiful Soup.

One limitation is that this run covers only three catalogue pages (60 books), not the full catalogue.

## Ethics

This scraper is intended for the public demonstration site only. It avoids collecting personal information, uses a modest request rate, honors access-denied and missing-page responses, and should be stopped if the site owner indicates that access is unwanted.
