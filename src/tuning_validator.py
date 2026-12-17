
from pathlib import Path
import json
import pandas as pd

PREDICTIONS_FILE = Path("data/splits/tuning_results.csv")
LINE_ITEMS_FILE = Path("data/splits/line_item_results.csv")
LINE_ITEM_FOLDER = Path("data/splits/line_item_results")

OUTPUT_FILE = Path("data/splits/tuning_validated_receipts.csv")


def is_missing(value):
    return pd.isna(value) or not str(value).strip()


def validate_total(value):
    try:
        amount = float(value)
        return pd.notna(amount) and amount > 0 and amount != float("inf")
    except (ValueError, TypeError):
        return False


def inspect_line_items(row):
    reasons = []
    largest_check = "NOT_CHECKED"

    image_file = row["image_file"]
    receipt_id = Path(image_file).stem

    json_file = LINE_ITEM_FOLDER / f"{receipt_id}.json"

    if not json_file.exists():
        return "REVIEW", "Missing line-item result", largest_check

    try:
        with open(json_file, "r", encoding="utf-8") as file:
            data = json.load(file)
    except (json.JSONDecodeError, OSError):
        return "REVIEW", "Unreadable line-item result", largest_check

    if data.get("status") != "SUCCESS":
        return "REVIEW", "Line-item extraction failed", largest_check

    if data.get("line_items_confident") is not True:
        reasons.append(
            data.get("uncertainty_reason")
            or "Low-confidence line-item extraction"
        )

    items = data.get("line_items", [])

    # Adjustment notes and negative items need manual review.
    adjustment_terms = [
        "adjustment note",
        "credit note",
        "debit note"
    ]

    # This check uses the item descriptions and OCR text
    # to identify receipts that need special handling.
    ocr_file = Path("data/processed/ocr_text") / f"{receipt_id}.txt"

    ocr_text = (
        ocr_file.read_text(encoding="utf-8").lower()
        if ocr_file.exists()
        else ""
    )

    if any(term in ocr_text for term in adjustment_terms):
        reasons.append("Adjustment or credit note requires manual review")

    negative_items = [
        item for item in items
        if isinstance(item, dict)
        and item.get("item_amount") is not None
        and float(item["item_amount"]) < 0
    ]

    if negative_items:
        reasons.append("Negative line items require manual review")

    largest = data.get("largest_item_amount")
    total = row.get("total_amount")

    if largest is not None and validate_total(total):
        largest = float(largest)
        total = float(total)

        if largest > total and not reasons:
            reasons.append(
                "Largest item exceeds receipt total; "
                "discount or adjustment needs verification"
            )
            largest_check = "REVIEW"
        elif largest <= total:
            largest_check = "PASS"
        else:
            largest_check = "REVIEW"

    elif data.get("line_items_confident") is True:
        largest_check = "NOT_CHECKED"

    status = "REVIEW" if reasons else "PASS"

    return status, "; ".join(reasons), largest_check


def main():

    predictions = pd.read_csv(PREDICTIONS_FILE)
    line_items = pd.read_csv(LINE_ITEMS_FILE)

    df = predictions.merge(
        line_items[["image_file", "status", "line_items_confident"]],
        on="image_file",
        how="left",
        validate="one_to_one"
    )

    results = df.apply(inspect_line_items, axis=1)

    df["line_item_validation_status"] = [
        result[0] for result in results
    ]

    df["line_item_review_reason"] = [
        result[1] for result in results
    ]

    df["largest_item_check"] = [
        result[2] for result in results
    ]

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False)

    print("\n========== TUNING VALIDATION SUMMARY ==========")
    print(f"Total receipts: {len(df)}")
    print(
        "PASS:",
        (df["line_item_validation_status"] == "PASS").sum()
    )
    print(
        "REVIEW:",
        (df["line_item_validation_status"] == "REVIEW").sum()
    )
    print("\nLargest item check:")
    print(df["largest_item_check"].value_counts().to_string())
    print(f"\nSaved to: {OUTPUT_FILE}")
    print("===============================================")


if __name__ == "__main__":
    main()
