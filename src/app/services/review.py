from __future__ import annotations

import json
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Document,
    Invoice,
    InvoiceLineItem,
    ReviewTask,
    ReviewTaskEvent,
    ValidationResult,
)
from app.schemas import InvoicePatch
from app.security import generate_id


def list_review_tasks(db: Session, tenant_id: str) -> list[ReviewTask]:
    return list(
        db.scalars(
            select(ReviewTask)
            .where(ReviewTask.tenant_id == tenant_id)
            .order_by(ReviewTask.updated_at.desc())
        ).all()
    )


def get_review_task(db: Session, tenant_id: str, review_task_id: str) -> ReviewTask:
    task = db.get(ReviewTask, review_task_id)
    if not task or task.tenant_id != tenant_id:
        raise ValueError("Review task not found")
    return task


def patch_invoice_from_review(db: Session, tenant_id: str, review_task: ReviewTask, payload: InvoicePatch, actor_user_id: str | None):
    invoice = db.scalar(select(Invoice).where(Invoice.document_id == review_task.document_id, Invoice.tenant_id == tenant_id))
    if not invoice:
        invoice = Invoice(
            id=generate_id("inv"),
            tenant_id=tenant_id,
            document_id=review_task.document_id,
        )
        db.add(invoice)

    for key, value in payload.model_dump(exclude={"line_items"}).items():
        if value is not None:
            setattr(invoice, key, value)

    db.flush()

    db.query(InvoiceLineItem).filter(
        InvoiceLineItem.invoice_id == invoice.id,
        InvoiceLineItem.tenant_id == tenant_id,
    ).delete(synchronize_session=False)

    for line in payload.line_items:
        db.add(
            InvoiceLineItem(
                id=generate_id("line"),
                tenant_id=tenant_id,
                invoice_id=invoice.id,
                line_number=line.line_number,
                description=line.description,
                quantity=line.quantity,
                unit_price=line.unit_price,
                amount=line.amount,
                tax_amount=line.tax_amount,
            )
        )

    db.add(
        ReviewTaskEvent(
            id=generate_id("evt"),
            tenant_id=tenant_id,
            review_task_id=review_task.id,
            event_type="invoice_patched",
            actor_user_id=actor_user_id,
            details_json=json.dumps(payload.model_dump(mode="json")),
        )
    )

    db.commit()


def apply_review_decision(db: Session, tenant_id: str, review_task: ReviewTask, action: str, actor_user_id: str | None):
    if action == "approve":
        review_task.status = "approved"
        doc = db.get(Document, review_task.document_id)
        if doc:
            doc.processing_status = "completed"
    elif action == "reject":
        review_task.status = "rejected"
        doc = db.get(Document, review_task.document_id)
        if doc:
            doc.processing_status = "rejected"
    else:
        raise ValueError("Invalid review action")

    db.add(
        ReviewTaskEvent(
            id=generate_id("evt"),
            tenant_id=tenant_id,
            review_task_id=review_task.id,
            event_type=f"review_{action}",
            actor_user_id=actor_user_id,
            details_json="{}",
        )
    )
    db.commit()


def list_validation_errors(db: Session, tenant_id: str, extraction_run_id: str) -> list[ValidationResult]:
    return list(
        db.scalars(
            select(ValidationResult).where(
                ValidationResult.tenant_id == tenant_id,
                ValidationResult.extraction_run_id == extraction_run_id,
            )
        ).all()
    )
