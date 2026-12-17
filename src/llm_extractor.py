
import os
import json
import re
import pandas as pd

from pathlib import Path
from dotenv import load_dotenv
from google import genai


# ==========================================
# 1. LOAD GEMINI API
# ==========================================

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env file")

client = genai.Client(api_key=API_KEY)

MODEL_NAME = "gemini-2.5-flash"


# ==========================================
# 2. TOKEN USAGE STORAGE
# ==========================================

LAST_USAGE_DATA = {
    "prompt_token_count": 0,
    "candidates_token_count": 0,
    "total_token_count": 0
}


def reset_last_usage_data():
    global LAST_USAGE_DATA

    LAST_USAGE_DATA = {
        "prompt_token_count": 0,
        "candidates_token_count": 0,
        "total_token_count": 0
    }


def get_last_usage_data():
    return LAST_USAGE_DATA.copy()


# ==========================================
# 3. CONFIDENCE CALCULATION
# ==========================================

def calculate_confidence(data, ocr_text=None):

    reasons = []
    checks_passed = 0
    total_checks = 5

    def is_missing(value):
        if value is None:
            return True

        try:
            if pd.isna(value):
                return True
        except (TypeError, ValueError):
            pass

        return not str(value).strip()

    def normalize(value):
        return re.sub(r"[^a-z0-9]", "", str(value).lower())

    ocr = str(ocr_text or "").lower()
    normalized_ocr = normalize(ocr)

    # --------------------------------------
    # 1. MERCHANT NAME
    # --------------------------------------

    merchant = data.get("merchant_name")

    if is_missing(merchant):
        reasons.append("Missing merchant name")

    elif normalize(merchant) in normalized_ocr:
        checks_passed += 1

    else:
        reasons.append("Merchant name not found in OCR")

    # --------------------------------------
    # 2. MERCHANT ADDRESS
    # --------------------------------------

    address = data.get("merchant_address")

    if is_missing(address):
        reasons.append("Missing merchant address")

    else:
        address_tokens = [
            normalize(token)
            for token in re.findall(
                r"[A-Za-z0-9]+",
                str(address)
            )
            if len(token) >= 3
        ]

        ignored_tokens = {
            "jalan", "jln", "road", "street",
            "taman", "bandar", "selangor",
            "johor", "perak", "kedah",
            "malaysia"
        }

        address_tokens = [
            token for token in address_tokens
            if token not in ignored_tokens
        ]

        unique_tokens = set(address_tokens)

        matched_tokens = sum(
            1 for token in unique_tokens
            if token in normalized_ocr
        )

        required_matches = min(2, len(unique_tokens))

        if (
            unique_tokens
            and matched_tokens >= required_matches
        ):
            checks_passed += 1

        else:
            reasons.append(
                "Address has insufficient matching OCR evidence"
            )

    # --------------------------------------
    # 3. RECEIPT DATE
    # --------------------------------------

    receipt_date = data.get("receipt_date")

    if is_missing(receipt_date):
        reasons.append("Missing receipt date")

    else:
        try:
            parsed_date = pd.to_datetime(
                str(receipt_date).strip(),
                format="mixed",
                dayfirst=True
            )

            date_digits = parsed_date.strftime("%d%m%Y")

            date_pattern = (
                r"(?<!\d)"
                + date_digits[0:2]
                + r"[\s./:\-]*"
                + date_digits[2:4]
                + r"[\s./:\-]*"
                + date_digits[4:]
                + r"(?!\d)"
            )

            short_date_pattern = (
                r"(?<!\d)"
                + parsed_date.strftime("%d")
                + r"[\s./:\-]*"
                + parsed_date.strftime("%m")
                + r"[\s./:\-]*"
                + parsed_date.strftime("%y")
                + r"(?!\d)"
            )

            if (
                re.search(date_pattern, ocr)
                or re.search(short_date_pattern, ocr)
            ):
                checks_passed += 1

            else:
                reasons.append("Receipt date not found in OCR")

        except (ValueError, TypeError):
            reasons.append("Invalid receipt date")

    # --------------------------------------
    # 4. TOTAL AMOUNT EVIDENCE
    # --------------------------------------

    total_amount = data.get("total_amount")
    total_valid = False
    amount = None

    try:
        amount = float(total_amount)

        if pd.notna(amount) and 0 < amount < float("inf"):
            total_valid = True

    except (ValueError, TypeError):
        pass

    if not total_valid:
        reasons.append("Missing or invalid total amount")


    else:
        expected_amount = round(amount, 2)


        total_label_pattern = (
            r"\bgrand\s*total\b"
            r"|\btotal\s*payable\b"
            r"|\btotal\s*incl(?:usive)?\b"
            r"|\btotal\s*sales\b"
            r"|\bamount\s*payable\b"
            r"|\bnet\s*(?:amt|amount|payable|total)\b"
            r"|\bdue\b"
            r"|\bntotal\b"
            r"|\btota\s*i\b"
            r"|\btotal\b"
        )

        evidence_found = False
        ocr_lines = ocr.splitlines()

        for index, line in enumerate(ocr_lines):
            if not re.search(total_label_pattern, line, re.IGNORECASE):
                continue

            start = max(0, index - 2)
            end = min(len(ocr_lines), index + 4)
            nearby_text = " ".join(ocr_lines[start:end])

            # Exclude payment/change amounts from total evidence.
            nearby_lines = [
                text for text in ocr_lines[start:end]
                if not re.search(
                    r"\b(?:cash|change|received|credit|card\s*paid)\b",
                    text,
                    re.IGNORECASE
                )
            ]

            nearby_text = " ".join(nearby_lines)

            amount_matches = re.findall(
                r"(?<!\d)(?:rm\s*)?(\d{1,6}(?:[.,:]\d{1,2})?)(?!\d)",
                nearby_text,
                re.IGNORECASE
            )

            for found_amount in amount_matches:
                try:
                    normalized_amount = float(
                        found_amount.replace(",", ".").replace(":", ".")
                    )

                    if abs(normalized_amount - expected_amount) <= 0.01:
                        evidence_found = True
                        break

                except ValueError:
                    continue

            # Also recognize Total Sales + Rounding Adjustment.
            if not evidence_found and re.search(
                r"\btotal\s*sales\b",
                line,
                re.IGNORECASE
            ):
                rounding_lines = ocr_lines[index:min(len(ocr_lines), index + 5)]
                rounding_text = " ".join(rounding_lines)

                sales_match = re.search(
                    r"total\s*sales.*?(\d{1,6}[.,]\d{2})",
                    rounding_text,
                    re.IGNORECASE
                )

                adjustment_match = re.search(
                    r"rounding\s*adjust\w*.*?(-?\d{1,2}[.,]\d{2})",
                    rounding_text,
                    re.IGNORECASE
                )

                if sales_match and adjustment_match:
                    sales = float(sales_match.group(1).replace(",", "."))
                    adjustment = float(adjustment_match.group(1).replace(",", "."))

                    if abs(sales + adjustment - expected_amount) <= 0.01:
                        evidence_found = True

            if evidence_found:
                break

        if evidence_found:
            checks_passed += 1
        else:
            reasons.append(
                "Total lacks clear labelled OCR evidence"
            )



    # --------------------------------------
    # 5. CURRENCY
    # --------------------------------------

    currency = data.get("currency")

    if is_missing(currency):
        reasons.append("Missing currency")

    else:
        currency_map = {
            "RM": ["rm", "myr"],
            "MYR": ["rm", "myr"],
            "USD": ["usd"],
            "SGD": ["sgd", "s$"]
        }

        currency_key = str(currency).strip().upper()

        evidence_terms = currency_map.get(
            currency_key,
            [currency_key.lower()]
        )

        if any(term in ocr for term in evidence_terms):
            checks_passed += 1

        else:
            reasons.append("Currency not supported by OCR")

    # --------------------------------------
    # FINAL CONFIDENCE RESULT
    # --------------------------------------

    return {
        "confidence_status": (
            "HIGH" if checks_passed == total_checks else "LOW"
        ),
        "confidence_reason": "; ".join(reasons),
        "confidence_checks_passed": checks_passed,
        "confidence_checks_total": total_checks
    }


