
import pandas as pd
from pathlib import Path


def generate_analytics():

    base_path = Path("data/processed")

    ocr_file = base_path / "ocr_results.csv"
    gemini_file = base_path / "gemini_extracted_results.csv"
    comparison_file = base_path / "ocr_gemini_comparison.csv"

    ocr = pd.read_csv(ocr_file)
    gemini = pd.read_csv(gemini_file)
    comparison = pd.read_csv(comparison_file)

    total = len(ocr)

    print("\n========== RECEIPT AI ANALYTICS ==========")

    print("\n1. OCR STATISTICS")

    print("Total receipts:", total)

    print(
        "Successful OCR:",
        (ocr["status"].astype(str).str.lower() == "success").sum()
    )

    print("\n2. GEMINI EXTRACTION STATISTICS")

    for field in [
        "merchant_name",
        "merchant_address",
        "receipt_date",
        "total_amount"
    ]:

        if field in gemini.columns:

            missing = gemini[field].isna().sum()

            print(f"{field}: {len(gemini) - missing} available, {missing} missing")

    print("\n3. OCR VS GEMINI COMPARISON")

    for field in [
        "company",
        "address",
        "date",
        "total"
    ]:

        column = f"{field}_comparison"

        if column in comparison.columns:

            matches = (comparison[column] == "MATCH").sum()

            percentage = (
                matches / len(comparison) * 100
                if len(comparison) > 0 else 0
            )

            print(f"{field} agreement: {percentage:.2f}%")

    print("\n==========================================")

    # Save analytics summary
    summary = {
        "total_receipts": total,
        "successful_ocr": int(
            (ocr["status"].astype(str).str.lower() == "success").sum()
        ),
        "gemini_processed": len(gemini),
        "comparison_records": len(comparison)
    }

    pd.DataFrame([summary]).to_csv(
        base_path / "receipt_analytics_summary.csv",
        index=False
    )

    print("\nAnalytics saved successfully!")


if __name__ == "__main__":
    generate_analytics()
