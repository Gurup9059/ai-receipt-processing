@'
import csv
import re
import unicodedata
from pathlib import Path
from datetime import datetime
from decimal import Decimal, InvalidOperation

BASE = Path(__file__).resolve().parent
LABELS = BASE / "data/splits/tuning_labels.csv"
PREDICTIONS = BASE / "data/splits/tuning_results.csv"
OUTPUT = BASE / "data/splits"

def read_csv(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def normalize_text(value):
    if not value:
        return ""
    value = unicodedata.normalize("NFKC", str(value)).lower()
    value = "".join(
        " " if unicodedata.category(c).startswith("P") else c
        for c in value
    )
    return " ".join(value.split())

def normalize_date(value):
    if not value:
        return ""
    value = str(value).strip()
    for fmt in (
        "%d/%m/%Y", "%d/%m/%y",
        "%Y-%m-%d", "%d-%m-%Y", "%d-%m-%y"
    ):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return ""

def normalize_amount(value):
    if value is None or not str(value).strip():
        return None
    cleaned = str(value).strip().replace(",", "")
    cleaned = re.sub(r"[^0-9.\-]", "", cleaned)
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None

labels = read_csv(LABELS)
predictions = read_csv(PREDICTIONS)

prediction_map = {
    row["image_file"].strip(): row
    for row in predictions
    if row.get("image_file")
}
# Verify tuning dataset coverage
label_files = {
    row["image_file"].strip()
    for row in labels
    if row.get("image_file")
}

prediction_files = set(prediction_map.keys())

missing_receipts = label_files - prediction_files
extra_receipts = prediction_files - label_files

print("\nTUNING DATASET COVERAGE")
print("-" * 40)
print("Labelled receipts:", len(label_files))
print("Predicted receipts:", len(prediction_files))
print("Missing predictions:", len(missing_receipts))
print("Extra predictions:", len(extra_receipts))

if missing_receipts:
    print("Missing files:", sorted(missing_receipts))

fields = {
    "merchant_name": "company",
    "merchant_address": "address",
    "receipt_date": "date",
    "total_amount": "total",
}

summary = []
details = []

for predicted_field, actual_field in fields.items():
    evaluated = 0
    correct = 0
    missing = 0
    unparseable = 0

    for label in labels:
        image_file = label.get("image_file", "").strip()
        actual = label.get(actual_field, "").strip()
        prediction = prediction_map.get(image_file, {})
        predicted = prediction.get(predicted_field, "")
        predicted = str(predicted).strip() if predicted is not None else ""

        if not actual:
            continue

        evaluated += 1
        match = False
        difference = ""

        if not predicted:
            missing += 1
            result = "MISSING_PREDICTION"

        elif predicted_field in ("merchant_name", "merchant_address"):
            match = normalize_text(actual) == normalize_text(predicted)
            result = "CORRECT" if match else "INCORRECT"

        elif predicted_field == "receipt_date":
            actual_date = normalize_date(actual)
            predicted_date = normalize_date(predicted)

            if not actual_date or not predicted_date:
                unparseable += 1
                result = "UNPARSEABLE_DATE"
            else:
                match = actual_date == predicted_date
                result = "CORRECT" if match else "INCORRECT"

        else:
            actual_amount = normalize_amount(actual)
            predicted_amount = normalize_amount(predicted)

            if actual_amount is None or predicted_amount is None:
                unparseable += 1
                result = "UNPARSEABLE_AMOUNT"
            else:
                difference = str(abs(actual_amount - predicted_amount))
                match = abs(actual_amount - predicted_amount) <= Decimal("0.01")
                result = "CORRECT" if match else "INCORRECT"

        if match:
            correct += 1

        details.append({
            "image_file": image_file,
            "field": predicted_field,
            "ground_truth": actual,
            "prediction": predicted,
            "result": result,
            "absolute_amount_difference": difference,
        })

    accuracy = (correct / evaluated * 100) if evaluated else 0

    summary.append({
        "field": predicted_field,
        "evaluated": evaluated,
        "correct": correct,
        "incorrect_or_unparseable": evaluated - correct - missing,
        "missing_predictions": missing,
        "accuracy_percent": round(accuracy, 2),
    })

OUTPUT.mkdir(parents=True, exist_ok=True)

with open(OUTPUT / "field_accuracy_summary.csv", "w",
          encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=summary[0].keys())
    writer.writeheader()
    writer.writerows(summary)

with open(OUTPUT / "field_accuracy_details.csv", "w",
          encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=details[0].keys())
    writer.writeheader()
    writer.writerows(details)

print("\nFIELD-LEVEL EXTRACTION ACCURACY")
print("-" * 65)

for item in summary:
    print(
        f"{item['field']:20} "
        f"{item['correct']}/{item['evaluated']} correct | "
        f"{item['accuracy_percent']}%"
    )

print("-" * 65)
print(f"Ground-truth receipts: {len(labels)}")
print(f"Prediction receipts:   {len(predictions)}")
print(f"Matched receipts:      {sum(1 for x in labels if x.get('image_file', '').strip() in prediction_map)}")
print("\nReports saved:")
print(OUTPUT / "field_accuracy_summary.csv")
print(OUTPUT / "field_accuracy_details.csv")
'@ | Set-Content evaluate_accuracy.py -Encoding UTF8