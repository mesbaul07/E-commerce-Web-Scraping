# Daraz.com.bd Product Listing Scraper

A Python scraper that collects paper^H^H^H product listing data from
[Daraz.com.bd](https://www.daraz.com.bd/) (Bangladesh's largest e-commerce
marketplace) across multiple categories, producing a CSV dataset of 2,000+
rows for academic use.

## How it works

Daraz's category pages (e.g. `/smartphones/`) are rendered with JavaScript,
so plain HTML does not contain product data. This scraper instead requests
each category page with the `ajax=true` query parameter, which returns the
same product data as JSON — the same request the Daraz front-end itself
makes. It then walks through several categories and result pages, dedupes by
product URL, and writes rows to CSV incrementally.

**robots.txt compliance:** `daraz.com.bd/robots.txt` disallows `/catalog/`
(the internal search endpoint) and `/shop/*.htm`. This scraper only touches
plain category URLs, which are not disallowed, and adds a 1-second delay
between requests to avoid overloading the server.

## Dataset columns

| Column | Description |
|---|---|
| name | Product title |
| price | Current price (BDT) |
| rating | Average rating score |
| category | Category slug scraped from |
| seller | Seller/shop name |
| product_url | Link to the product page |

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
python scraper.py --target 2000 --delay 1.0 --output data/daraz_products.csv
python clean_data.py --input data/daraz_products.csv --output data/clean.csv
```

Options:
- `--target` — number of rows to collect (default 2000)
- `--delay` — seconds to wait between requests (default 1.0, please don't lower this)
- `--max-pages` — max pages to try per category before moving on (default 50)
- `--output` — output CSV path

## Before you run a long scrape

Daraz's JSON field names can change over time. Test with a small target
first:

```bash
python scraper.py --target 50 --output data/test.csv
```

Then open `data/test.csv` and confirm the columns look correct. If a field
comes back empty, open a category URL with `?ajax=true` appended
(e.g. `https://www.daraz.com.bd/smartphones/?ajax=true&page=1`) in your
browser and check the actual JSON key names under `mods.listItems`, then
update the field lookups in `parse_listing_items()` in `scraper.py`
accordingly.

## Notes on scope and ethics

- Only publicly visible product listing data is collected — no login,
  no personal/customer data, no checkout/cart pages.
- Data source is primary (scraped directly from Daraz), not a secondary
  dataset or third-party pre-built scraper.
- Please don't reduce the delay or run multiple instances in parallel —
  this project is for coursework, not load-testing Daraz's servers.
# E-commerce-Web-Scraping
# E-commerce-Web-Scraping
