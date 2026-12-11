
import pandas as pd
from pathlib import Path

INPUT_FILE = Path("data/processed/pipeline_results_v3.csv")
OUTPUT_FILE = Path("data/processed/quality_check_results.csv")


def check_receipt(row):
    review_reasons = []
    info_reasons = []

    # Merchant validation
    if pd.isna(row["merchant_name"]) or str(row["merchant_name"]).strip() == "":
        review_reasons.append("Missing merchant name")

    # Date validation
    if pd.isna(row["receipt_date"]) or str(row["receipt_date"]).strip() == "":
        review_reasons.append("Missing receipt date")

    # Total validation
    try:
        total = float(row["total_amount"])
        if total <= 0:
            review_reasons.append("Invalid total amount")
    except (ValueError, TypeError):
        review_reasons.append("Missing or invalid total amount")

    # Tax: missing value is informational
    if pd.isna(row["tax_amount"]):
        info_reasons.append("Tax amount not extracted")

    # Currency: missing value is informational
    if pd.isna(row["currency"]) or str(row["currency"]).strip() == "":
        info_reasons.append("Currency not extracted")

    if review_reasons:
        quality_status = "REVIEW"
    elif info_reasons:
        quality_status = "PASS_WITH_INFO"
    else:
        quality_status = "PASS"

    return pd.Series({
        "quality_status": quality_status,
        "review_reason": "; ".join(review_reasons),
        "info_reason": "; ".join(info_reasons)
    })


def main():
    df = pd.read_csv(INPUT_FILE)

    results = df.apply(check_receipt, axis=1)
    df = pd.concat([df, results], axis=1)

    df.to_csv(OUTPUT_FILE, index=False)

    print("\nQUALITY CHECK SUMMARY")
    print("---------------------")
    print("Total receipts:", len(df))
    print("Passed:", (df["quality_status"] == "PASS").sum())
    print("Passed with information:", (df["quality_status"] == "PASS_WITH_INFO").sum())
    print("Need review:", (df["quality_status"] == "REVIEW").sum())

    print("\nReceipts requiring manual review:")
    review = df[df["quality_status"] == "REVIEW"]

    if not review.empty:
        print(
            review[
                ["image_file", "quality_status", "review_reason"]
            ].to_string(index=False)
        )

    print("\nUpdated results saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
