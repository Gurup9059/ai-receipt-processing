
import json
from types import SimpleNamespace

import pytest

from src import llm_extractor


def mock_gemini_response(monkeypatch, response_text):
    """Mock Gemini so tests never make real API calls."""

    fake_client = SimpleNamespace(
        models=SimpleNamespace(
            generate_content=lambda **kwargs: SimpleNamespace(
                text=response_text
            )
        )
    )

    monkeypatch.setattr(llm_extractor, "client", fake_client)


def test_empty_ocr_text():
    with pytest.raises(ValueError, match="OCR text is empty"):
        llm_extractor.extract_receipt_data("")


def test_valid_json_response(monkeypatch):
    response = {
        "merchant_name": "ABC STORE",
        "merchant_address": "Kuala Lumpur",
        "receipt_date": "22/08/2017",
        "receipt_time": "15:01",
        "total_amount": 100.0,
        "tax_amount": 0.0,
        "currency": "RM"
    }

    mock_gemini_response(monkeypatch, json.dumps(response))

    result = llm_extractor.extract_receipt_data("ABC STORE receipt")

    assert result["merchant_name"] == "ABC STORE"
    assert result["total_amount"] == 100.0
    assert result["currency"] == "RM"


def test_missing_fields_are_filled_with_none(monkeypatch):
    mock_gemini_response(
        monkeypatch,
        '{"merchant_name": "ABC STORE"}'
    )

    result = llm_extractor.extract_receipt_data("Receipt text")

    assert result["merchant_name"] == "ABC STORE"
    assert result["merchant_address"] is None
    assert result["total_amount"] is None


def test_markdown_json_response(monkeypatch):
    response = """```json
    {"merchant_name": "ABC STORE"}
    ```"""

    mock_gemini_response(monkeypatch, response)

    result = llm_extractor.extract_receipt_data("Receipt text")

    assert result["merchant_name"] == "ABC STORE"


def test_invalid_json_response(monkeypatch):
    mock_gemini_response(monkeypatch, "This is not JSON")

    with pytest.raises(ValueError, match="invalid JSON"):
        llm_extractor.extract_receipt_data("Receipt text")


def test_empty_gemini_response(monkeypatch):
    mock_gemini_response(monkeypatch, "")

    with pytest.raises(ValueError, match="empty response"):
        llm_extractor.extract_receipt_data("Receipt text")


def test_json_array_response(monkeypatch):
    mock_gemini_response(monkeypatch, '["ABC STORE"]')

    with pytest.raises(ValueError, match="not a JSON object"):
        llm_extractor.extract_receipt_data("Receipt text")