# ==========================================
# 4. GEMINI RECEIPT EXTRACTION
# ==========================================

def extract_receipt_data(ocr_text):

    global LAST_USAGE_DATA

    if not ocr_text or not str(ocr_text).strip():
        raise ValueError("OCR text is empty")

    prompt = f"""
You are an expert financial document and receipt
data extraction AI.

Extract accurate information from the OCR text.

FIELDS:
1. merchant_name
2. merchant_address
3. receipt_date
4. receipt_time
5. total_amount
6. tax_amount
7. currency

MERCHANT EXTRACTION RULES:

- Identify the merchant that issued the receipt, not a product,
  item, customer, or unrelated business mentioned in the text.
- Prioritize the registered company or legal business name
  when it is explicitly printed on the receipt.
- Look especially at the first 10 non-empty OCR lines.
- Company names may contain legal suffixes such as:
  SDN BHD, SDN. BHD., BHD, S/B, PTE LTD or LTD.
- If both a registered company name and a storefront,
  restaurant, or trading brand are printed, prefer the
  registered company name when clearly identifiable.
- For example, if the receipt contains:
  UNIHAKKA INTERNATIONAL SDN BHD
  ...
  BAR WANG RICE@PERMAS JAYA
  return UNIHAKKA INTERNATIONAL SDN BHD.
- Do not select item names, product descriptions,
  slogans, advertisements, social media references,
  or promotional text as the merchant name.
- Do not select a company name appearing only in an
  unrelated footer or advertisement.
- Do not remove meaningful words or legal suffixes
  from the selected company name.
- Do not include company registration numbers.
- Preserve the printed spelling as closely as possible.
- If the legal company name cannot be identified,
  use the clearly identifiable trading or storefront name.
- Never invent a company name.

ADDRESS RULES:

- Look immediately below or near the merchant name.
- Extract the complete merchant address when available.
- Include street, building, area, postcode, city and state
  when they are part of the printed merchant address.
- Do not include telephone numbers, GST registration
  numbers, invoice numbers or unrelated business addresses.
- Do not include shopping mall or branch names as part
  of the address unless they are explicitly part of it.
- Preserve postcode digits exactly as shown in the OCR text.
- Do not silently change digits or letters to make an
  address appear geographically correct.
- If the address is incomplete or unclear, extract only
  the identifiable address text. Use null if unavailable.

DATE AND TIME RULES:

- Extract the receipt transaction date, not the due date,
  delivery date or unrelated date.
- Extract time separately when available.
- Date and time may appear on the same line.
- Do not confuse invoice numbers with dates.
- Return dates in DD/MM/YYYY format when the date is
  unambiguous.
- Convert two-digit years only when the intended year
  is clear from the receipt.
- Correct obvious OCR punctuation errors in a date only
  when the date structure is unambiguous.
- Never guess an unclear day, month or year. Return null
  if the transaction date cannot be determined reliably.

TOTAL AMOUNT RULES:

- Identify the final amount payable by the customer.
- Look for TOTAL, GRAND TOTAL, TOTAL DUE,
  AMOUNT PAID, TOTAL INCL. GST and similar labels.
- "Total Incl. GST" means the final total already
  includes GST. It is NOT the tax amount.
- Do not select subtotal, item prices or GST amounts.
- Do not calculate the total yourself.
- If the final total is unclear, return null.

TAX AMOUNT RULES:

- Extract tax only when explicitly printed.
- Look for GST Summary, Tax, GST Amount,
  SST or similar tax sections.
- In GST tables, distinguish Amount and Tax columns.
- Extract the value from the Tax column.
- Multiple GST rates may appear.
- Add separate tax amounts only when clearly
  printed for the same transaction.
- A zero tax amount is valid when explicitly printed.
- Never use the final total as the tax amount.
- Never calculate tax using a percentage.
- If tax is not explicitly available, return null.

CURRENCY RULES:

- Extract currency from explicit symbols, codes,
  or labels such as RM, MYR, USD and SGD.
- If RM is printed, return RM.
- Do not guess currency based on merchant location.
- Return null if currency is not identifiable.

OCR ACCURACY RULES:

- OCR text may contain character recognition errors.
- Pay special attention to confusing characters such as
  O and 0, I and 1, S and 5, B and 8, and G and 6.
- Use surrounding OCR text to interpret a value only
  when the intended reading is strongly supported.
- Do not invent or silently replace company names,
  postcode digits, addresses or amounts.
- Preserve the original OCR meaning when uncertain.
- Return null rather than guessing an uncertain value.

OCR TEXT:
{ocr_text}

EXPECTED JSON FORMAT:

{{
    "merchant_name": null,
    "merchant_address": null,
    "receipt_date": null,
    "receipt_time": null,
    "total_amount": null,
    "tax_amount": null,
    "currency": null
}}
"""

    # --------------------------------------
    # CALL GEMINI API
    # --------------------------------------

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    # --------------------------------------
    # CAPTURE TOKEN USAGE
    # --------------------------------------

    usage = getattr(response, "usage_metadata", None)

    LAST_USAGE_DATA = {
        "prompt_token_count": getattr(
            usage, "prompt_token_count", 0
        ) or 0,

        "candidates_token_count": getattr(
            usage, "candidates_token_count", 0
        ) or 0,

        "total_token_count": getattr(
            usage, "total_token_count", 0
        ) or 0
    }

    print("Gemini token usage:", LAST_USAGE_DATA)

    # --------------------------------------
    # VALIDATE GEMINI RESPONSE
    # --------------------------------------

    if not response.text:
        raise ValueError("Gemini returned an empty response")

    result = response.text.strip()

    result = re.sub(r"^```(?:json)?\s*", "", result)
    result = re.sub(r"\s*```$", "", result)

    try:
        extracted_data = json.loads(result)

    except json.JSONDecodeError as e:
        raise ValueError(
            f"Gemini returned invalid JSON: {result}"
        ) from e

    if not isinstance(extracted_data, dict):
        raise ValueError("Gemini response is not a JSON object")

    required_fields = [
        "merchant_name",
        "merchant_address",
        "receipt_date",
        "receipt_time",
        "total_amount",
        "tax_amount",
        "currency"
    ]

    for field in required_fields:
        extracted_data.setdefault(field, None)

    extracted_data = {
        field: extracted_data.get(field)
        for field in required_fields
    }

    # --------------------------------------
    # CALCULATE CONFIDENCE
    # --------------------------------------

    confidence_data = calculate_confidence(
        extracted_data,
        ocr_text
    )

    extracted_data.update(confidence_data)

    print(
        "Confidence:",
        extracted_data["confidence_status"],
        extracted_data["confidence_reason"]
    )

    return extracted_data


