
from pathlib import Path
from src.ocr_engine import ReceiptOCR

image_path = Path("data/test/images/receipt_001.jpg")

ocr_engine = ReceiptOCR()

ocr_text = ocr_engine.extract_text(image_path)

print("\n========== OCR RAW TEXT ==========\n")
print(ocr_text)
print("\n==================================")
