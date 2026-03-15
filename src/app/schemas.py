from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class TenantCreate(BaseModel):
    tenant_name: str = Field(min_length=2, max_length=200)
    admin_email: str = Field(min_length=5, max_length=320)


class TenantResponse(BaseModel):
    tenant_id: str
    tenant_name: str
    admin_user_id: str


class AwsConnectionUpsert(BaseModel):
    role_arn: str
    external_id: str
    region: str
    s3_bucket: str
    queue_ingest_url: str
    queue_ingest_dlq_url: str


class EnrollmentTokenResponse(BaseModel):
    token: str
    expires_at: datetime


class DeviceEnrollRequest(BaseModel):
    enrollment_token: str
    display_name: str


class DeviceEnrollResponse(BaseModel):
    device_id: str
    device_token: str
    tenant_id: str


class DeviceHeartbeatRequest(BaseModel):
    status: str = "online"


class DeviceResponse(BaseModel):
    device_id: str
    display_name: str
    status: str
    last_seen_at: datetime
    revoked_at: Optional[datetime] = None


class DocumentRegisterRequest(BaseModel):
    source_path: str
    filename: str
    mime_type: str
    size_bytes: int
    content_hash: str


class DocumentRegisterResponse(BaseModel):
    document_id: str
    processing_status: str


class UploadUrlResponse(BaseModel):
    upload_url: str
    object_key: str


class FinalizeUploadRequest(BaseModel):
    object_key_raw: str


class DocumentStatusResponse(BaseModel):
    document_id: str
    processing_status: str


class LineItemPatch(BaseModel):
    id: Optional[str] = None
    line_number: int
    description: Optional[str] = None
    quantity: Optional[float] = None
    unit_price: Optional[float] = None
    amount: Optional[float] = None
    tax_amount: Optional[float] = None


class InvoicePatch(BaseModel):
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    due_date: Optional[str] = None
    currency: Optional[str] = None
    subtotal: Optional[float] = None
    tax_total: Optional[float] = None
    total: Optional[float] = None
    vendor_name: Optional[str] = None
    vendor_address: Optional[str] = None
    vendor_tax_id: Optional[str] = None
    payment_terms: Optional[str] = None
    line_items: list[LineItemPatch] = Field(default_factory=list)


class ReviewTaskResponse(BaseModel):
    review_task_id: str
    document_id: str
    status: str
    reason_codes: list[str]
    updated_at: datetime


class ReviewTaskDetail(BaseModel):
    review_task_id: str
    document_id: str
    status: str
    reason_codes: list[str]
    invoice: InvoicePatch
    validation_errors: list[dict]


class ReviewDecision(BaseModel):
    action: str = Field(pattern="^(approve|reject)$")


class InvoiceLineItemRead(BaseModel):
    id: str
    line_number: int
    description: Optional[str] = None
    quantity: Optional[float] = None
    unit_price: Optional[float] = None
    amount: Optional[float] = None
    tax_amount: Optional[float] = None


class InvoiceRead(BaseModel):
    id: str
    document_id: str
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    due_date: Optional[str] = None
    currency: Optional[str] = None
    subtotal: Optional[float] = None
    tax_total: Optional[float] = None
    total: Optional[float] = None
    vendor_name: Optional[str] = None
    vendor_address: Optional[str] = None
    vendor_tax_id: Optional[str] = None
    payment_terms: Optional[str] = None
    line_items: list[InvoiceLineItemRead]
