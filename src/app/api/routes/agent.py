from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import RequestContext, get_device_context
from app.models import Device, Document
from app.schemas import (
    DeviceEnrollRequest,
    DeviceEnrollResponse,
    DeviceHeartbeatRequest,
    DocumentRegisterRequest,
    DocumentRegisterResponse,
    DocumentStatusResponse,
    FinalizeUploadRequest,
    UploadUrlResponse,
)
from app.services import ingestion, onboarding

router = APIRouter(prefix="/api/v1", tags=["agent"])


@router.post("/devices/enroll", response_model=DeviceEnrollResponse)
def enroll_device(payload: DeviceEnrollRequest, db: Session = Depends(get_db)):
    try:
        device, secret = onboarding.enroll_device(db, payload.enrollment_token, payload.display_name)
    except ValueError as ex:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ex)) from ex

    return DeviceEnrollResponse(device_id=device.id, device_token=secret, tenant_id=device.tenant_id)


@router.post("/devices/heartbeat")
def heartbeat(
    payload: DeviceHeartbeatRequest,
    ctx: RequestContext = Depends(get_device_context),
    db: Session = Depends(get_db),
):
    device = db.get(Device, ctx.device_id)
    if not device:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")

    device.status = payload.status
    device.last_seen_at = datetime.now(timezone.utc)
    db.commit()
    return {"status": "ok"}


@router.post("/agent/documents", response_model=DocumentRegisterResponse)
def register_document(
    payload: DocumentRegisterRequest,
    ctx: RequestContext = Depends(get_device_context),
    db: Session = Depends(get_db),
):
    if not ctx.device_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid device context")
    doc = ingestion.register_document(db, ctx.tenant_id, ctx.device_id, payload)
    return DocumentRegisterResponse(document_id=doc.id, processing_status=doc.processing_status)


@router.post("/agent/documents/{document_id}/upload-url", response_model=UploadUrlResponse)
def request_upload_url(
    document_id: str,
    ctx: RequestContext = Depends(get_device_context),
    db: Session = Depends(get_db),
):
    doc = db.get(Document, document_id)
    if not doc or doc.tenant_id != ctx.tenant_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    signed = ingestion.get_upload_contract(ctx.tenant_id, document_id, doc.filename)
    return UploadUrlResponse(upload_url=signed.upload_url, object_key=signed.object_key)


@router.post("/agent/documents/{document_id}/finalize", response_model=DocumentStatusResponse)
def finalize_upload(
    document_id: str,
    payload: FinalizeUploadRequest,
    ctx: RequestContext = Depends(get_device_context),
    db: Session = Depends(get_db),
):
    try:
        doc = ingestion.finalize_upload(db, ctx.tenant_id, document_id, payload.object_key_raw)
    except ValueError as ex:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ex)) from ex

    ingestion.create_mock_review_artifacts(db, ctx.tenant_id, document_id)
    doc = db.get(Document, document_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found after finalize")
    return DocumentStatusResponse(document_id=doc.id, processing_status=doc.processing_status)


@router.get("/agent/documents/{document_id}/status", response_model=DocumentStatusResponse)
def document_status(
    document_id: str,
    ctx: RequestContext = Depends(get_device_context),
    db: Session = Depends(get_db),
):
    doc = db.get(Document, document_id)
    if not doc or doc.tenant_id != ctx.tenant_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    return DocumentStatusResponse(document_id=doc.id, processing_status=doc.processing_status)
