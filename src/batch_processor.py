
from pathlib import Path
import pandas as pd

from src.receipt_processor import ReceiptProcessor


def process_all_receipts():

    image_dir = Path("data/test/images")
    output_dir = Path("data/processed")

    output_dir.mkdir(parents=True, exist_ok=True)

    processor = ReceiptProcessor()

    image_files = sorted(image_dir.glob("*.jpg"))

    results = []

    print("Total receipts found:", len(image_files))

    for index, image_path in enumerate(image_files, start=1):

        print(f"Processing {index}/{len(image_files)}: {image_path.name}")

        try:
            result = processor.process_receipt(str(image_path))

            fields = result["extracted_fields"]

            results.append({
                "image_file": image_path.name,
                "company": fields["company"],
                "address": fields["address"],
                "date": fields["date"],
                "total": fields["total"],
                "status": "success"
            })

        except Exception as error:

            print("Error:", error)

            results.append({
                "image_file": image_path.name,
                "company": None,
                "address": None,
                "date": None,
                "total": None,
                "status": "failed"
            })

    results_df = pd.DataFrame(results)

    output_path = output_dir / "ocr_results.csv"

    results_df.to_csv(output_path, index=False)

    print("\n========== BATCH PROCESSING SUMMARY ==========")

    print("Total receipts:", len(results_df))
    print("Successful:", (results_df["status"] == "success").sum())
    print("Failed:", (results_df["status"] == "failed").sum())

    print("Results saved to:", output_path)

    print("\nFirst five results:")
    print(results_df.head())


if __name__ == "__main__":
    process_all_receipts()
