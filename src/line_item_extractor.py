
import os
import json
import re

from dotenv import load_dotenv
from google import genai


load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env")

client = genai.Client(api_key=API_KEY)

MODEL_NAME = "gemini-2.5-flash"


def extract_line_items(ocr_text, receipt_total, currency="RM"):

    if not ocr_text or not str(ocr_text).strip():
        raise ValueError("OCR text is empty")

    prompt = f"""
You are an expert receipt line-item extraction system.

Extract only actual purchased products or services
from the receipt OCR text.

RECEIPT TOTAL: {receipt_total}
CURRENCY: {currency}

RULES:

1. Identify actual purchased items only.
2. Extract description, quantity, unit_price and item_amount.
3. Use the printed item amount, not an amount calculated
   from quantity and unit price.
4. Exclude subtotal, grand total, final total, GST, tax,
   discounts, deposits, cash paid, card payments and change.
5. Do not treat invoice numbers, dates, times, phone numbers
   or product codes as prices.
6. Do not treat payment amounts as purchased items.
7. If OCR separates item descriptions and prices across
   lines, use surrounding context carefully.
8. Never invent an item or amount.
9. If an item amount is unclear, set item_amount to null.
10. Set line_items_confident to true only when all item
    descriptions, quantities, unit prices and amounts are
    clearly identifiable.
11. If any required item information is missing or unclear,
    set line_items_confident to false.
12. If the receipt layout is unclear, return false.
13. Do not force the sum of items to equal the receipt total.
14. Explain uncertainty in uncertainty_reason.

Return valid JSON only.

EXPECTED FORMAT:

{{
  "line_items": [
    {{
      "description": "Product name",
      "quantity": 1,
      "unit_price": 5.50,
      "item_amount": 5.50
    }}
  ],
  "largest_item_amount": 5.50,
  "line_items_confident": true,
  "uncertainty_reason": null
}}

OCR TEXT:

{ocr_text}
"""

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response")

    result = response.text.strip()
    result = re.sub(r"^```(?:json)?\s*", "", result)
    result = re.sub(r"\s*```$", "", result)

    try:
        data = json.loads(result)
    except json.JSONDecodeError as exc:
        raise ValueError("Gemini returned invalid JSON") from exc

    if not isinstance(data, dict):
        raise ValueError("Invalid line-item response")

    items = data.get("line_items")

    if not isinstance(items, list):
        raise ValueError("Missing or invalid line_items")

    valid_amounts = []

    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Invalid line-item object")

        amount = item.get("item_amount")

        if amount is None:
            continue

        try:
            amount = float(amount)
        except (ValueError, TypeError):
            raise ValueError("Invalid item amount")

        if amount > 0:
            valid_amounts.append(round(amount, 2))

    largest = max(valid_amounts) if valid_amounts else None

    # Recalculate largest item instead of trusting Gemini.
    data["largest_item_amount"] = largest

    # Strict confidence validation.
    all_items_complete = (
        len(items) > 0
        and all(
            item.get("item_amount") is not None
            and item.get("quantity") is not None
            and item.get("unit_price") is not None
            and str(item.get("description") or "").strip()
            for item in items
        )
    )

    data["line_items_confident"] = (
        data.get("line_items_confident") is True
        and len(valid_amounts) > 0
        and all_items_complete
    )

    if not data["line_items_confident"] and not data.get("uncertainty_reason"):
        data["uncertainty_reason"] = (
            "One or more line items have missing amounts, "
            "quantities, unit prices, or descriptions."
        )

    return data
