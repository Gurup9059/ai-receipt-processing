
import os
import json
import re
import mimetypes

from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types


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
# 3. VISION EXTRACTION
# ==========================================

def extract_receipt_from_image(image_path):

    global LAST_USAGE_DATA

    image_path = Path(image_path)

    if not image_path.exists():
        raise FileNotFoundError(
            f"Receipt image not found: {image_path}"
        )

    mime_type, _ = mimetypes.guess_type(str(image_path))

    if not mime_type or not mime_type.startswith("image/"):
        raise ValueError("Unsupported image format")

    image_bytes = image_path.read_bytes()

    if not image_bytes:
        raise ValueError("Receipt image is empty")

    prompt = """
You are an expert financial document and receipt
data extraction AI.

Examine the attached receipt image directly.
Do not use external information or invent missing values.

Extract these seven fields:

1. merchant_name
2. merchant_address
3. receipt_date
4. receipt_time
5. total_amount
6. tax_amount
7. currency

MERCHANT RULES:
- Identify the business that issued the receipt.
- Prefer the registered legal company name when clearly printed.
- Otherwise use the identifiable storefront or trading name.
- Do not select product names or advertisements.
- Preserve the printed spelling as closely as possible.
- Do not invent company names.

ADDRESS RULES:
- Extract the complete merchant address when available.
- Include street, building, area, postcode, city and state.
- Exclude telephone and GST registration numbers.
- Do not include unrelated branch or advertisement text.
- Preserve postcode digits exactly as printed.
- Do not guess unclear address characters.

DATE AND TIME RULES:
- Extract the transaction date, not an unrelated date.
- Extract time separately.
- Return dates as DD/MM/YYYY when unambiguous.
- Convert two-digit years only when the intended year is clear.
- Return null if the date cannot be determined reliably.

TOTAL AMOUNT RULES:
- Identify the final amount payable.
- Look for TOTAL, GRAND TOTAL, TOTAL DUE,
  AMOUNT PAID and TOTAL INCL. GST.
- Do not confuse subtotal or item prices with the final total.
- Do not calculate the total.
- Return null if unclear.

TAX RULES:
- Extract tax only when explicitly printed.
- Distinguish tax amounts from transaction totals.
- Never calculate tax using a percentage.
- Return null when tax is unavailable.

CURRENCY RULES:
- Extract explicit symbols, codes or labels such as RM,
  MYR, USD and SGD.
- If RM is printed, return RM.
- Do not guess currency from location.
- Return null if unidentifiable.

GENERAL RULES:
- Return numeric amounts without currency symbols.
- Do not invent missing information.
- Use null for genuinely missing fields.
- Examine the printed characters carefully.
- Do not silently correct unclear company names,
  postcodes, addresses or amounts.
- Return valid JSON only, without explanations.

EXPECTED JSON FORMAT:

{
    "merchant_name": null,
    "merchant_address": null,
    "receipt_date": null,
    "receipt_time": null,
    "total_amount": null,
    "tax_amount": null,
    "currency": null
}
"""

    reset_last_usage_data()

    image_part = types.Part.from_bytes(
        data=image_bytes,
        mime_type=mime_type
    )

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=[prompt, image_part]
    )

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

    response_text = response.text

    if not response_text:
        raise ValueError("Gemini Vision returned an empty response")

    response_text = response_text.strip()

    # Remove optional Markdown JSON fences
    response_text = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        response_text,
        flags=re.IGNORECASE
    ).strip()

    result = json.loads(response_text)

    if not isinstance(result, dict):
        raise ValueError("Gemini Vision returned invalid JSON")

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
        result.setdefault(field, None)

    return result
