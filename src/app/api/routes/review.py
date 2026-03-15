import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import RequestContext, get_user_context
from app.models import Invoice, InvoiceLineItem, ReviewTask
from app.schemas import InvoicePatch, ReviewDecision, ReviewTaskDetail, ReviewTaskResponse
from app.services import review as review_service

router = APIRouter(prefix="/api/v1", tags=["review"])


@router.get("/review/tasks", response_model=list[ReviewTaskResponse])
def list_tasks(ctx: RequestContext = Depends(get_user_context), db: Session = Depends(get_db)):
    tasks = review_service.list_review_tasks(db, ctx.tenant_id)
    return [
        ReviewTaskResponse(
            review_task_id=t.id,
            document_id=t.document_id,
            status=t.status,
            reason_codes=json.loads(t.reason_codes),
            updated_at=t.updated_at,
        )
        for t in tasks
    ]


@router.get("/review/tasks/{review_task_id}", response_model=ReviewTaskDetail)
def get_task(review_task_id: str, ctx: RequestContext = Depends(get_user_context), db: Session = Depends(get_db)):
    try:
        task = review_service.get_review_task(db, ctx.tenant_id, review_task_id)
    except ValueError as ex:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ex)) from ex

    invoice = db.scalar(select(Invoice).where(Invoice.tenant_id == ctx.tenant_id, Invoice.document_id == task.document_id))
    if invoice:
        line_items = list(db.scalars(select(InvoiceLineItem).where(InvoiceLineItem.invoice_id == invoice.id)).all())
        invoice_payload = InvoicePatch(
            invoice_number=invoice.invoice_number,
            invoice_date=invoice.invoice_date,
            due_date=invoice.due_date,
            currency=invoice.currency,
            subtotal=invoice.subtotal,
            tax_total=invoice.tax_total,
            total=invoice.total,
            vendor_name=invoice.vendor_name,
            vendor_address=invoice.vendor_address,
            vendor_tax_id=invoice.vendor_tax_id,
            payment_terms=invoice.payment_terms,
            line_items=[
                {
                    "id": li.id,
                    "line_number": li.line_number,
                    "description": li.description,
                    "quantity": li.quantity,
                    "unit_price": li.unit_price,
                    "amount": li.amount,
                    "tax_amount": li.tax_amount,
                }
                for li in line_items
            ],
        )
    else:
        invoice_payload = InvoicePatch()

    validations = review_service.list_validation_errors(db, ctx.tenant_id, task.extraction_run_id)
    return ReviewTaskDetail(
        review_task_id=task.id,
        document_id=task.document_id,
        status=task.status,
        reason_codes=json.loads(task.reason_codes),
        invoice=invoice_payload,
        validation_errors=[
            {
                "rule_id": v.rule_id,
                "severity": v.severity,
                "message": v.message,
                "details": json.loads(v.details_json),
            }
            for v in validations
        ],
    )


@router.patch("/review/tasks/{review_task_id}/invoice")
def patch_invoice(
    review_task_id: str,
    payload: InvoicePatch,
    ctx: RequestContext = Depends(get_user_context),
    db: Session = Depends(get_db),
):
    try:
        task = review_service.get_review_task(db, ctx.tenant_id, review_task_id)
        review_service.patch_invoice_from_review(db, ctx.tenant_id, task, payload, ctx.user_id)
    except ValueError as ex:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ex)) from ex

    return {"status": "ok"}


@router.post("/review/tasks/{review_task_id}/decision")
def decision(
    review_task_id: str,
    payload: ReviewDecision,
    ctx: RequestContext = Depends(get_user_context),
    db: Session = Depends(get_db),
):
    try:
        task = review_service.get_review_task(db, ctx.tenant_id, review_task_id)
        review_service.apply_review_decision(db, ctx.tenant_id, task, payload.action, ctx.user_id)
    except ValueError as ex:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ex)) from ex
    return {"status": "ok", "action": payload.action}
