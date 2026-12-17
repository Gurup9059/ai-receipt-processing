
from pathlib import Path
import pandas as pd

INPUT_FILE = Path("data/processed/pipeline_results_v3_with_confidence.csv")
OUTPUT_FILE = Path("data/processed/validated_receipts_with_confidence.csv")


def validate_merchant_name(value):
    return pd.notna(value) and bool(str(value).strip())


def validate_merchant_address(value):
    return pd.notna(value) and bool(str(value).strip())


def validate_receipt_date(value):
    if pd.isna(value) or not str(value).strip():
        return False

    try:
        pd.to_datetime(
            str(value).strip(),
            format="mixed",
            dayfirst=True
        )
        return True
    except (ValueError, TypeError):
        return False


def validate_total_amount(value):
    try:
        amount = float(value)
        return (
            pd.notna(amount)
            and amount > 0
            and amount != float("inf")
        )
    except (ValueError, TypeError):
        return False


def validate_receipt(row):

    review_reasons = []
    invalid_reasons = []

    def is_missing(value):
        return pd.isna(value) or not str(value).strip()

    # Merchant name
    merchant_name_valid = validate_merchant_name(
        row.get("merchant_name")
    )

    if not merchant_name_valid:
        review_reasons.append("Missing merchant name")

    # Merchant address
    merchant_address_valid = validate_merchant_address(
        row.get("merchant_address")
    )

    if not merchant_address_valid:
        review_reasons.append("Missing merchant address")

    # Receipt date
    receipt_date = row.get("receipt_date")
    receipt_date_valid = validate_receipt_date(receipt_date)

    if is_missing(receipt_date):
        review_reasons.append("Missing receipt date")

    elif not receipt_date_valid:
        invalid_reasons.append("Invalid receipt date format")

    # Total amount
    total_amount_valid = validate_total_amount(
        row.get("total_amount")
    )

    if not total_amount_valid:
        invalid_reasons.append("Missing or invalid total amount")

    # Tax amount
    tax_amount = row.get("tax_amount")
    tax_amount_valid = False

    if is_missing(tax_amount):
        review_reasons.append("Missing tax amount")

    else:
        try:
            tax_value = float(tax_amount)

            if (
                pd.notna(tax_value)
                and tax_value >= 0
                and tax_value != float("inf")
            ):
                tax_amount_valid = True

            else:
                invalid_reasons.append(
                    "Invalid or negative tax amount"
                )

        except (ValueError, TypeError):
            invalid_reasons.append("Invalid tax amount")

    # Confidence check
    confidence_status = str(
        row.get("confidence_status", "LOW")
    ).strip().upper()

    confidence_reason = row.get("confidence_reason", "")

    if confidence_status != "HIGH":
        reason = "Low or missing extraction confidence"

        if not is_missing(confidence_reason):
            reason += ": " + str(confidence_reason)

        review_reasons.append(reason)

    # Final status
    if invalid_reasons:
        status = "INVALID"

    elif review_reasons:
        status = "REVIEW"

    else:
        status = "VALID"

    return {
        "merchant_name_valid": merchant_name_valid,
        "merchant_address_valid": merchant_address_valid,
        "receipt_date_valid": receipt_date_valid,
        "total_amount_valid": total_amount_valid,
        "tax_amount_valid": tax_amount_valid,
        "validation_status": status,
        "review_reason": "; ".join(review_reasons),
        "invalid_reason": "; ".join(invalid_reasons)
    }


def run_validation():

    if not INPUT_FILE.exists():
        print(f"Pipeline results file not found: {INPUT_FILE}")
        return

    df = pd.read_csv(INPUT_FILE)

    df = df[df["status"] == "SUCCESS"].copy()

    validation_results = df.apply(
        validate_receipt,
        axis=1
    )

    validation_df = pd.DataFrame(
        validation_results.tolist(),
        index=df.index
    )

    final_df = pd.concat(
        [df, validation_df],
        axis=1
    )

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    final_df.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print("\n========== VALIDATION SUMMARY ==========")
    print(f"Total receipts: {len(final_df)}")
    print(f"VALID: {(final_df['validation_status'] == 'VALID').sum()}")
    print(f"INVALID: {(final_df['validation_status'] == 'INVALID').sum()}")
    print(f"REVIEW: {(final_df['validation_status'] == 'REVIEW').sum()}")

    print("\nConfidence summary:")

    print(
        f"HIGH: {(final_df['confidence_status'] == 'HIGH').sum()}"
    )

    print(
        f"LOW: {(final_df['confidence_status'] == 'LOW').sum()}"
    )

    print(f"\nSaved to: {OUTPUT_FILE}")
    print("========================================")


if __name__ == "__main__":
    run_validation()
