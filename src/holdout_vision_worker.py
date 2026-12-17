
import sys
import json
import time
from pathlib import Path

from src.vision_extractor_frozen import (
    extract_receipt_from_image,
    get_last_usage_data,
    reset_last_usage_data
)


def process_receipt(image_path, output_path):

    image_path = Path(image_path)
    output_path = Path(output_path)

    start_time = time.perf_counter()

    reset_last_usage_data()

    try:
        print(
            f"Vision processing: {image_path.name}",
            flush=True
        )

        # Direct image-to-Gemini extraction
        result = extract_receipt_from_image(image_path)

        if not isinstance(result, dict):
            raise ValueError("Gemini Vision returned invalid data")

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

    # Save token usage
    result.update(get_last_usage_data())

    # Record processing time
    result["processing_time_seconds"] = round(
        time.perf_counter() - start_time,
        3
    )

    # Save result JSON
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            result,
            file,
            ensure_ascii=False,
            default=str,
            indent=4
        )

    print(
        f"Vision worker finished in "
        f"{result['processing_time_seconds']} seconds",
        flush=True
    )

    return result


if __name__ == "__main__":

    if len(sys.argv) != 3:
        print(
            "Usage: python -m src.vision_worker IMAGE OUTPUT"
        )
        sys.exit(1)

    process_receipt(
        sys.argv[1],
        sys.argv[2]
    )
