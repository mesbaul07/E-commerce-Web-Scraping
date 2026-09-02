from __future__ import annotations

import argparse
import csv
import time
from pathlib import Path
from urllib.parse import urljoin

import requests

# PART 1: SETTINGS

BASE_DOMAIN = "https://www.daraz.com.bd"

# Categories to go through, one by one, top to bottom.
CATEGORY_SLUGS = [
    "smartphones",
    "laptops",
    "mens-fashion",
    "womens-clothes",
    "womens-shoes",
    "mens-shoes",
    "home-decor",
    "kitchen-appliances",
    "watches-for-men",
    "beauty-personal-care",
    "toys-for-kids",
    "sports-outdoor",
    "furniture",
    "mobile-accessories",
    "televisions",
]

# These headers make our request look like it's coming from a real
# browser tab. Removing any of these can make Daraz return an error
# page or block the request instead of giving us JSON data.
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9,bn;q=0.8",
    "Referer": BASE_DOMAIN + "/",
}

# Column names for the CSV file, in order.
CSV_COLUMNS = ["name", "price", "rating", "category", "seller", "product_url"]

# PART 2: HELPER FUNCTIONS (each one does ONE small job)

def download_one_page(session, category, page_number):
    """
    Download ONE page of ONE category, as JSON data.
    Uses the shared `session` so cookies carry over between requests
    — this is the part that keeps Daraz treating us as a normal visitor.
    """
    url = f"{BASE_DOMAIN}/{category}/"
    params = {"ajax": "true", "page": page_number}

    response = session.get(url, params=params, headers=HEADERS, timeout=30)
    response.raise_for_status()  # stop loudly if the request itself failed

    return response.json()


def clean_up_link(link):
    """Make sure a product link always starts with https://"""
    if link.startswith("//"):
        return "https:" + link
    if link and not link.startswith("http"):
        return urljoin(BASE_DOMAIN, link)
    return link


def turn_item_into_row(one_item, category_name):
    """Turn ONE raw product (messy JSON) into ONE clean CSV row."""
    link = one_item.get("productUrl") or one_item.get("itemUrl") or ""
    link = clean_up_link(link)

    return {
        "name": (one_item.get("name") or "").strip(),
        "price": (one_item.get("price") or one_item.get("priceShow") or "").strip(),
        "rating": (one_item.get("ratingScore") or "").strip(),
        "category": category_name,
        "seller": (one_item.get("sellerName") or "").strip(),
        "product_url": link,
    }


def pull_out_product_list(json_data):
    """Dig into the JSON and pull out just the list of products."""
    mods_part = json_data.get("mods") or {}
    product_list = mods_part.get("listItems") or []
    return product_list


# PART 3: THE MAIN SCRAPING LOOP

def run_scraper(how_many_rows_wanted, seconds_to_wait, max_pages, output_file_path):
    output_file_path.parent.mkdir(parents=True, exist_ok=True)

    # One shared session for every request = cookies are kept.
    session = requests.Session()

    # Remembers which product links we've already saved, so we
    # never write the same product twice.
    already_saved_links = set()

    csv_file = output_file_path.open("w", encoding="utf-8-sig", newline="")
    writer = csv.DictWriter(csv_file, fieldnames=CSV_COLUMNS)
    writer.writeheader()

    for category_name in CATEGORY_SLUGS:
        if len(already_saved_links) >= how_many_rows_wanted:
            break

        print("\nNow scraping category:", category_name)

        page_number = 1
        # How many pages IN A ROW came back empty. Daraz sometimes
        # returns an empty page by mistake, so we wait for 2 empty
        # pages in a row before deciding the category is really done.
        empty_pages_in_a_row = 0

        while len(already_saved_links) < how_many_rows_wanted and page_number <= max_pages:

            # Step A: download the page
            try:
                json_data = download_one_page(session, category_name, page_number)
            except requests.RequestException as error:
                print("  page", page_number, "request failed:", error)
                break  # give up on this category, move to the next one

            # Step B: get the list of products from that page
            product_list = pull_out_product_list(json_data)

            if len(product_list) == 0:
                empty_pages_in_a_row += 1
                print("  page", page_number, ": no items found")
                if empty_pages_in_a_row >= 2:
                    break  # category is really finished, move on
                page_number += 1
                time.sleep(seconds_to_wait)
                continue

            empty_pages_in_a_row = 0  # reset, since this page had items

            # Step C: turn each product into a clean row and save it
            new_rows_this_page = 0
            for one_item in product_list:
                row = turn_item_into_row(one_item, category_name)
                link = row["product_url"]

                if link == "" or link in already_saved_links:
                    continue  # skip duplicates / broken rows

                writer.writerow(row)
                already_saved_links.add(link)
                new_rows_this_page += 1

                if len(already_saved_links) >= how_many_rows_wanted:
                    break

            csv_file.flush()
            print(
                "  page", page_number, "-> +", new_rows_this_page, "new rows",
                "| total so far:", len(already_saved_links), "/", how_many_rows_wanted,
            )

            page_number += 1
            time.sleep(seconds_to_wait)

    csv_file.close()
    print("\nDone! Saved", len(already_saved_links), "rows to", output_file_path)


# PART 4: START HERE — read command-line options and run

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape product listings from Daraz.com.bd")
    parser.add_argument("--target", type=int, default=2000, help="how many rows to collect")
    parser.add_argument("--delay", type=float, default=1.0, help="seconds to wait between requests")
    parser.add_argument("--max-pages", type=int, default=50, help="max pages to try per category")
    parser.add_argument("--output", type=Path, default=Path("data/daraz_products.csv"))
    args = parser.parse_args()

    if args.target < 1:
        parser.error("--target must be at least 1")
    if args.delay < 0:
        parser.error("--delay cannot be negative")

    run_scraper(
        how_many_rows_wanted=args.target,
        seconds_to_wait=args.delay,
        max_pages=args.max_pages,
        output_file_path=args.output,
    )