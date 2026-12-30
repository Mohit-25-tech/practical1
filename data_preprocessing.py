import argparse
import csv
import math
from datetime import date


AIRBNB_COLUMNS = (
    "id", "name", "host_id", "host_name", "neighbourhood_group",
    "neighbourhood", "latitude", "longitude", "room_type", "price",
    "minimum_nights", "number_of_reviews", "last_review",
    "reviews_per_month", "calculated_host_listings_count", "availability_365",
)


def validate_number(row, column, row_number, minimum, maximum=None, integer=False):
    """Reject missing, non-finite or out-of-range numeric data."""
    try:
        value = int(row[column]) if integer else float(row[column])
    except (TypeError, ValueError):
        raise ValueError(f"CSV record {row_number}: invalid {column}.") from None
    if not math.isfinite(value) or value < minimum or (
        maximum is not None and value > maximum
    ):
        raise ValueError(f"CSV record {row_number}: invalid {column}.")
    return value


def preprocess(input_file, output_file):
    """Clean AB_NYC_2019.csv without inventing listing or review data."""
    unique_rows = []
    seen = {}
    total_rows = missing_names = missing_hosts = no_reviews = zero_prices = 0

    with open(input_file, "r", newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        fieldnames = reader.fieldnames
        if not fieldnames:
            raise ValueError("Input CSV has no header row.")
        if len(set(fieldnames)) != len(fieldnames):
            raise ValueError("Input CSV contains duplicate column names.")
        missing = set(AIRBNB_COLUMNS) - set(fieldnames)
        if missing:
            raise ValueError(f"Missing Airbnb columns: {', '.join(sorted(missing))}")

        for row_number, raw in enumerate(reader, start=2):
            total_rows += 1
            if None in raw:
                raise ValueError(
                    f"CSV record {row_number} has more fields than the header."
                )
            if any(value is None for value in raw.values()):
                raise ValueError(
                    f"CSV record {row_number} has fewer fields than the header."
                )
            row = {column: value.strip() for column, value in raw.items()}

            listing_id = validate_number(row, "id", row_number, 1, integer=True)
            if listing_id in seen:
                if seen[listing_id] != row:
                    raise ValueError(f"Conflicting duplicate listing ID {listing_id}.")
                continue
            seen[listing_id] = row.copy()

            validate_number(row, "host_id", row_number, 1, integer=True)
            validate_number(row, "latitude", row_number, -90, 90)
            validate_number(row, "longitude", row_number, -180, 180)
            price = validate_number(row, "price", row_number, 0, integer=True)
            validate_number(row, "minimum_nights", row_number, 1, integer=True)
            reviews = validate_number(row, "number_of_reviews", row_number, 0, integer=True)
            validate_number(row, "calculated_host_listings_count", row_number, 1, integer=True)
            validate_number(row, "availability_365", row_number, 0, 365, integer=True)

            for column in ("neighbourhood_group", "neighbourhood", "room_type"):
                if not row[column]:
                    raise ValueError(f"CSV record {row_number}: missing {column}.")

            if not row["name"]:
                row["name"] = "Unknown listing"
                missing_names += 1
            if not row["host_name"]:
                row["host_name"] = "Unknown host"
                missing_hosts += 1

            # Unreviewed listings have no last-review date or review activity.
            if reviews == 0:
                if row["last_review"] or (
                    row["reviews_per_month"]
                    and validate_number(row, "reviews_per_month", row_number, 0) != 0
                ):
                    raise ValueError(f"CSV record {row_number}: inconsistent review data.")
                row["reviews_per_month"] = "0"
                no_reviews += 1
            else:
                # Preserve genuinely unknown review data rather than inventing it.
                if row["reviews_per_month"]:
                    validate_number(row, "reviews_per_month", row_number, 0)
                if row["last_review"]:
                    try:
                        date.fromisoformat(row["last_review"])
                    except ValueError:
                        raise ValueError(
                            f"CSV record {row_number}: invalid last_review date."
                        ) from None

            # Zero prices and extreme but valid values are retained for analysis.
            if price == 0:
                zero_prices += 1
            unique_rows.append(row)

    with open(output_file, "w", newline="", encoding="utf-8") as destination:
        writer = csv.DictWriter(destination, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(unique_rows)

    print(f"Preprocessed {total_rows} rows; wrote {len(unique_rows)} unique rows to {output_file}")
    print(f"Duplicate listings removed: {total_rows - len(unique_rows)}")
    print(f"Missing listing names filled: {missing_names}")
    print(f"Missing host names filled: {missing_hosts}")
    print(f"Unreviewed listings with zero review activity: {no_reviews}")
    print(f"Zero-price listings retained: {zero_prices}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clean the NYC Airbnb 2019 CSV dataset.")
    parser.add_argument("input_file", help="Path to the input CSV file")
    parser.add_argument("output_file", help="Path for the processed CSV file")
    args = parser.parse_args()
    preprocess(args.input_file, args.output_file)
