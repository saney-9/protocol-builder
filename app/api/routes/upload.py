"""Upload & Parse API routes — extract protocol fields from documents."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from loguru import logger
from pydantic import BaseModel
from typing import Optional

from app.api.routes.auth import get_current_user
from app.services.document_parser import (
    extract_text,
    split_sections,
    extract_fields_regex,
    extract_fields_llm,
)

router = APIRouter(prefix="/upload", tags=["Upload & Parse"])


class URLParseRequest(BaseModel):
    url: str
    use_ai: bool = False
    api_key: Optional[str] = None
    model: str = "gpt-4o-mini"


@router.post("/file")
def parse_uploaded_file(
    file: UploadFile = File(...),
    use_ai: bool = Form(False),
    api_key: Optional[str] = Form(None),
    model: str = Form("gpt-4o-mini"),
    user: dict = Depends(get_current_user),
):
    """Parse an uploaded PDF/DOCX file and return extracted protocol fields."""
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No file provided.")

    allowed = ("pdf", "docx", "doc")
    ext = file.filename.rsplit(".", 1)[-1].lower()
    if ext not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '.{ext}'. Allowed: {', '.join(allowed)}",
        )

    try:
        file_bytes = file.file.read()
        text = extract_text(file_bytes=file_bytes, filename=file.filename, url=None)
    except Exception as exc:
        logger.error(f"Text extraction failed: {exc}")
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    return _parse_text(text, use_ai, api_key, model)


@router.post("/url")
def parse_from_url(
    body: URLParseRequest,
    user: dict = Depends(get_current_user),
):
    """Fetch a URL, extract text, and return protocol fields."""
    try:
        text = extract_text(file_bytes=None, filename=None, url=body.url)
    except Exception as exc:
        logger.error(f"URL extraction failed: {exc}")
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    return _parse_text(text, body.use_ai, body.api_key, body.model)


def _parse_text(text: str, use_ai: bool, api_key: Optional[str], model: str) -> dict:
    """Run regex or LLM extraction on raw text."""
    if not text.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Could not extract any text from the provided input.",
        )

    sections = split_sections(text)

    if use_ai:
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="API key is required when AI parsing is enabled.",
            )
        try:
            data = extract_fields_llm(text, api_key, model)
        except Exception as exc:
            logger.error(f"LLM extraction failed: {exc}")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"LLM extraction failed: {exc}",
            )
    else:
        data = extract_fields_regex(text, sections)

    data["_raw_text_preview"] = text[:2000]
    return data
