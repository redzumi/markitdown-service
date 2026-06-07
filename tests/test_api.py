import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

FIXTURES = Path(__file__).parent / "fixtures"

client = TestClient(app)


# ---------------------------------------------------------------------------
# /health
# ---------------------------------------------------------------------------

def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# ---------------------------------------------------------------------------
# /convert — input validation
# ---------------------------------------------------------------------------

def test_convert_no_params_returns_400():
    response = client.post("/convert")
    assert response.status_code == 400
    assert "file" in response.json()["detail"] or "url" in response.json()["detail"]


def test_convert_both_params_returns_400():
    html_bytes = (FIXTURES / "sample.html").read_bytes()
    response = client.post(
        "/convert",
        data={"url": "https://example.com"},
        files={"file": ("sample.html", html_bytes, "text/html")},
    )
    assert response.status_code == 400


# ---------------------------------------------------------------------------
# /convert — file upload
# ---------------------------------------------------------------------------

def test_convert_html_file():
    html_bytes = (FIXTURES / "sample.html").read_bytes()
    response = client.post(
        "/convert",
        files={"file": ("sample.html", html_bytes, "text/html")},
    )
    assert response.status_code == 200
    body = response.json()
    assert "markdown" in body
    assert "source" in body
    assert body["source"] == "sample.html"
    assert "Hello, MarkItDown!" in body["markdown"]


def test_convert_txt_file():
    txt_bytes = (FIXTURES / "sample.txt").read_bytes()
    response = client.post(
        "/convert",
        files={"file": ("sample.txt", txt_bytes, "text/plain")},
    )
    assert response.status_code == 200
    body = response.json()
    assert "Hello, World!" in body["markdown"]


def test_convert_returns_source_filename():
    html_bytes = (FIXTURES / "sample.html").read_bytes()
    response = client.post(
        "/convert",
        files={"file": ("my_doc.html", html_bytes, "text/html")},
    )
    assert response.json()["source"] == "my_doc.html"


def test_convert_empty_file_does_not_crash():
    response = client.post(
        "/convert",
        files={"file": ("empty.txt", b"", "text/plain")},
    )
    # An empty file should return 200 or 500, but never 422
    assert response.status_code in (200, 500)


# ---------------------------------------------------------------------------
# /convert — URL (integration, requires network)
# ---------------------------------------------------------------------------

@pytest.mark.integration
def test_convert_url_example_com():
    response = client.post("/convert", data={"url": "https://example.com"})
    assert response.status_code == 200
    body = response.json()
    assert "markdown" in body
    assert body["source"] == "https://example.com"
    assert len(body["markdown"]) > 0


# ---------------------------------------------------------------------------
# OpenAPI / Swagger
# ---------------------------------------------------------------------------

def test_openapi_schema_available():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "MarkItDown API"
    assert "/convert" in schema["paths"]
    assert "/health" in schema["paths"]


def test_docs_available():
    response = client.get("/docs")
    assert response.status_code == 200
    assert "swagger" in response.text.lower()
