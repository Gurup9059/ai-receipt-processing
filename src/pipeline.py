
from pathlib import Path
import pandas as pd
import subprocess
import sys
import json


# ==========================================
# CONFIGURATION
# ==========================================

INPUT_FOLDER = Path("data/test/images")

OUTPUT_FILE = Path("data/processed/pipeline_results_v3.csv")

WORKER_FOLDER = Path("data/processed/worker_results")

IMAGE_EXTENSIONS = [".jpg", ".jpeg", ".png"]


# ==========================================
# SAVE RESULTS
# ==========================================

def save_results(results):

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df = pd.DataFrame(results)

    df.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print(f"Progress saved: {len(df)} receipts", flush=True)


# ==========================================
# PROCESS ONE RECEIPT IN A NEW PROCESS
# ==========================================

def process_receipt_image(image_path):

    print(f"\nProcessing: {image_path.name}", flush=True)

    worker_output = WORKER_FOLDER / (
        image_path.stem + "_result.json"
    )

    # Remove only this receipt's old temporary result
    if worker_output.exists():
        worker_output.unlink()

    command = [
        sys.executable,
        "-u",
        "-m",
        "src.receipt_worker",
        str(image_path),
        str(worker_output)
    ]

    try:

        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace"
        )

        if completed.stdout:
            print(completed.stdout, flush=True)

        if completed.stderr:
            print(completed.stderr[-3000:], flush=True)

        # Read worker result
        if worker_output.exists():

            with open(
                worker_output,
                "r",
                encoding="utf-8"
            ) as file:

                result = json.load(file)

            return result

        # Worker crashed before saving its result
        return {
            "image_file": image_path.name,
            "status": "FAILED",
            "error": (
                f"Worker process crashed. "
                f"Exit code: {completed.returncode}"
            )
        }

    except Exception as e:

        return {
            "image_file": image_path.name,
            "status": "FAILED",
            "error": str(e)
        }


# ==========================================
# MAIN PIPELINE
# ==========================================

def run_pipeline():

    print("\n========== RECEIPT AI PIPELINE ==========\n")

    if not INPUT_FOLDER.exists():

        print(f"Input folder not found: {INPUT_FOLDER}")
        return

    image_files = sorted([
        file for file in INPUT_FOLDER.iterdir()
        if file.is_file()
        and file.suffix.lower() in IMAGE_EXTENSIONS
    ])

    if not image_files:

        print("No receipt images found.")
        return

    print(f"Total receipt images: {len(image_files)}")

    WORKER_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    # Load existing records
    if OUTPUT_FILE.exists():

        existing_df = pd.read_csv(OUTPUT_FILE)

        existing_df = existing_df.astype(object)

        existing_df = existing_df.where(
            pd.notna(existing_df),
            ""
        )

        results = existing_df.to_dict("records")

    else:

        results = []

    # Identify successful receipts
    successful_files = {
        str(row["image_file"])
        for row in results
        if row.get("status") == "SUCCESS"
    }

    print(f"Already successful: {len(successful_files)}")

    remaining_files = [
        file for file in image_files
        if file.name not in successful_files
    ]

    print(f"Remaining receipts: {len(remaining_files)}")

    if not remaining_files:

        print("All receipts processed successfully!")
        return

    # Process each receipt separately
    for index, image_path in enumerate(
        remaining_files,
        start=1
    ):

        print(
            f"\n========== Receipt "
            f"{index}/{len(remaining_files)} ==========",
            flush=True
        )

        result = process_receipt_image(image_path)

        # Replace previous record for this receipt
        results = [
            row for row in results
            if row.get("image_file") != image_path.name
        ]

        results.append(result)

        # Save immediately
        save_results(results)

        print(
            f"Receipt status: {result.get('status')}",
            flush=True
        )

    # ======================================
    # FINAL SUMMARY
    # ======================================

    final_df = pd.DataFrame(results)

    successful = (
        final_df["status"] == "SUCCESS"
    ).sum()

    failed = (
        final_df["status"] == "FAILED"
    ).sum()

    print("\n========== FINAL PIPELINE SUMMARY ==========")

    print(f"Total images: {len(image_files)}")
    print(f"Recorded: {len(final_df)}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")

    print(f"\nResults saved at: {OUTPUT_FILE}")

    print("============================================")


if __name__ == "__main__":

    run_pipeline()
