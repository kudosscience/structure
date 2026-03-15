from io import StringIO
import csv

from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import RequestContext, get_user_context
from app.models import Invoice, InvoiceLineItem
from app.schemas import InvoiceLineItemRead, InvoiceRead

router = APIRouter(prefix="/api/v1", tags=["invoices"])


@router.get("/invoices", response_model=list[InvoiceRead])
def list_invoices(ctx: RequestContext = Depends(get_user_context), db: Session = Depends(get_db)):
    invoices = list(db.scalars(select(Invoice).where(Invoice.tenant_id == ctx.tenant_id)).all())
    out: list[InvoiceRead] = []
    for inv in invoices:
        lines = list(db.scalars(select(InvoiceLineItem).where(InvoiceLineItem.invoice_id == inv.id)).all())
        out.append(
            InvoiceRead(
                id=inv.id,
                document_id=inv.document_id,
                invoice_number=inv.invoice_number,
                invoice_date=inv.invoice_date,
                due_date=inv.due_date,
                currency=inv.currency,
                subtotal=inv.subtotal,
                tax_total=inv.tax_total,
                total=inv.total,
                vendor_name=inv.vendor_name,
                vendor_address=inv.vendor_address,
                vendor_tax_id=inv.vendor_tax_id,
                payment_terms=inv.payment_terms,
                line_items=[
                    InvoiceLineItemRead(
                        id=l.id,
                        line_number=l.line_number,
                        description=l.description,
                        quantity=l.quantity,
                        unit_price=l.unit_price,
                        amount=l.amount,
                        tax_amount=l.tax_amount,
                    )
                    for l in lines
                ],
            )
        )
    return out


@router.get("/invoices/export.csv", response_class=PlainTextResponse)
def export_invoices_csv(ctx: RequestContext = Depends(get_user_context), db: Session = Depends(get_db)):
    invoices = list(db.scalars(select(Invoice).where(Invoice.tenant_id == ctx.tenant_id)).all())
    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["invoice_id", "invoice_number", "invoice_date", "currency", "total", "vendor_name"])
    for inv in invoices:
        writer.writerow([inv.id, inv.invoice_number, inv.invoice_date, inv.currency, inv.total, inv.vendor_name])

    return PlainTextResponse(content=buffer.getvalue(), media_type="text/csv")
