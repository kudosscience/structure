from __future__ import annotations

from alembic import command
from alembic.config import Config

from app.database import SessionLocal
from app.schemas import AwsConnectionUpsert, DocumentRegisterRequest, TenantCreate
from app.services import ingestion, onboarding

TENANT_NAME = "Demo Tenant"
ADMIN_EMAIL = "admin@demo.example"
DEVICE_NAME = "demo-device"


def run_migrations() -> None:
    alembic_cfg = Config("alembic.ini")
    command.upgrade(alembic_cfg, "head")


def seed() -> None:
    db = SessionLocal()
    try:
        tenant, user = onboarding.create_tenant_with_admin(
            db,
            TenantCreate(tenant_name=TENANT_NAME, admin_email=ADMIN_EMAIL),
        )

        onboarding.upsert_aws_connection(
            db,
            tenant.id,
            AwsConnectionUpsert(
                role_arn="arn:aws:iam::123456789012:role/invoice-structurer-tenant",
                external_id=f"ext-{tenant.id}",
                region="eu-west-2",
                s3_bucket="tenant-demo-bucket",
                queue_ingest_url="https://sqs.eu-west-2.amazonaws.com/123456789012/tenant-ingest",
                queue_ingest_dlq_url="https://sqs.eu-west-2.amazonaws.com/123456789012/tenant-ingest-dlq",
            ),
        )

        enrollment = onboarding.generate_enrollment_token(db, tenant.id)
        device, _ = onboarding.enroll_device(db, enrollment.token, DEVICE_NAME)

        doc = ingestion.register_document(
            db,
            tenant.id,
            device.id,
            payload=DocumentRegisterRequest(
                source_path="C:/invoices/sample1.pdf",
                filename="sample1.pdf",
                mime_type="application/pdf",
                size_bytes=2048,
                content_hash="demo-hash-1",
            ),
        )
        ingestion.finalize_upload(db, tenant.id, doc.id, f"{tenant.id}/raw/{doc.id}/sample1.pdf")
        review = ingestion.create_mock_review_artifacts(db, tenant.id, doc.id)

        print("Seed complete")
        print({
            "tenant_id": tenant.id,
            "admin_user_id": user.id,
            "device_id": device.id,
            "document_id": doc.id,
            "review_task_id": review.id,
        })
    finally:
        db.close()


if __name__ == "__main__":
    run_migrations()
    seed()
