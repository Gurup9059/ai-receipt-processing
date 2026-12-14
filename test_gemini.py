from pathlib import Path
from src.ocr_engine import ReceiptOCR
from src.llm_extractor import extract_receipt_data

receipt_files = [
    "receipt_083.jpg",
    "receipt_132.jpg",
    "receipt_191.jpg",
    "receipt_198.jpg"
]

ocr_engine = ReceiptOCR()

for filename in receipt_files:

    print("\n" + "=" * 60)
    print("RECEIPT:", filename)
    print("=" * 60)

    image_path = Path("data/test/images") / filename

    try:
        ocr_text = ocr_engine.extract_text(image_path)

        print("\nOCR TEXT:")
        print(ocr_text)

        print("\nGEMINI RESULT:")
        result = extract_receipt_data(ocr_text)

        for key, value in result.items():
            print(f"{key}: {value}")

    except Exception as e:
        print("Error:", e)