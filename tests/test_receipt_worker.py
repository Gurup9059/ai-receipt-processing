
import json
from unittest.mock import MagicMock

from src import receipt_worker


def test_successful_receipt_processing(tmp_path, monkeypatch):

    mock_ocr = MagicMock()
    mock_ocr.extract_text.return_value = "ABC STORE TOTAL RM100"

    monkeypatch.setattr(
        receipt_worker,
        "ReceiptOCR",
        lambda: mock_ocr
    )

    monkeypatch.setattr(
        receipt_worker,
        "extract_receipt_data",
        lambda text: {
            "merchant_name": "ABC STORE",
            "total_amount": 100.0
        }
    )

    # Mock Gemini token usage
    monkeypatch.setattr(
        receipt_worker,
        "reset_last_usage_data",
        lambda: None
    )

    monkeypatch.setattr(
        receipt_worker,
        "get_last_usage_data",
        lambda: {
            "prompt_token_count": 100,
            "candidates_token_count": 20,
            "total_token_count": 120
        }
    )

    image_path = tmp_path / "receipt.jpg"
    image_path.write_bytes(b"fake image")

    output_path = tmp_path / "results" / "receipt.json"

    result = receipt_worker.process_receipt(
        image_path,
        output_path
    )

    # Check successful processing
    assert result["status"] == "SUCCESS"
    assert result["merchant_name"] == "ABC STORE"
    assert result["image_file"] == "receipt.jpg"

    # Check processing time
    assert result["processing_time_seconds"] >= 0

    # Check token usage
    assert result["prompt_token_count"] == 100
    assert result["candidates_token_count"] == 20
    assert result["total_token_count"] == 120

    # Check saved JSON
    assert output_path.exists()

    saved_result = json.loads(
        output_path.read_text(encoding="utf-8")
    )

    assert saved_result["status"] == "SUCCESS"
    assert saved_result["processing_time_seconds"] >= 0
    assert saved_result["prompt_token_count"] == 100
    assert saved_result["candidates_token_count"] == 20
    assert saved_result["total_token_count"] == 120


def test_failed_receipt_processing(tmp_path, monkeypatch):

    mock_ocr = MagicMock()
    mock_ocr.extract_text.side_effect = ValueError(
        "OCR processing failed"
    )

    monkeypatch.setattr(
        receipt_worker,
        "ReceiptOCR",
        lambda: mock_ocr
    )

    # Mock token usage for failed processing
    monkeypatch.setattr(
        receipt_worker,
        "reset_last_usage_data",
        lambda: None
    )

    monkeypatch.setattr(
        receipt_worker,
        "get_last_usage_data",
        lambda: {
            "prompt_token_count": 0,
            "candidates_token_count": 0,
            "total_token_count": 0
        }
    )

    image_path = tmp_path / "receipt.jpg"
    image_path.write_bytes(b"fake image")

    output_path = tmp_path / "results" / "receipt.json"

    result = receipt_worker.process_receipt(
        image_path,
        output_path
    )

    # Check failed processing
    assert result["status"] == "FAILED"
    assert result["error"] == "OCR processing failed"

    # Check processing time
    assert result["processing_time_seconds"] >= 0

    # Check token usage
    assert result["prompt_token_count"] == 0
    assert result["candidates_token_count"] == 0
    assert result["total_token_count"] == 0

    # Check saved JSON
    assert output_path.exists()

    saved_result = json.loads(
        output_path.read_text(encoding="utf-8")
    )

    assert saved_result["status"] == "FAILED"
    assert saved_result["processing_time_seconds"] >= 0
    assert saved_result["prompt_token_count"] == 0
    assert saved_result["candidates_token_count"] == 0
    assert saved_result["total_token_count"] == 0
