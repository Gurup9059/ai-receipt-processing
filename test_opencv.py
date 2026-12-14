
import cv2
from pathlib import Path

image_path = Path("data/test/images/receipt_070.jpg")

print("STEP 1: Checking image...", flush=True)

if not image_path.exists():
    print("Image not found!")
    raise SystemExit(1)

print("STEP 2: Reading image with OpenCV...", flush=True)

image = cv2.imread(str(image_path))

print("STEP 3: OpenCV read completed.", flush=True)

if image is None:
    print("Could not read image.")
else:
    print("Image shape:", image.shape)
    print("OpenCV test passed!")
