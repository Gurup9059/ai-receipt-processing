
from pathlib import Path
import pandas as pd
import re
from decimal import Decimal, InvalidOperation


# Project paths
PROJECT_DIR = Path(__file__).resolve().parent.parent

LABELS_PATH = PROJECT_DIR / "data" / "test" / "evaluation_labels.csv"
RESULTS_PATH = PROJECT_DIR / "data" / "processed" / "ocr_results.csv"

OUTPUT_DIR = PROJECT_DIR / "data" / "evaluation"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def normalize_text(value):
    """Normalize text for case- and punctuation-insensitive comparison."""

    if pd.isna(value):
        return ""

    value = str(value).lower().strip()

    # Keep only letters and numbers
    value = re.sub(r"[^a-z0-9]", "", value)

    return value


def normalize_total(value):
    """Normalize monetary values before comparison."""

    if pd.isna(value):
        return None

    value = str(value).strip()

    # Remove currency symbols, commas and spaces
    value = re.sub(r"[^\d.\-]", "", value)

    try:
        return Decimal(value).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None


def evaluate_ocr():

    # Load ground truth and OCR predictions
    labels_df = pd.read_csv(LABELS_PATH)
    results_df = pd.read_csv(RESULTS_PATH)

    # Match receipts using their image filenames
    comparison_df = labels_df.merge(
        results_df,
        on="image_file",
        how="left",
        suffixes=("_actual", "_predicted")
    )

    fields = ["company", "address", "date", "total"]

    for field in fields:

        actual_col = f"{field}_actual"
        predicted_col = f"{field}_predicted"

        if field == "total":

            comparison_df[f"{field}_correct"] = [
                normalize_total(actual) == normalize_total(predicted)
                and normalize_total(actual) is not None
                for actual, predicted in zip(
                    comparison_df[actual_col],
                    comparison_df[predicted_col]
                )
            ]

        else:

            comparison_df[f"{field}_correct"] = [
                normalize_text(actual) == normalize_text(predicted)
                and normalize_text(actual) != ""
                for actual, predicted in zip(
                    comparison_df[actual_col],
                    comparison_df[predicted_col]
                )
            ]

    # Calculate accuracy for each field
    print("\n========== OCR ACCURACY REPORT ==========\n")

    metrics = []

    for field in fields:

        correct = int(comparison_df[f"{field}_correct"].sum())
        total = len(comparison_df)

        accuracy = (correct / total * 100) if total else 0

        metrics.append({
            "field": field,
            "correct": correct,
            "total": total,
            "accuracy_percent": round(accuracy, 2)
        })

        print(
            f"{field.capitalize()} Accuracy: "
            f"{accuracy:.2f}% ({correct}/{total})"
        )

    metrics_df = pd.DataFrame(metrics)

    print("\nOverall field accuracy:",
          round(metrics_df["accuracy_percent"].mean(), 2), "%")

    # Save detailed comparison and metrics
    comparison_path = OUTPUT_DIR / "ocr_comparison.csv"
    metrics_path = OUTPUT_DIR / "ocr_metrics.csv"

    comparison_df.to_csv(comparison_path, index=False)
    metrics_df.to_csv(metrics_path, index=False)

    print("\nEvaluation completed.")
    print("Detailed comparison:", comparison_path)
    print("Accuracy report:", metrics_path)

    print("\nIncorrect predictions:")
    incorrect_rows = comparison_df[
        ~comparison_df[[f"{field}_correct" for field in fields]].all(axis=1)
    ]

    print(
        incorrect_rows[
            ["image_file"] +
            [f"{field}_actual" for field in fields] +
            [f"{field}_predicted" for field in fields]
        ].head(10).to_string(index=False)
    )


if __name__ == "__main__":
    evaluate_ocr()
