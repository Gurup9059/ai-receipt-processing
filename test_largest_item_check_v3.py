import re
from pathlib import Path

import pandas as pd


LABELS_FILE = Path("data/splits/tuning_labels.csv")
RESULTS_FILE = Path("data/splits/tuning_results.csv")
OCR_FOLDER = Path("data/processed/ocr_text")
OUTPUT_FILE = Path("data/splits/largest_item_check_results_v3.csv")

AMOUNT_PATTERN = re.compile(r"(?<!\d)-?\d{1,6}[.,]\d{2}(?!\d)")

EXCLUDED_LABELS = re.compile(
    r"\b(sub.?total|grand total|total|gst|tax|discount|"
    r"rounding|cash|change|visa|mastercard|payment|"
    r"savings|balance|deposit|refund|tender|"
    r"amount\s+paid|pay|due|credit|debit)\b",
    re.IGNORECASE
)

EXCLUDED_SECTIONS = re.compile(
    r"\b(gst summary|tax summary|taxable amount|"
    r"gst amount|tax amount|tax invoice summary)\b",
    re.IGNORECASE
)


def parse_amount(value):
    try:
        return float(value.replace(",", "."))
    except (ValueError, TypeError):
        return None


def find_item_amounts(ocr_text):
    lines = [line.strip() for line in ocr_text.splitlines()]
    candidates = []

    excluded_next_line = False
    in_tax_section = False

    quantity_units = re.compile(
        r"\b(nos|pcs|pc|qty|units?|items?)\b",
        re.IGNORECASE
    )

    payment_labels = re.compile(
    r"\b(received|payment|cas(?:h)?|change|tender|amount paid|"
        r"balance|refund|deposit|visa|mastercard)\b",
        re.IGNORECASE
    )

    for line in lines:
        if not line:
            continue

        if EXCLUDED_SECTIONS.search(line):
            in_tax_section = True
            excluded_next_line = True
            continue

        if in_tax_section:
            if re.search(
                r"\b(thank you|goods sold|cashier|cash|change)\b",
                line,
                re.IGNORECASE
            ):
                in_tax_section = False
            else:
                continue

        # Ignore quantity values such as 15.00 NOS.
        if quantity_units.search(line):
            excluded_next_line = False
            continue

        # Ignore payment amounts on the same line.
        if payment_labels.search(line):
            excluded_next_line = True
            continue

        # Ignore the amount immediately following an excluded label.
        if excluded_next_line:
            excluded_next_line = False
            if AMOUNT_PATTERN.search(line):
                continue

        if EXCLUDED_LABELS.search(line):
            excluded_next_line = True
            continue

        if re.search(
            r"\b(date|time|invoice|receipt|tel|telephone|fax|"
            r"phone|gst id|registration|member|cashier|counter)\b",
            line,
            re.IGNORECASE
        ):
            continue

        if re.search(r"\b\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\b", line):
            continue

        if re.search(r"\b\d{1,2}:\d{2}\b", line):
            continue

        for match in AMOUNT_PATTERN.findall(line):
            amount = parse_amount(match)

            if amount is not None and amount > 0:
                candidates.append({
                    "amount": amount,
                    "line_number": len(candidates) + 1,
                    "ocr_line": line
                })

    return candidates


def check_receipt(image_file, total_amount):
    receipt_id = Path(image_file).stem
    ocr_file = OCR_FOLDER / f"{receipt_id}.txt"

    result = {
        "image_file": image_file,
        "receipt_total": total_amount,
        "largest_detected_amount": None,
        "largest_amount_ocr_line": "",
        "comparison_result": "REVIEW",
        "reason": ""
    }

    if not ocr_file.exists():
        result["reason"] = "OCR file missing"
        return result

    try:
        total = float(total_amount)
    except (ValueError, TypeError):
        result["reason"] = "Invalid extracted total"
        return result

    candidates = find_item_amounts(
        ocr_file.read_text(encoding="utf-8")
    )

    if not candidates:
        result["reason"] = "No reliable item amounts detected"
        return result

    largest = max(candidates, key=lambda item: item["amount"])

    result["largest_detected_amount"] = largest["amount"]
    result["largest_amount_ocr_line"] = largest["ocr_line"]

    if total >= largest["amount"]:
        result["comparison_result"] = "PASS"
        result["reason"] = (
            "Total is not below the largest remaining OCR amount; "
            "this is a screening check, not proof of correctness"
        )
    else:
        result["comparison_result"] = "REVIEW"
        result["reason"] = (
            "Total is below a possible item amount; manual verification required"
        )

    return result


def main():
    labels = pd.read_csv(LABELS_FILE)
    results = pd.read_csv(RESULTS_FILE)

    merged = labels[["image_file"]].merge(
        results[["image_file", "total_amount", "status"]],
        on="image_file",
        how="left"
    )

    output = []

    for _, row in merged.iterrows():
        if row["status"] != "SUCCESS":
            continue

        output.append(
            check_receipt(row["image_file"], row["total_amount"])
        )

    df = pd.DataFrame(output)
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False)

    print("\n========== LARGEST AMOUNT CHECK V3 ==========")
    print(f"Receipts checked: {len(df)}")
    print(f"PASS: {(df['comparison_result'] == 'PASS').sum()}")
    print(f"REVIEW: {(df['comparison_result'] == 'REVIEW').sum()}")
    print(f"Saved to: {OUTPUT_FILE}")

    print("\nSAMPLE RECEIPTS:")
    print(
        df[df["image_file"].isin([
            "receipt_001.jpg",
            "receipt_005.jpg",
            "receipt_008.jpg"
        ])].to_string(index=False)
    )


if __name__ == "__main__":
    main()
