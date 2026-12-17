
import json
import time
import pandas as pd

from pathlib import Path

from src.holdout_vision_worker import process_receipt


INPUT_FOLDER = Path("data/splits/holdout_images")

OUTPUT_FOLDER = Path(
    "data/splits/vision_holdout_results"
)

RESULTS_FILE = Path(
    "data/splits/vision_holdout_results.csv"
)


def main():

    OUTPUT_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    images = sorted(
        INPUT_FOLDER.glob("*.jpg")
    )

    if len(images) != 60:
        raise ValueError(
            f"Expected 60 holdout images, found {len(images)}"
        )

    results = []

    print(
        f"Total holdout images: {len(images)}",
        flush=True
    )

    start_time = time.perf_counter()

    for index, image_path in enumerate(images, start=1):

        print(
            f"\n[{index}/{len(images)}] {image_path.name}",
            flush=True
        )

        output_path = (
            OUTPUT_FOLDER /
            f"{image_path.stem}_result.json"
        )

        # Reuse successful existing results if available
        if output_path.exists():

            try:
                existing = json.loads(
                    output_path.read_text(
                        encoding="utf-8"
                    )
                )

                if existing.get("status") == "SUCCESS":
                    results.append(existing)
                    print("Already processed successfully", flush=True)
                    continue

            except Exception:
                pass

        result = process_receipt(
            image_path,
            output_path
        )

        results.append(result)

        pd.DataFrame(results).to_csv(
            RESULTS_FILE,
            index=False
        )

    final_df = pd.DataFrame(results)

    final_df.to_csv(
        RESULTS_FILE,
        index=False
    )

    successful = (
        final_df["status"] == "SUCCESS"
    ).sum()

    failed = len(final_df) - successful

    print("\n========== VISION PIPELINE SUMMARY ==========")
    print(f"Total holdout images: {len(images)}")
    print(f"Recorded: {len(final_df)}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    print(
        f"Total elapsed seconds: "
        f"{round(time.perf_counter() - start_time, 2)}"
    )
    print(f"Results saved: {RESULTS_FILE}")
    print("=============================================")


if __name__ == "__main__":
    main()
