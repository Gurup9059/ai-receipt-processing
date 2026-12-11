
from src.ocr_engine import ReceiptOCR
from src.field_extractor import ReceiptFieldExtractor
import json


class ReceiptProcessor:

    def __init__(self):
        self.ocr = ReceiptOCR()
        self.extractor = ReceiptFieldExtractor()

    def process_receipt(self, image_path):

        # Step 1: Extract text using OCR
        ocr_text = self.ocr.extract_text(image_path)

        # Step 2: Extract structured fields
        receipt_data = self.extractor.extract_fields(ocr_text)

        # Step 3: Return complete result
        return {
            "image": image_path,
            "raw_text": ocr_text,
            "extracted_fields": receipt_data
        }


if __name__ == "__main__":

    processor = ReceiptProcessor()

    image_path = "data/test/images/receipt_001.jpg"

    result = processor.process_receipt(image_path)

    print("\n========== RECEIPT PROCESSING RESULT ==========\n")

    print(json.dumps(result, indent=4))

    print("\n================================================")
