from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Device, EnrollmentToken, Tenant, TenantAwsConnection, User
from app.schemas import AwsConnectionUpsert, TenantCreate
from app.security import generate_id, generate_secret_token, token_hash


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def create_tenant_with_admin(db: Session, payload: TenantCreate) -> tuple[Tenant, User]:
    tenant = Tenant(id=generate_id("ten"), name=payload.tenant_name)
    user = User(id=generate_id("usr"), tenant_id=tenant.id, email=payload.admin_email)
    db.add(tenant)
    db.add(user)
    db.commit()
    db.refresh(tenant)
    db.refresh(user)
    return tenant, user


def upsert_aws_connection(db: Session, tenant_id: str, payload: AwsConnectionUpsert) -> TenantAwsConnection:
    existing = db.get(TenantAwsConnection, tenant_id)
    if existing:
        existing.role_arn = payload.role_arn
        existing.external_id = payload.external_id
        existing.region = payload.region
        existing.s3_bucket = payload.s3_bucket
        existing.queue_ingest_url = payload.queue_ingest_url
        existing.queue_ingest_dlq_url = payload.queue_ingest_dlq_url
        connection = existing
    else:
        connection = TenantAwsConnection(
            tenant_id=tenant_id,
            role_arn=payload.role_arn,
            external_id=payload.external_id,
            region=payload.region,
            s3_bucket=payload.s3_bucket,
            queue_ingest_url=payload.queue_ingest_url,
            queue_ingest_dlq_url=payload.queue_ingest_dlq_url,
        )
        db.add(connection)

    db.commit()
    db.refresh(connection)
    return connection


def generate_enrollment_token(db: Session, tenant_id: str) -> EnrollmentToken:
    token = generate_secret_token()
    enrollment = EnrollmentToken(
        token=token,
        tenant_id=tenant_id,
        expires_at=utc_now() + timedelta(seconds=settings.enrollment_token_ttl_seconds),
        used=False,
    )
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)
    return enrollment


def enroll_device(db: Session, enrollment_token: str, display_name: str) -> tuple[Device, str]:
    enrollment = db.get(EnrollmentToken, enrollment_token)
    if not enrollment:
        raise ValueError("Invalid enrollment token")
    if enrollment.used or enrollment.expires_at < utc_now():
        raise ValueError("Enrollment token expired or already used")

    device_secret = generate_secret_token()
    device = Device(
        id=generate_id("dev"),
        tenant_id=enrollment.tenant_id,
        display_name=display_name,
        token_hash=token_hash(device_secret),
    )
    enrollment.used = True
    db.add(device)
    db.commit()
    db.refresh(device)
    return device, device_secret


def list_tenant_devices(db: Session, tenant_id: str) -> list[Device]:
    return list(db.scalars(select(Device).where(Device.tenant_id == tenant_id)).all())


def revoke_device(db: Session, tenant_id: str, device_id: str) -> Device:
    device = db.get(Device, device_id)
    if not device or device.tenant_id != tenant_id:
        raise ValueError("Device not found")

    device.revoked_at = utc_now()
    device.status = "revoked"
    db.commit()
    db.refresh(device)
    return device
