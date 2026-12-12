
import sys
import json
from pathlib import Path

from src.ocr_engine import ReceiptOCR
from src.llm_extractor import extract_receipt_data


def process_receipt(image_path, output_path):

    image_path = Path(image_path)
    output_path = Path(output_path)

    try:
        print(f"Processing: {image_path.name}", flush=True)

        # Step 1: Initialize OCR independently
        ocr_engine = ReceiptOCR()

        # Step 2: Extract OCR text
        ocr_text = ocr_engine.extract_text(image_path)

        if not ocr_text or not ocr_text.strip():
            raise ValueError("No OCR text found")

        print("OCR completed successfully", flush=True)

        # Step 3: Gemini extraction
        result = extract_receipt_data(ocr_text)

        if not isinstance(result, dict):
            raise ValueError("Gemini returned invalid data")

        result["image_file"] = image_path.name
        result["status"] = "SUCCESS"
        result["error"] = ""

    except Exception as e:

        print(f"Processing failed: {e}", flush=True)
        

        result = {
            "image_file": image_path.name,
            "status": "FAILED",
            "error": str(e)
        }

    # Save result for the main pipeline
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, default=str)

    print("Worker finished", flush=True)
    return result


if __name__ == "__main__":

    if len(sys.argv) != 3:
        print("Usage: python -m src.receipt_worker IMAGE OUTPUT")
        sys.exit(1)

    process_receipt(sys.argv[1], sys.argv[2])
