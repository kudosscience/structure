from __future__ import annotations

import json
from dataclasses import asdict

from app.providers.base import (
    ClassificationProvider,
    InvoiceExtractorProvider,
    LLMExtractorProvider,
    OcrProvider,
    QueueProvider,
    SignedUpload,
    StorageProvider,
)


class AwsStorageProvider(StorageProvider):
    def __init__(self, base_upload_host: str = "https://example-s3-upload.local"):
        self.base_upload_host = base_upload_host

    def get_signed_upload_url(self, tenant_id: str, document_id: str, filename: str) -> SignedUpload:
        object_key = f"{tenant_id}/raw/{document_id}/{filename}"
        upload_url = f"{self.base_upload_host}/{object_key}?signed=mock"
        return SignedUpload(upload_url=upload_url, object_key=object_key)


class AwsQueueProvider(QueueProvider):
    def enqueue(self, tenant_id: str, queue_name: str, payload: dict) -> None:
        _ = (tenant_id, queue_name, json.dumps(payload, sort_keys=True))
        return None


class AwsTextractOcrProvider(OcrProvider):
    def run_ocr(self, tenant_id: str, object_key: str) -> dict:
        return {"tenant_id": tenant_id, "object_key": object_key, "text": ""}


class AwsTextractInvoiceExtractorProvider(InvoiceExtractorProvider):
    def extract_invoice(self, tenant_id: str, object_key: str) -> dict:
        return {
            "tenant_id": tenant_id,
            "object_key": object_key,
            "fields": {},
            "line_items": [],
            "confidence": 0.0,
        }


class AwsBedrockLLMExtractorProvider(LLMExtractorProvider):
    def extract_with_schema(self, tenant_id: str, text_payload: dict) -> dict:
        return {
            "tenant_id": tenant_id,
            "schema_ok": True,
            "payload": text_payload,
            "fields": {},
            "line_items": [],
            "confidence": 0.0,
        }


class AwsClassifierProvider(ClassificationProvider):
    def classify(self, tenant_id: str, text_payload: dict) -> dict:
        return {"tenant_id": tenant_id, "document_type": "invoice", "confidence": 0.5}
