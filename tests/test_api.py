
import sys
from unittest.mock import MagicMock

# Mock the receipt worker to prevent PaddleOCR/Gemini imports.
mock_worker = MagicMock()
mock_worker.process_receipt = MagicMock()

sys.modules["src.receipt_worker"] = mock_worker

from fastapi.testclient import TestClient
from api import app

client = TestClient(app)


def test_home():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_get_receipts():
    response = client.get("/receipts")

    assert response.status_code == 200
    assert "total_receipts" in response.json()
    assert response.json()["total_receipts"] >= 1


def test_invalid_file():
    response = client.post(
        "/process-receipt",
        files={
            "file": ("test.txt", b"invalid", "text/plain")
        }
    )

    assert response.status_code == 400


def test_empty_file():
    response = client.post(
        "/process-receipt",
        files={
            "file": ("empty.jpg", b"", "image/jpeg")
        }
    )

    assert response.status_code == 400
