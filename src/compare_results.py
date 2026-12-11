
import pandas as pd
from pathlib import Path
import re


def is_missing(value):
    return pd.isna(value) or str(value).strip() == ""


def normalize_text(value):
    if is_missing(value):
        return None

    return " ".join(str(value).strip().lower().split())


def normalize_amount(value):
    if is_missing(value):
        return None

    cleaned = re.sub(r"[^\d.\-]", "", str(value).replace(",", ""))

    try:
        return round(float(cleaned), 2)
    except (ValueError, TypeError):
        return None


def normalize_date(value):
    if is_missing(value):
        return None

    try:
        date = pd.to_datetime(
            str(value).strip(),
            format="mixed",
            dayfirst=True,
            errors="coerce"
        )

        if pd.isna(date):
            return None

        return date.strftime("%Y-%m-%d")

    except (ValueError, TypeError):
        return None


def compare_field(original, extracted, field_type="text"):

    if is_missing(original) and is_missing(extracted):
        return "BOTH_MISSING"

    if is_missing(original):
        return "GEMINI_FOUND"

    if is_missing(extracted):
        return "OCR_ONLY"

    if field_type == "amount":
        original_value = normalize_amount(original)
        extracted_value = normalize_amount(extracted)

    elif field_type == "date":
        original_value = normalize_date(original)
        extracted_value = normalize_date(extracted)

    else:
        original_value = normalize_text(original)
        extracted_value = normalize_text(extracted)

    if original_value is None or extracted_value is None:
        return "UNCOMPARABLE"

    if original_value == extracted_value:
        return "MATCH"

    return "MISMATCH"


def compare_results(ocr_csv, gemini_csv, output_csv):

    ocr_df = pd.read_csv(ocr_csv)
    gemini_df = pd.read_csv(gemini_csv)

    # Check required columns
    if "image_file" not in ocr_df.columns:
        raise ValueError("image_file column missing in OCR CSV")

    if "image_file" not in gemini_df.columns:
        raise ValueError("image_file column missing in Gemini CSV")

    # Remove duplicate receipt records
    ocr_df = ocr_df.drop_duplicates(subset=["image_file"])
    gemini_df = gemini_df.drop_duplicates(subset=["image_file"])

    # Match receipts using image filename
    merged = pd.merge(
        ocr_df,
        gemini_df,
        on="image_file",
        how="outer",
        suffixes=("_ocr", "_gemini"),
        indicator=True
    )

    fields = {
        "company": ("merchant_name", "text"),
        "address": ("merchant_address", "text"),
        "date": ("receipt_date", "date"),
        "total": ("total_amount", "amount")
    }

    comparison = []

    for _, row in merged.iterrows():

        result = {
            "image_file": row["image_file"],
            "record_status": row["_merge"]
        }

        match_count = 0
        mismatch_count = 0

        for ocr_field, (gemini_field, field_type) in fields.items():

            original = row.get(ocr_field)
            extracted = row.get(gemini_field)

            status = compare_field(
                original,
                extracted,
                field_type
            )

            result[f"{ocr_field}_comparison"] = status

            if status == "MATCH":
                match_count += 1

            elif status in ["MISMATCH", "OCR_ONLY", "GEMINI_FOUND"]:
                mismatch_count += 1

        result["match_count"] = match_count
        result["mismatch_count"] = mismatch_count

        result["overall_comparison"] = (
            "MATCH" if mismatch_count == 0 and match_count > 0
            else "MISMATCH" if mismatch_count > 0
            else "NO_COMPARABLE_FIELDS"
        )

        comparison.append(result)

    result_df = pd.DataFrame(comparison)

    output_path = Path(output_csv)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    result_df.to_csv(output_path, index=False)

    # Print summary
    print("\n========== OCR vs GEMINI COMPARISON ==========")

    print("Total records:", len(result_df))
    print("Present in both files:", (result_df["record_status"] == "both").sum())
    print("Only in OCR:", (result_df["record_status"] == "left_only").sum())
    print("Only in Gemini:", (result_df["record_status"] == "right_only").sum())

    print("\nFIELD-LEVEL RESULTS")

    for field in fields:
        column = f"{field}_comparison"

        print(f"\n{field.upper()}")
        print("Matches:", (result_df[column] == "MATCH").sum())
        print("Mismatches:", (result_df[column] == "MISMATCH").sum())
        print("OCR only:", (result_df[column] == "OCR_ONLY").sum())
        print("Gemini only:", (result_df[column] == "GEMINI_FOUND").sum())
        print("Both missing:", (result_df[column] == "BOTH_MISSING").sum())
        print("Uncomparable:", (result_df[column] == "UNCOMPARABLE").sum())

    print("\nOVERALL RESULTS")
    print(
        "Fully matching records:",
        (result_df["overall_comparison"] == "MATCH").sum()
    )
    print(
        "Records with differences:",
        (result_df["overall_comparison"] == "MISMATCH").sum()
    )
    print(
        "No comparable fields:",
        (result_df["overall_comparison"] == "NO_COMPARABLE_FIELDS").sum()
    )

    print("\nSaved comparison report:", output_path)
    print("==============================================")

    return result_df


if __name__ == "__main__":

    compare_results(
        ocr_csv="data/processed/ocr_results.csv",
        gemini_csv="data/processed/pipeline_results.csv",
        output_csv="data/processed/ocr_gemini_comparison.csv"
    )