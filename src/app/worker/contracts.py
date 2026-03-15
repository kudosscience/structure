from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class JobEnvelope:
    tenant_id: str
    document_id: str
    stage: str
    attempt: int
    correlation_id: str
    created_at: datetime
    payload: dict[str, Any]


@dataclass
class ConvertJob:
    input_object_key: str
    file_type: str


@dataclass
class OcrJob:
    page_image_keys: list[str]


@dataclass
class ClassifyJob:
    text_object_keys: list[str]


@dataclass
class ExtractJob:
    text_object_keys: list[str]


@dataclass
class ValidateJob:
    extracted_json_key: str


@dataclass
class PersistJob:
    normalized_invoice_json: dict[str, Any]


@dataclass
class ReviewJob:
    extraction_run_id: str
    reason_codes: list[str]
