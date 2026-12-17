
import pandas as pd

from src.data_validator import (
    validate_merchant_name,
    validate_merchant_address,
    validate_receipt_date,
    validate_total_amount,
    validate_receipt,
)


def valid_receipt():
    return {
        "merchant_name": "ABC STORE SDN BHD",
        "merchant_address": "Kuala Lumpur, Malaysia",
        "receipt_date": "22/08/2017",
        "total_amount": 100.00,
        "tax_amount": 0.00,
        "confidence_status": "HIGH",
    }


def test_merchant_name_valid():
    assert validate_merchant_name("ABC STORE") is True


def test_merchant_name_missing():
    assert validate_merchant_name(None) is False


def test_merchant_address_valid():
    assert validate_merchant_address("Kuala Lumpur") is True


def test_merchant_address_missing():
    assert validate_merchant_address("") is False


def test_receipt_date_valid():
    assert validate_receipt_date("22/08/2017") is True


def test_receipt_date_invalid():
    assert validate_receipt_date("invalid-date") is False


def test_total_amount_valid():
    assert validate_total_amount(100.50) is True


def test_total_amount_zero_invalid():
    assert validate_total_amount(0) is False


def test_total_amount_negative_invalid():
    assert validate_total_amount(-10) is False


def test_complete_receipt_is_valid():
    result = validate_receipt(valid_receipt())

    assert result["validation_status"] == "VALID"


def test_missing_merchant_name_requires_review():
    receipt = valid_receipt()
    receipt["merchant_name"] = None

    result = validate_receipt(receipt)

    assert result["validation_status"] == "REVIEW"
    assert "Missing merchant name" in result["review_reason"]


def test_missing_address_requires_review():
    receipt = valid_receipt()
    receipt["merchant_address"] = None

    result = validate_receipt(receipt)

    assert result["validation_status"] == "REVIEW"


def test_missing_tax_requires_review():
    receipt = valid_receipt()
    receipt["tax_amount"] = None

    result = validate_receipt(receipt)

    assert result["validation_status"] == "REVIEW"
    assert "Missing tax amount" in result["review_reason"]


def test_invalid_date_is_invalid():
    receipt = valid_receipt()
    receipt["receipt_date"] = "not-a-date"

    result = validate_receipt(receipt)

    assert result["validation_status"] == "INVALID"


def test_invalid_total_is_invalid():
    receipt = valid_receipt()
    receipt["total_amount"] = -10

    result = validate_receipt(receipt)

    assert result["validation_status"] == "INVALID"


def test_negative_tax_is_invalid():
    receipt = valid_receipt()
    receipt["tax_amount"] = -5

    result = validate_receipt(receipt)

    assert result["validation_status"] == "INVALID"


def test_invalid_status_takes_priority_over_review():
    receipt = valid_receipt()
    receipt["merchant_name"] = None
    receipt["total_amount"] = -10

    result = validate_receipt(receipt)

    assert result["validation_status"] == "INVALID"
