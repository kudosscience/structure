from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import RequestContext, get_user_context
from app.schemas import AwsConnectionUpsert, DeviceResponse, EnrollmentTokenResponse, TenantCreate, TenantResponse
from app.services import onboarding

router = APIRouter(prefix="/api/v1", tags=["tenants"])
TENANT_MISMATCH_MESSAGE = "Tenant mismatch"


@router.post("/tenants", response_model=TenantResponse)
def create_tenant(payload: TenantCreate, db: Session = Depends(get_db)):
    tenant, user = onboarding.create_tenant_with_admin(db, payload)
    return TenantResponse(tenant_id=tenant.id, tenant_name=tenant.name, admin_user_id=user.id)


@router.post("/tenants/{tenant_id}/aws-connection", response_model=AwsConnectionUpsert)
def upsert_aws_connection(
    tenant_id: str,
    payload: AwsConnectionUpsert,
    ctx: RequestContext = Depends(get_user_context),
    db: Session = Depends(get_db),
):
    if ctx.tenant_id != tenant_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=TENANT_MISMATCH_MESSAGE)
    conn = onboarding.upsert_aws_connection(db, tenant_id, payload)
    return AwsConnectionUpsert(**{
        "role_arn": conn.role_arn,
        "external_id": conn.external_id,
        "region": conn.region,
        "s3_bucket": conn.s3_bucket,
        "queue_ingest_url": conn.queue_ingest_url,
        "queue_ingest_dlq_url": conn.queue_ingest_dlq_url,
    })


@router.post("/tenants/{tenant_id}/enrollment-tokens", response_model=EnrollmentTokenResponse)
def create_enrollment_token(
    tenant_id: str,
    ctx: RequestContext = Depends(get_user_context),
    db: Session = Depends(get_db),
):
    if ctx.tenant_id != tenant_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=TENANT_MISMATCH_MESSAGE)
    token = onboarding.generate_enrollment_token(db, tenant_id)
    return EnrollmentTokenResponse(token=token.token, expires_at=token.expires_at)


@router.get("/tenants/{tenant_id}/devices", response_model=list[DeviceResponse])
def list_devices(
    tenant_id: str,
    ctx: RequestContext = Depends(get_user_context),
    db: Session = Depends(get_db),
):
    if ctx.tenant_id != tenant_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=TENANT_MISMATCH_MESSAGE)
    devices = onboarding.list_tenant_devices(db, tenant_id)
    return [
        DeviceResponse(
            device_id=d.id,
            display_name=d.display_name,
            status=d.status,
            last_seen_at=d.last_seen_at,
            revoked_at=d.revoked_at,
        )
        for d in devices
    ]


@router.post("/tenants/{tenant_id}/devices/{device_id}/revoke", response_model=DeviceResponse)
def revoke_device(
    tenant_id: str,
    device_id: str,
    ctx: RequestContext = Depends(get_user_context),
    db: Session = Depends(get_db),
):
    if ctx.tenant_id != tenant_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=TENANT_MISMATCH_MESSAGE)
    try:
        d = onboarding.revoke_device(db, tenant_id, device_id)
    except ValueError as ex:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ex)) from ex

    return DeviceResponse(
        device_id=d.id,
        display_name=d.display_name,
        status=d.status,
        last_seen_at=d.last_seen_at,
        revoked_at=d.revoked_at,
    )
