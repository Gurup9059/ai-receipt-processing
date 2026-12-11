
import cv2
from pathlib import Path
from paddleocr import PaddleOCR


class ReceiptOCR:

    def __init__(self):

        print("Initializing PaddleOCR...", flush=True)

        self.ocr = PaddleOCR(
            lang="en",
            ocr_version="PP-OCRv5",
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
            enable_mkldnn=True
        )

        print("PaddleOCR initialized successfully.", flush=True)

    def extract_text(self, image_path):

        image_path = Path(image_path)

        # Step 1: Check whether image exists
        if not image_path.exists():
            raise FileNotFoundError(
                f"Image not found: {image_path}"
            )

        # Step 2: Read image
        image = cv2.imread(str(image_path))

        if image is None:
            raise ValueError(
                f"Unable to read image: {image_path}"
            )

        height, width = image.shape[:2]

        print(
            f"Original image size: {width} x {height}",
            flush=True
        )

        # Step 3: Resize large images
        max_dimension = 1200

        if max(height, width) > max_dimension:

            scale = max_dimension / max(height, width)

            new_width = int(width * scale)
            new_height = int(height * scale)

            image = cv2.resize(
                image,
                (new_width, new_height),
                interpolation=cv2.INTER_AREA
            )

            print(
                f"Image resized to: {new_width} x {new_height}",
                flush=True
            )

        # Step 4: Run PaddleOCR
        print("Running PaddleOCR...", flush=True)

        results = self.ocr.predict(image)

        if not results:
            print("No OCR results found.", flush=True)
            return ""

        # Step 5: Extract recognized text
        extracted_text = []

        for result in results:

            result_data = result.json

            if callable(result_data):
                result_data = result_data()

            if isinstance(result_data, dict):

                # PaddleOCR result may contain a nested res dictionary
                recognition_data = result_data.get(
                    "res",
                    result_data
                )

                if isinstance(recognition_data, dict):

                    rec_texts = recognition_data.get(
                        "rec_texts",
                        []
                    )

                    if rec_texts:
                        extracted_text.extend(
                            str(text)
                            for text in rec_texts
                            if text
                        )

        final_text = "\n".join(extracted_text)

        print(
            f"OCR extraction completed. Characters: {len(final_text)}",
            flush=True
        )

        return final_text


# ==========================================
# TEST OCR ENGINE
# ==========================================

if __name__ == "__main__":

    image_path = Path("data/test/images/receipt_048.jpg")

    ocr_engine = ReceiptOCR()

    text = ocr_engine.extract_text(image_path)

    print("\n========== OCR RESULT ==========\n")
    print(text)
    print("\n================================")
