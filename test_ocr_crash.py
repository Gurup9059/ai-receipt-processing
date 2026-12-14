from pathlib import Path
from src.ocr_engine import ReceiptOCR

print("STEP 1: Initializing OCR...", flush=True)

ocr = ReceiptOCR()

print("STEP 2: Processing receipt_073.jpg...", flush=True)

text = ocr.extract_text(
    Path("data/test/images/receipt_073.jpg")
)

print("STEP 3: OCR completed successfully!", flush=True)
print(text, flush=True)