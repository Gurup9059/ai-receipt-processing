import pandas as pd
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

v = pd.read_csv("data/processed/validated_receipts_with_confidence.csv")
l = pd.read_csv("data/test/evaluation_labels.csv")

df = v.merge(l, on="image_file", how="inner", validate="one_to_one")

def normalize_text(value):
    if pd.isna(value):
        return ""
    return re.sub(r"[^a-z0-9]", "", str(value).lower().strip())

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

def compare_total(expected, predicted):
    try:
        expected_clean = re.sub(r"[^0-9.\-]", "", str(expected))
        predicted_clean = re.sub(r"[^0-9.\-]", "", str(predicted))

        if not expected_clean or not predicted_clean:
            return False

        return abs(
            Decimal(expected_clean) - Decimal(predicted_clean)
        ) <= Decimal("0.01")

    except (InvalidOperation, TypeError, ValueError):
        return False

df["company_correct"] = df.apply(
    lambda r: normalize_text(r["merchant_name"]) ==
              normalize_text(r["company"]), axis=1
)

df["address_correct"] = df.apply(
    lambda r: normalize_text(r["merchant_address"]) ==
              normalize_text(r["address"]), axis=1
)

df["date_correct"] = df.apply(
    lambda r: normalize_date(r["receipt_date"]) is not None
              and normalize_date(r["receipt_date"]) ==
                  normalize_date(r["date"]), axis=1
)

df["total_correct"] = df.apply(
    lambda r: compare_total(r["total"], r["total_amount"]), axis=1
)

checks = [
    "company_correct",
    "address_correct",
    "date_correct",
    "total_correct"
]

df["all_four_correct"] = df[checks].all(axis=1)

print("MATCHED RECEIPTS:", len(df))

print("\nFIELD ACCURACY:")
for field in checks:
    correct = int(df[field].sum())
    print(f"{field}: {correct}/{len(df)} = {correct/len(df)*100:.2f}%")

print("\nSMART ROUTING VS ACTUAL ACCURACY:")

summary = df.groupby("validation_status").agg(
    receipts=("image_file", "count"),
    all_four_correct=("all_four_correct", "sum")
)

summary["at_least_one_error"] = (
    summary["receipts"] - summary["all_four_correct"]
)

summary["correct_percent"] = (
    summary["all_four_correct"] / summary["receipts"] * 100
).round(2)

summary["error_percent"] = (
    summary["at_least_one_error"] / summary["receipts"] * 100
).round(2)

print(summary.to_string())

print("\nTOTAL RECEIPTES WITH ALL FOUR CORRECT:",
      int(df["all_four_correct"].sum()))

print("RECEIPTS WITH AT LEAST ONE ERROR:",
      int((~df["all_four_correct"]).sum()))

output = "data/processed/smart_routing_analysis.csv"
df.to_csv(output, index=False)
print("\nDetailed results saved to:", output)
