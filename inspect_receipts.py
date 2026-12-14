
from pathlib import Path
from src.ocr_engine import ReceiptOCR

receipt_files = ["receipt_198.jpg"]

ocr_engine = ReceiptOCR()

for filename in receipt_files:

    image_path = Path("data/test/images") / filename

    print("\n" + "=" * 60)
    print("RECEIPT:", filename)
    print("=" * 60)

    try:
        ocr_text = ocr_engine.extract_text(image_path)
        print(ocr_text)

    except Exception as e:
        print("Error:", e)
