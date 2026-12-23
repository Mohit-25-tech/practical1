import argparse
import csv
from statistics import median
from collections import Counter


def is_number(value):
    try:
        float(value)
        return True
    except (TypeError, ValueError):
        return False


def preprocess(input_file, output_file):
    with open(input_file, "r", newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        fieldnames = reader.fieldnames
        if not fieldnames:
            raise ValueError("Input CSV has no header row.")
        if len(set(fieldnames)) != len(fieldnames):
            raise ValueError("Input CSV contains duplicate column names.")

        rows = []
        for row_number, row in enumerate(reader, start=2):
            if None in row:
                raise ValueError(
                    f"CSV record {row_number} has more fields than the header."
                )
            rows.append(
                {column: (value or "").strip() for column, value in row.items()}
            )

    unique_rows = []
    seen = set()
    for row in rows:
        key = tuple(row[column] for column in fieldnames)
        if key not in seen:
            seen.add(key)
            unique_rows.append(row)

    for column in fieldnames:
        values = [row[column] for row in unique_rows if row[column]]
        numeric_values = [float(value) for value in values if is_number(value)]

        if numeric_values and len(numeric_values) == len(values):
            replacement = str(median(numeric_values))
            for row in unique_rows:
                if not row[column]:
                    row[column] = replacement
        else:
            if values:
                replacement = Counter(values).most_common(1)[0][0]
                for row in unique_rows:
                    if not row[column]:
                        row[column] = replacement

    with open(output_file, "w", newline="", encoding="utf-8") as destination:
        writer = csv.DictWriter(destination, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(unique_rows)

    print(f"Preprocessed {len(rows)} rows; wrote {len(unique_rows)} unique rows to {output_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clean a CSV dataset.")
    parser.add_argument("input_file", help="Path to the input CSV file")
    parser.add_argument("output_file", help="Path for the processed CSV file")
    args = parser.parse_args()

    preprocess(args.input_file, args.output_file)