# ==========================================
# 5. PROCESS OLD OCR CSV RESULTS
# ==========================================

def process_ocr_results(input_csv, output_csv):

    df = pd.read_csv(input_csv)

    print("Available columns:", df.columns.tolist())

    results = []

    for index, row in df.iterrows():

        print(f"\nProcessing receipt {index + 1}...")

        ocr_text = f"""
Company: {row.get('company')}
Address: {row.get('address')}
Date: {row.get('date')}
Total: {row.get('total')}
Status: {row.get('status')}
"""

        try:
            reset_last_usage_data()

            extracted = extract_receipt_data(ocr_text)

            extracted.update(get_last_usage_data())

            extracted["image_file"] = row["image_file"]
            extracted["status"] = "SUCCESS"
            extracted["error"] = ""

            results.append(extracted)

            print("Extraction successful")

        except Exception as e:

            print("Extraction failed:", e)

            failed_result = {
                "image_file": row["image_file"],
                "status": "FAILED",
                "error": str(e)
            }

            failed_result.update(get_last_usage_data())

            results.append(failed_result)

    output_df = pd.DataFrame(results)

    Path(output_csv).parent.mkdir(
        parents=True,
        exist_ok=True
    )

    output_df.to_csv(output_csv, index=False)

    print("\nExtraction completed!")
    print("Total receipts:", len(output_df))
    print("Saved to:", output_csv)


# ==========================================
# 6. MAIN EXECUTION
# ==========================================

if __name__ == "__main__":

    process_ocr_results(
        input_csv="data/processed/ocr_results.csv",
        output_csv="data/processed/gemini_extracted_results.csv"
    )
