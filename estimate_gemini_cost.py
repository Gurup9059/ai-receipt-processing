
import json
from pathlib import Path

# Gemini 2.5 Flash standard paid-tier pricing
INPUT_PRICE_PER_MILLION = 0.30
OUTPUT_PRICE_PER_MILLION = 2.50

RESULTS_FOLDER = Path("data/processed/worker_results")
EXPECTED_RECEIPTS = 200


def main():

    files = list(RESULTS_FOLDER.glob("*.json"))

    tracked = []
    missing = 0

    for file_path in files:
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        if (
            "prompt_token_count" not in data
            or "candidates_token_count" not in data
        ):
            missing += 1
            continue

        input_tokens = data["prompt_token_count"]
        output_tokens = data["candidates_token_count"]

        input_cost = (
            input_tokens * INPUT_PRICE_PER_MILLION / 1_000_000
        )

        output_cost = (
            output_tokens * OUTPUT_PRICE_PER_MILLION / 1_000_000
        )

        tracked.append({
            "file": file_path.name,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": data.get("total_token_count", 0),
            "cost": input_cost + output_cost,
            "processing_time": data.get(
                "processing_time_seconds", 0
            )
        })

    print("\n========== GEMINI COST REPORT ==========")

    print(f"JSON files found: {len(files)}")
    print(f"Receipts with token data: {len(tracked)}")
    print(f"Receipts without token data: {missing}")

    if not tracked:
        print("No token usage data available.")
        return

    total_input = sum(x["input_tokens"] for x in tracked)
    total_output = sum(x["output_tokens"] for x in tracked)
    total_cost = sum(x["cost"] for x in tracked)

    average_cost = total_cost / len(tracked)

    print(f"\nInput tokens: {total_input:,}")
    print(f"Output tokens: {total_output:,}")
    print(f"Total tokens: {total_input + total_output:,}")

    print(f"\nMeasured API cost: ${total_cost:.8f}")
    print(f"Average cost per tracked receipt: ${average_cost:.8f}")

    estimated_200_cost = average_cost * EXPECTED_RECEIPTS

    print(
        f"Estimated cost for {EXPECTED_RECEIPTS} receipts "
        f"at this average: ${estimated_200_cost:.6f}"
    )

    measured_times = [
        x["processing_time"]
        for x in tracked
        if x["processing_time"] > 0
    ]

    if measured_times:
        print(
            f"\nAverage measured processing time: "
            f"{sum(measured_times) / len(measured_times):.3f} seconds"
        )

    print("\nNote: Estimates use standard paid-tier pricing.")
    print("They exclude taxes and other possible charges.")
    print("========================================")


if __name__ == "__main__":
    main()
