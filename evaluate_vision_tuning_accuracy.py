
import csv
import json
import re
from pathlib import Path
from datetime import datetime
from decimal import Decimal, InvalidOperation

# Project paths
BASE_DIR = Path(__file__).resolve().parent

LABELS_FILE = BASE_DIR / "data" / "splits" / "tuning_labels.csv"
RESULTS_DIR = BASE_DIR / "data" / "splits" / "vision_worker_results"
OUTPUT_DIR = BASE_DIR / "data" / "splits" / "vision_tuning_evaluation"

# Ground-truth field -> prediction field
FIELDS = {
    "company": "merchant_name",
    "address": "merchant_address",
    "date": "receipt_date",
    "total": "total_amount",
}


# Normalize text: ignore case, spaces and punctuation
def normalize_text(value):
    if value is None:
        return ""

    value = str(value).lower().strip()
    return re.sub(r"[^a-z0-9]", "", value)


# Normalize receipt dates
def normalize_date(value):
    if not value:
        return None

    value = str(value).strip()

    formats = [
        "%d/%m/%Y",
        "%d/%m/%y",
        "%Y-%m-%d",
        "%d-%m-%Y",
        "%d-%m-%y",
    ]

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue

    return None


# Compare monetary amounts, ignoring currency symbols and prefixes
def compare_total(expected, predicted):
    try:
        expected_clean = re.sub(
            r"[^0-9.\-]", "", str(expected)
        )
        predicted_clean = re.sub(
            r"[^0-9.\-]", "", str(predicted)
        )

        if not expected_clean or not predicted_clean:
            return False

        expected_value = Decimal(expected_clean)
        predicted_value = Decimal(predicted_clean)

        return abs(expected_value - predicted_value) <= Decimal("0.01")

    except (InvalidOperation, TypeError, ValueError):
        return False


def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Load ground-truth labels
    with LABELS_FILE.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        labels = list(csv.DictReader(file))

    details = []

    counts = {
        field: 0
        for field in FIELDS
    }

    missing_results = 0
    failed_results = 0

    # Evaluate each receipt
    for label in labels:

        image_file = label["image_file"]

        result_file = RESULTS_DIR / (
            Path(image_file).stem + "_result.json"
        )

        prediction = {}
        file_found = result_file.exists()

        if file_found:
            try:
                with result_file.open(
                    "r", encoding="utf-8"
                ) as file:
                    prediction = json.load(file)

                if not isinstance(prediction, dict):
                    prediction = {}

            except (json.JSONDecodeError, OSError):
                prediction = {}
        else:
            missing_results += 1

        status = prediction.get("status", "MISSING")

        if status != "SUCCESS":
            failed_results += 1

        row = {
            "image_file": image_file,
            "result_file_found": file_found,
            "processing_status": status,
        }

        # Compare each ground-truth field
        for ground_field, predicted_field in FIELDS.items():

            expected = label.get(ground_field, "")
            actual = prediction.get(predicted_field, "")

            if ground_field in ("company", "address"):

                expected_normalized = normalize_text(expected)
                actual_normalized = normalize_text(actual)

                matched = (
                    bool(expected_normalized)
                    and expected_normalized == actual_normalized
                )

            elif ground_field == "date":

                expected_date = normalize_date(expected)
                actual_date = normalize_date(actual)

                matched = (
                    expected_date is not None
                    and expected_date == actual_date
                )

            elif ground_field == "total":

                matched = compare_total(expected, actual)

            else:
                matched = False

            row[f"expected_{ground_field}"] = expected
            row[f"predicted_{ground_field}"] = actual
            row[f"{ground_field}_match"] = matched

            if matched:
                counts[ground_field] += 1

        details.append(row)

    # Calculate accuracy
    total = len(labels)

    summary = []

    print("\n========== FIELD-LEVEL ACCURACY ==========")
    print(f"Ground-truth receipts: {total}")
    print(f"Missing worker result files: {missing_results}")
    print(f"Missing or failed processing results: {failed_results}")
    print("------------------------------------------")

    for field in FIELDS:

        correct = counts[field]

        accuracy = (
            correct / total * 100
            if total > 0
            else 0
        )

        summary.append({
            "field": field,
            "correct": correct,
            "total": total,
            "accuracy_percent": round(accuracy, 2),
        })

        print(
            f"{field:10} : {correct}/{total} = {accuracy:.2f}%"
        )

    print("------------------------------------------")
    print("Company/address: case, spaces and punctuation ignored.")
    print("Date: calendar-date comparison.")
    print("Total: numeric comparison with 0.01 tolerance.")
    print("Missing predictions count as incorrect.")
    print("==========================================")

    # Save detailed evaluation
    details_file = OUTPUT_DIR / "accuracy_evaluation.csv"

    if details:

        with details_file.open(
            "w", encoding="utf-8-sig", newline=""
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=details[0].keys()
            )

            writer.writeheader()
            writer.writerows(details)

    # Save accuracy summary
    summary_file = OUTPUT_DIR / "accuracy_summary.csv"

    with summary_file.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "field",
                "correct",
                "total",
                "accuracy_percent",
            ]
        )

        writer.writeheader()
        writer.writerows(summary)

    print("\nEvaluation files saved:")
    print(details_file)
    print(summary_file)


if __name__ == "__main__":
    main()
