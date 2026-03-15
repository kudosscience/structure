from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Device, Document, ExtractionRun, ReviewTask, ValidationResult
from app.providers.aws import AwsQueueProvider, AwsStorageProvider
from app.schemas import DocumentRegisterRequest
from app.security import generate_id

storage_provider = AwsStorageProvider()
queue_provider = AwsQueueProvider()


def register_document(db: Session, tenant_id: str, device_id: str, payload: DocumentRegisterRequest) -> Document:
    existing = db.scalar(
        select(Document).where(
            Document.tenant_id == tenant_id,
            Document.content_hash == payload.content_hash,
            Document.size_bytes == payload.size_bytes,
        )
    )
    if existing:
        return existing

    doc = Document(
        id=generate_id("doc"),
        tenant_id=tenant_id,
        device_id=device_id,
        source_path=payload.source_path,
        filename=payload.filename,
        mime_type=payload.mime_type,
        size_bytes=payload.size_bytes,
        content_hash=payload.content_hash,
        processing_status="registered",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def get_upload_contract(tenant_id: str, document_id: str, filename: str):
    return storage_provider.get_signed_upload_url(tenant_id, document_id, filename)


def finalize_upload(db: Session, tenant_id: str, document_id: str, object_key_raw: str) -> Document:
    doc = db.get(Document, document_id)
    if not doc or doc.tenant_id != tenant_id:
        raise ValueError("Document not found")

    doc.object_key_raw = object_key_raw
    doc.processing_status = "queued"

    queue_provider.enqueue(
        tenant_id,
        "ingest",
        {
            "tenant_id": tenant_id,
            "document_id": document_id,
            "stage": "intake",
            "correlation_id": generate_id("corr"),
            "created_at": datetime.utcnow().isoformat(),
        },
    )

    db.commit()
    db.refresh(doc)
    return doc


def create_mock_review_artifacts(db: Session, tenant_id: str, document_id: str) -> ReviewTask:
    extraction_run = ExtractionRun(
        id=generate_id("run"),
        tenant_id=tenant_id,
        document_id=document_id,
        provider_names='{"invoice":"textract","llm":"bedrock"}',
        stage_versions='{"pipeline":"v1"}',
        provider_request_ids='{}',
        timings='{}',
        raw_response_object_key=None,
        extracted_json_object_key=None,
        confidence_json_object_key=None,
    )
    db.add(extraction_run)

    validation = ValidationResult(
        id=generate_id("val"),
        tenant_id=tenant_id,
        extraction_run_id=extraction_run.id,
        rule_id="MATH_TOTAL",
        severity="warning",
        message="Subtotal + tax did not exactly match total",
        details_json='{"delta": 0.01}',
    )
    db.add(validation)

    review = ReviewTask(
        id=generate_id("rev"),
        tenant_id=tenant_id,
        document_id=document_id,
        extraction_run_id=extraction_run.id,
        status="open",
        reason_codes='["VALIDATION_WARNING"]',
    )
    db.add(review)

    doc = db.get(Document, document_id)
    if doc:
        doc.processing_status = "review_required"

    db.commit()
    db.refresh(review)
    return review
