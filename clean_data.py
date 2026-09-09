import argparse
import re
from pathlib import Path
import pandas as pd

BANGLA_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def normalize_text(value):
    if pd.isna(value):
        return ""
    return str(value).translate(BANGLA_DIGITS).strip()


def clean_price(value):
    text = normalize_text(value)
    if not text:
        return None

    match = re.search(r"\d+(?:,\d+)*(?:\.\d+)?", text)
    if match:
        try:
            return float(match.group().replace(",", ""))
        except ValueError:
            return None
    return None


def clean_rating(value):
    text = normalize_text(value)
    if not text:
        return None

    match = re.search(r"\b\d+(?:\.\d+)?\b", text)
    if match:
        try:
            val = float(match.group())
            return val if 0 <= val <= 5 else None
        except ValueError:
            return None
    return None


def clean_int_count(value):
    text = normalize_text(value).lower()
    if not text:
        return None

    k_match = re.search(r"(\d+(?:\.\d+)?)\s*k\b", text)
    if k_match:
        try:
            return int(float(k_match.group(1)) * 1000)
        except ValueError:
            return None

    match = re.search(r"\d+(?:,\d+)*", text)
    if match:
        try:
            return int(match.group().replace(",", ""))
        except ValueError:
            return None
    return None


def clean_discount_percent(value):
    text = normalize_text(value)
    if not text:
        return None

    match = re.search(r"(\d+(?:\.\d+)?)\s*%", text)
    if match:
        return float(match.group(1))

    match = re.search(r"\d+(?:\.\d+)?", text)
    return float(match.group()) if match else None


def clean_text(value):
    text = normalize_text(value)
    return text if text else None


def main():
    parser = argparse.ArgumentParser(description="Clean the scraped Daraz CSV data.")
    parser.add_argument("--input", type=Path, default=Path("data/daraz_products.csv"), help="raw CSV from scraper.py")
    parser.add_argument("--output", type=Path, default=Path("data/daraz_clean.csv"), help="where to save cleaned CSV")
    args = parser.parse_args()

    print("Reading:", args.input)
    df = pd.read_csv(args.input)
    print("Rows before cleaning:", len(df))
    print("Columns before cleaning:", len(df.columns))

    df = df.drop_duplicates()

    if "product_url" in df.columns:
        df = df.drop_duplicates(subset=["product_url"])

    for column in ["name", "brand", "category", "seller", "image_url"]:
        if column in df.columns:
            df[column] = df[column].apply(clean_text)

    for column in ["price", "original_price"]:
        if column in df.columns:
            df[column] = df[column].apply(clean_price)

    if "rating" in df.columns:
        df["rating"] = df["rating"].apply(clean_rating)

    if "discount_percent" in df.columns:
        df["discount_percent"] = df["discount_percent"].apply(clean_discount_percent)

    for column in ["review_count", "sold_count"]:
        if column in df.columns:
            df[column] = df[column].apply(clean_int_count)

    if "name" in df.columns:
        df = df[df["name"].notna() & (df["name"] != "")]
    if "price" in df.columns:
        df = df[df["price"].notna()]

    # delete null column
    df = df.dropna(axis=1, how="all")

    df = df.reset_index(drop=True)

    print("Rows after cleaning:", len(df))
    print("Columns after cleaning:", len(df.columns))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.output, index=False, encoding="utf-8-sig")
    print("Saved cleaned data to:", args.output)


if __name__ == "__main__":
    main()