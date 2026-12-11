
from pathlib import Path
import pandas as pd

from src.ocr_engine import ReceiptOCR

IMAGE_FOLDER = Path("data/test/images")
OUTPUT_FOLDER = Path("data/processed/ocr_text")
CSV_FILE = Path("data/processed/ocr_recovery_summary.csv")

OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

ocr_engine = ReceiptOCR()

image_files = sorted(IMAGE_FOLDER.glob("*"))

successful = 0
failed = 0
results = []

for index, image_path in enumerate(image_files, start=1):

    if image_path.suffix.lower() not in [".jpg", ".jpeg", ".png"]:
        continue

    output_file = OUTPUT_FOLDER / f"{image_path.stem}.txt"

    # Skip files that already have OCR text
    if output_file.exists() and output_file.stat().st_size > 0:
        successful += 1
        results.append({
            "image_file": image_path.name,
            "status": "SKIPPED_EXISTING",
            "characters": output_file.stat().st_size,
            "error": ""
        })
        continue

    try:
        print(f"[{index}] Processing {image_path.name}", flush=True)

        ocr_text = ocr_engine.extract_text(image_path)

        if not ocr_text or not ocr_text.strip():
            raise ValueError("No OCR text extracted")

        output_file.write_text(ocr_text, encoding="utf-8")

        successful += 1

        results.append({
            "image_file": image_path.name,
            "status": "SUCCESS",
            "characters": len(ocr_text),
            "error": ""
        })

        print(f"Saved: {output_file.name}", flush=True)

    except Exception as e:
        failed += 1

        results.append({
            "image_file": image_path.name,
            "status": "FAILED",
            "characters": 0,
            "error": str(e)
        })

        print(f"Failed: {image_path.name} - {e}", flush=True)

    # Save progress after every receipt
    pd.DataFrame(results).to_csv(CSV_FILE, index=False)

print("\n========== OCR RECOVERY SUMMARY ==========")
print(f"Successful or skipped: {successful}")
print(f"Failed: {failed}")
print(f"OCR text folder: {OUTPUT_FOLDER}")
print("==========================================")
