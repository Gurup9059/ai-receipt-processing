
import sys
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(monkeypatch):
    # Mock the receipt worker only while the API tests are running.
    mock_worker = MagicMock()
    mock_worker.process_receipt = MagicMock()

    monkeypatch.setitem(
        sys.modules,
        "src.receipt_worker",
        mock_worker
    )

    # Import API after installing the mock.
    import api

    return TestClient(api.app)


def test_home(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_get_receipts(client):
    response = client.get("/receipts")

    assert response.status_code == 200
    assert "total_receipts" in response.json()
    assert response.json()["total_receipts"] >= 1


def test_invalid_file(client):
    response = client.post(
        "/process-receipt",
        files={
            "file": ("test.txt", b"invalid", "text/plain")
        }
    )

    assert response.status_code == 400


def test_empty_file(client):
    response = client.post(
        "/process-receipt",
        files={
            "file": ("empty.jpg", b"", "image/jpeg")
        }
    )

    assert response.status_code == 400
