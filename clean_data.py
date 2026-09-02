"""
  1. Read the raw CSV (the one scraper.py made)
  2. Remove duplicate rows
  3. Remove rows with no name or no price (broken rows)
  4. Clean the "price" column -> turn "TK. 1,250" into just 1250 (a number)
  5. Clean the "rating" column -> turn it into a number, or blank if missing
  6. Remove extra spaces from text columns
  7. Save the cleaned data to a new CSV file
"""

import argparse
import re
from pathlib import Path

import pandas as pd


def clean_price(value):
    if pd.isna(value):
        return None

    text = str(value)
    # Keep only digits and dots, throw away "TK.", "৳", commas, spaces, etc.
    digits_only = re.sub(r"[^\d.]", "", text)

    if digits_only == "":
        return None

    try:
        return float(digits_only)
    except ValueError:
        return None


def clean_rating(value):
    """Turn a rating like "4.5" or "4.5 out of 5" into just the number 4.5."""
    if pd.isna(value):
        return None

    text = str(value)
    match = re.search(r"\d+(\.\d+)?", text)
    if match:
        return float(match.group())
    return None


def clean_text(value):
    """Trim extra spaces and blank-ify missing text."""
    if pd.isna(value):
        return ""
    return str(value).strip()


def main():
    parser = argparse.ArgumentParser(description="Clean the scraped Daraz CSV data.")
    parser.add_argument("--input", type=Path, default=Path("data/daraz_products.csv"), help="raw CSV from scraper.py")
    parser.add_argument("--output", type=Path, default=Path("data/daraz_clean.csv"), help="where to save cleaned CSV")
    args = parser.parse_args()

    print("Reading:", args.input)
    df = pd.read_csv(args.input)
    print("Rows before cleaning:", len(df))

    # --- Step 1: remove exact duplicate rows ---
    df = df.drop_duplicates()

    # --- Step 2: remove duplicate products (same product_url appearing twice) ---
    df = df.drop_duplicates(subset=["product_url"])

    # --- Step 3: clean up text columns (name, category, seller) ---
    for column in ["name", "category", "seller"]:
        if column in df.columns:
            df[column] = df[column].apply(clean_text)

    # --- Step 4: clean the price column into a proper number ---
    df["price"] = df["price"].apply(clean_price)

    # --- Step 5: clean the rating column into a proper number ---
    df["rating"] = df["rating"].apply(clean_rating)

    # --- Step 6: drop rows that have no name or no price (they're useless) ---
    df = df[df["name"] != ""]
    df = df[df["price"].notna()]

    # --- Step 7: reset the row numbers so they go 0, 1, 2, 3... neatly ---
    df = df.reset_index(drop=True)

    print("Rows after cleaning:", len(df))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.output, index=False, encoding="utf-8-sig")
    print("Saved cleaned data to:", args.output)


if __name__ == "__main__":
    main()