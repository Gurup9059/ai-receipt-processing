import json
import statistics
from pathlib import Path

directories = {
    "Approach A (OCR + Gemini)": Path(
        "data/splits/holdout_worker_results"
    ),
    "Approach B (Vision)": Path(
        "data/splits/vision_holdout_results"
    ),
}

metrics = [
    "processing_time_seconds",
    "prompt_token_count",
    "candidates_token_count",
    "total_token_count",
]

for name, folder in directories.items():

    rows = []

    for file in folder.glob("*_result.json"):
        try:
            data = json.loads(
                file.read_text(encoding="utf-8")
            )

            if data.get("status") == "SUCCESS":
                rows.append(data)

        except Exception:
            continue

    print(f"\n========== {name} ==========")
    print("Successful receipts:", len(rows))

    for metric in metrics:

        values = [
            float(row[metric])
            for row in rows
            if row.get(metric) is not None
        ]

        average = (
            statistics.mean(values)
            if values else 0
        )

        print(f"Average {metric}: {average:.2f}")
