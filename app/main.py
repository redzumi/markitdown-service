import tempfile
import os
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from markitdown import MarkItDown

app = FastAPI(
    title="MarkItDown API",
    version="1.0.0",
    description=(
        "REST API for converting documents to Markdown.\n\n"
        "Supported formats: **PDF, DOCX, PPTX, XLSX, XLS, HTML, CSV, "
        "JSON, XML, ZIP, images, audio** and any URLs.\n\n"
        "Use `/convert` to convert a file or a URL."
    ),
    contact={
        "name": "MarkItDown API",
        "url": "https://github.com/microsoft/markitdown",
    },
    license_info={
        "name": "MIT",
        "url": "https://opensource.org/licenses/MIT",
    },
)

md = MarkItDown()


class ConvertResponse(BaseModel):
    markdown: str = Field(..., description="Document content in Markdown format")
    source: str = Field(..., description="Source: filename or URL")


class HealthResponse(BaseModel):
    status: str = Field(..., examples=["ok"])


class ErrorResponse(BaseModel):
    detail: str


@app.get(
    "/health",
    response_model=HealthResponse,
    summary="Service health check",
    tags=["Utility"],
)
def health():
    """Returns `{"status": "ok"}` when the service is running normally."""
    return {"status": "ok"}


@app.post(
    "/convert",
    response_model=ConvertResponse,
    summary="Convert a document to Markdown",
    tags=["Conversion"],
    responses={
        200: {
            "description": "Successful conversion",
            "content": {
                "application/json": {
                    "example": {
                        "markdown": "# Title\n\nDocument content...",
                        "source": "document.pdf",
                    }
                }
            },
        },
        400: {"description": "Bad request", "model": ErrorResponse},
        422: {"description": "Validation error"},
        500: {"description": "Conversion error", "model": ErrorResponse},
    },
)
async def convert(
    file: Annotated[
        UploadFile | None,
        File(description="File to convert (PDF, DOCX, PPTX, XLSX, HTML, etc.)"),
    ] = None,
    url: Annotated[
        str | None,
        Form(
            description="URL of a page or document to convert",
            examples=["https://example.com"],
        ),
    ] = None,
):
    """
    Convert a document or web page to Markdown.

    Provide **one** of the following parameters:
    - `file` — uploaded file (multipart/form-data)
    - `url` — link to a page or document

    Returns an object with `markdown` (conversion result) and `source` (origin).
    """
    if file is None and url is None:
        raise HTTPException(status_code=400, detail="Provide either 'file' or 'url'")
    if file is not None and url is not None:
        raise HTTPException(status_code=400, detail="Provide only one of 'file' or 'url', not both")

    if url is not None:
        try:
            result = md.convert(url)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"URL conversion failed: {e}")
        return JSONResponse({"markdown": result.text_content, "source": url})

    suffix = Path(file.filename).suffix if file.filename else ""
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name

    try:
        result = md.convert(tmp_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File conversion failed: {e}")
    finally:
        os.unlink(tmp_path)

    return JSONResponse({"markdown": result.text_content, "source": file.filename})
