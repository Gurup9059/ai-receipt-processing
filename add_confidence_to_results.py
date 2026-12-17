
import pandas as pd
from pathlib import Path

from src.llm_extractor import calculate_confidence


# ==========================================
# CONFIGURATION
# ==========================================

INPUT_FILE = Path("data/processed/pipeline_results_v3.csv")

OUTPUT_FILE = Path(
    "data/processed/pipeline_results_v3_with_confidence.csv"
)

OCR_FOLDER = Path("data/processed/ocr_text")


# ==========================================
# ADD CONFIDENCE TO EXISTING RESULTS
# ==========================================

def main():

    df = pd.read_csv(INPUT_FILE)

    confidence_results = []

    for _, row in df.iterrows():

        image_file = row["image_file"]

        ocr_file = OCR_FOLDER / (
            Path(image_file).stem + ".txt"
        )

        if ocr_file.exists():

            ocr_text = ocr_file.read_text(
                encoding="utf-8"
            )

        else:
            ocr_text = ""

        confidence = calculate_confidence(
            row.to_dict(),
            ocr_text
        )

        confidence_results.append(confidence)

    confidence_df = pd.DataFrame(confidence_results)

    final_df = pd.concat(
        [df.reset_index(drop=True), confidence_df],
        axis=1
    )

    final_df.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print("\nCONFIDENCE REPORT")
    print("-------------------------")

    print("Total receipts:", len(final_df))

    print(
        "HIGH:",
        (final_df["confidence_status"] == "HIGH").sum()
    )

    print(
        "LOW:",
        (final_df["confidence_status"] == "LOW").sum()
    )

    print("\nConfidence reasons:")

    print(
        final_df.loc[
            final_df["confidence_status"] == "LOW",
            "confidence_reason"
        ].value_counts()
    )

    print("\nSample results:")

    print(
        final_df[
            [
                "image_file",
                "confidence_status",
                "confidence_reason",
                "confidence_checks_passed"
            ]
        ].head(10).to_string(index=False)
    )

    print("\nSaved to:", OUTPUT_FILE)

    print("\nOriginal pipeline CSV was not modified.")


if __name__ == "__main__":
    main()
