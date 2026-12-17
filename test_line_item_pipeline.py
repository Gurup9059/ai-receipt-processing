
import json
import re
import time
from pathlib import Path

import pandas as pd

from src.line_item_extractor import (
    extract_line_items,
    MODEL_NAME
)


LABELS_FILE = Path("data/splits/tuning_labels.csv")
PREDICTIONS_FILE = Path("data/splits/tuning_results.csv")
OCR_FOLDER = Path("data/processed/ocr_text")

OUTPUT_FOLDER = Path("data/splits/line_item_results")
OUTPUT_CSV = Path("data/splits/line_item_results.csv")

MIN_REQUEST_INTERVAL = 5.5
MAX_ATTEMPTS = 4

last_request_time = 0.0


def wait_for_request_slot():
    global last_request_time

    elapsed = time.monotonic() - last_request_time
    remaining = MIN_REQUEST_INTERVAL - elapsed

    if remaining > 0:
        print(
            f"Request pacing: waiting {remaining:.1f} seconds",
            flush=True
        )
        time.sleep(remaining)

    last_request_time = time.monotonic()


def is_transient_error(error):
    message = str(error).upper()

    return any(term in message for term in [
        "429",
        "RESOURCE_EXHAUSTED",
        "503",
        "UNAVAILABLE",
        "500",
        "502",
        "504",
        "INTERNAL",
        "OVERLOADED"
    ])


def get_retry_delay(error, attempt):
    message = str(error).lower()

    quota_error = (
        "429" in message
        or "resource_exhausted" in message
    )

    if quota_error:
        # Respect the free-tier rate limit.
        return 65

    # Temporary server errors: 10, 20, 40 seconds.
    return 10 * (2 ** (attempt - 1))


def load_existing_result(output_file):
    if not output_file.exists():
        return None

    try:
        with open(output_file, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return None


def save_result(output_file, result):
    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(
            result,
            file,
            ensure_ascii=False,
            indent=2
        )


def call_with_retry(ocr_text, receipt_total, currency):
    for attempt in range(1, MAX_ATTEMPTS + 1):

        try:
            wait_for_request_slot()

            start_time = time.perf_counter()

            result = extract_line_items(
                ocr_text,
                receipt_total,
                currency
            )

            elapsed = round(time.perf_counter() - start_time, 3)

            return result, elapsed

        except Exception as exc:

            print(
                f"Attempt {attempt}/{MAX_ATTEMPTS} failed: {exc}",
                flush=True
            )

            if not is_transient_error(exc):
                raise

            if attempt == MAX_ATTEMPTS:
                raise

            delay = get_retry_delay(exc, attempt)

            print(
                f"Temporary API error. Retrying in {delay} seconds...",
                flush=True
            )

            time.sleep(delay)

    raise RuntimeError("All retry attempts failed")


def main():

    if not LABELS_FILE.exists():
        raise FileNotFoundError(f"Missing file: {LABELS_FILE}")

    if not PREDICTIONS_FILE.exists():
        raise FileNotFoundError(f"Missing file: {PREDICTIONS_FILE}")

    labels = pd.read_csv(LABELS_FILE)
    predictions = pd.read_csv(PREDICTIONS_FILE)

    required_columns = {"image_file", "total_amount"}

    if not required_columns.issubset(predictions.columns):
        raise ValueError(
            f"Predictions must contain columns: {required_columns}"
        )

    prediction_lookup = (
        predictions.drop_duplicates("image_file")
        .set_index("image_file")
        .to_dict("index")
    )

    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

    print(f"Total tuning receipts: {len(labels)}", flush=True)
    print(f"Configured model: {MODEL_NAME}", flush=True)

    for index, row in labels.iterrows():

        image_file = str(row["image_file"])
        receipt_id = Path(image_file).stem

        ocr_file = OCR_FOLDER / f"{receipt_id}.txt"
        output_file = OUTPUT_FOLDER / f"{receipt_id}.json"

        existing = load_existing_result(output_file)

        # Preserve successful results; retry failed or invalid files.
        if existing and existing.get("status") == "SUCCESS":
            print(
                f"Preserving successful result: {image_file}",
                flush=True
            )
            continue

        if not ocr_file.exists():
            print(f"Missing OCR file: {image_file}", flush=True)
            continue

        prediction = prediction_lookup.get(image_file)

        if prediction is None:
            print(
                f"Missing Approach A prediction: {image_file}",
                flush=True
            )
            continue

        receipt_total = pd.to_numeric(
            prediction.get("total_amount"),
            errors="coerce"
        )

        currency = prediction.get("currency", "RM")

        if pd.isna(receipt_total) or receipt_total <= 0:
            print(
                f"Invalid predicted total: {image_file}",
                flush=True
            )
            continue

        if pd.isna(currency) or not str(currency).strip():
            currency = "RM"

        print(
            f"\n[{index + 1}/{len(labels)}] Processing {image_file}",
            flush=True
        )

        try:
            ocr_text = ocr_file.read_text(encoding="utf-8")

            result, elapsed = call_with_retry(
                ocr_text,
                float(receipt_total),
                str(currency)
            )

            result["image_file"] = image_file
            result["receipt_total"] = float(receipt_total)
            result["currency"] = str(currency)
            result["processing_time_seconds"] = elapsed
            result["model_name"] = MODEL_NAME
            result["status"] = "SUCCESS"
            result["error"] = ""

        except Exception as exc:

            result = {
                "image_file": image_file,
                "receipt_total": float(receipt_total),
                "currency": str(currency),
                "line_items": [],
                "largest_item_amount": None,
                "line_items_confident": False,
                "uncertainty_reason": str(exc),
                "processing_time_seconds": None,
                "model_name": MODEL_NAME,
                "status": "FAILED",
                "error": str(exc)
            }

            print(
                f"Final failure: {image_file} - {exc}",
                flush=True
            )

        save_result(output_file, result)

        print(
            f"Saved: {image_file} | "
            f"Status: {result['status']} | "
            f"Confident: {result.get('line_items_confident', False)}",
            flush=True
        )

    # Rebuild summary from all saved JSON results.
    all_results = []

    for result_file in OUTPUT_FOLDER.glob("*.json"):
        try:
            with open(result_file, "r", encoding="utf-8") as file:
                all_results.append(json.load(file))
        except (json.JSONDecodeError, OSError) as exc:
            print(
                f"Could not read {result_file.name}: {exc}",
                flush=True
            )

    if not all_results:
        print("No line-item results were generated.", flush=True)
        return

    summary = pd.DataFrame(all_results)
    summary.to_csv(OUTPUT_CSV, index=False)

    successful = summary["status"].eq("SUCCESS")
    failed = summary["status"].eq("FAILED")

    confident = (
        successful
        & summary["line_items_confident"].eq(True)
    )

    low_confidence = (
        successful
        & summary["line_items_confident"].eq(False)
    )

    print("\n========== LINE ITEM SUMMARY ==========", flush=True)
    print(f"Total saved: {len(summary)}", flush=True)
    print(f"Successful: {successful.sum()}", flush=True)
    print(f"Failed: {failed.sum()}", flush=True)
    print(f"Confident: {confident.sum()}", flush=True)
    print(f"Low confidence: {low_confidence.sum()}", flush=True)
    print(f"Model: {MODEL_NAME}", flush=True)
    print(f"Output CSV: {OUTPUT_CSV}", flush=True)


if __name__ == "__main__":
    main()
