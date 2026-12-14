
import cv2
from pathlib import Path
from src.ocr_engine import ReceiptOCR

image_path = Path("data/test/images/receipt_070.jpg")
resized_path = Path("data/processed/receipt_070_resized.jpg")

print("STEP 1: Reading original image...", flush=True)

image = cv2.imread(str(image_path))

if image is None:
    raise ValueError("Could not read receipt image")

height, width = image.shape[:2]

print("Original size:", width, "x", height, flush=True)

max_dimension = 3000
scale = max_dimension / max(height, width)

new_width = int(width * scale)
new_height = int(height * scale)

resized_image = cv2.resize(
    image,
    (new_width, new_height),
    interpolation=cv2.INTER_AREA
)

resized_path.parent.mkdir(parents=True, exist_ok=True)
cv2.imwrite(str(resized_path), resized_image)

print("Resized image:", new_width, "x", new_height, flush=True)

print("STEP 2: Initializing OCR...", flush=True)

ocr = ReceiptOCR()

print("STEP 3: Running OCR...", flush=True)

text = ocr.extract_text(resized_path)

print("STEP 4: OCR completed successfully!", flush=True)
print(text, flush=True)
