
from pathlib import Path
import pandas as pd


INPUT_FILE = Path("data/processed/pipeline_results.csv")

OUTPUT_FILE = Path("data/processed/validated_receipts.csv")


def validate_merchant_name(value):

    return pd.notna(value) and bool(str(value).strip())


def validate_merchant_address(value):

    return pd.notna(value) and bool(str(value).strip())


def validate_receipt_date(value):

    if pd.isna(value) or not str(value).strip():
        return False

    try:
        pd.to_datetime(str(value).strip(), format="mixed", dayfirst=True)
        return True

    except (ValueError, TypeError):
        return False


def validate_total_amount(value):

    try:
        return float(value) > 0

    except (ValueError, TypeError):
        return False


def validate_tax_amount(value):

    try:
        amount = float(value)

        return amount >= 0

    except (ValueError, TypeError):
        return False


def validate_receipt(row):

    checks = {
        "merchant_name_valid": validate_merchant_name(
            row.get("merchant_name")
        ),

        "merchant_address_valid": validate_merchant_address(
            row.get("merchant_address")
        ),

        "receipt_date_valid": validate_receipt_date(
            row.get("receipt_date")
        ),

        "total_amount_valid": validate_total_amount(
            row.get("total_amount")
        ),

        "tax_amount_valid": validate_tax_amount(
            row.get("tax_amount")
        )
    }

    tax_value = row.get("tax_amount")

    try:
        tax_value = float(tax_value)
    except (ValueError, TypeError):
        tax_value = None

    if not all(checks.values()):
        status = "INVALID"

    elif tax_value is None or tax_value < 0:
        status = "REVIEW"

    else:
        status = "VALID"

    checks["validation_status"] = status

    return checks


def run_validation():

    if not INPUT_FILE.exists():
        print("Pipeline results file not found.")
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

    for status in ["VALID", "INVALID", "REVIEW"]:

        count = (
            final_df["validation_status"] == status
        ).sum()

        print(f"{status}: {count}")

    print(f"\nSaved to: {OUTPUT_FILE}")

    print("========================================")


if __name__ == "__main__":
    run_validation()
