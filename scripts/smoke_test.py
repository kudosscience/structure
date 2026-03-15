from __future__ import annotations

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.main import app

TENANT_NAME = "Smoke Tenant"
ADMIN_EMAIL = "owner@smoke.example"
DEVICE_NAME = "smoke-device"
SOURCE_PATH = "C:/invoices/smoke1.pdf"
FILE_NAME = "smoke1.pdf"
FILE_MIME = "application/pdf"
FILE_SIZE = 4096
FILE_HASH = "smoke-hash-1"


def assert_status(response, expected: int) -> None:
    if response.status_code != expected:
        raise AssertionError(f"Expected status {expected}, got {response.status_code}: {response.text}")


def run_migrations() -> None:
    alembic_cfg = Config("alembic.ini")
    command.upgrade(alembic_cfg, "head")


def run_smoke() -> None:
    client = TestClient(app)

    tenant_res = client.post(
        "/api/v1/tenants",
        json={"tenant_name": TENANT_NAME, "admin_email": ADMIN_EMAIL},
    )
    assert_status(tenant_res, 200)
    tenant = tenant_res.json()
    tenant_id = tenant["tenant_id"]
    user_id = tenant["admin_user_id"]
    user_headers = {"x-tenant-id": tenant_id, "x-user-id": user_id}

    aws_res = client.post(
        f"/api/v1/tenants/{tenant_id}/aws-connection",
        headers=user_headers,
        json={
            "role_arn": "arn:aws:iam::123456789012:role/invoice-structurer-tenant",
            "external_id": f"ext-{tenant_id}",
            "region": "eu-west-2",
            "s3_bucket": "tenant-smoke-bucket",
            "queue_ingest_url": "https://sqs.eu-west-2.amazonaws.com/123456789012/tenant-ingest",
            "queue_ingest_dlq_url": "https://sqs.eu-west-2.amazonaws.com/123456789012/tenant-ingest-dlq",
        },
    )
    assert_status(aws_res, 200)

    token_res = client.post(f"/api/v1/tenants/{tenant_id}/enrollment-tokens", headers=user_headers)
    assert_status(token_res, 200)
    enrollment_token = token_res.json()["token"]

    enroll_res = client.post(
        "/api/v1/devices/enroll",
        json={"enrollment_token": enrollment_token, "display_name": DEVICE_NAME},
    )
    assert_status(enroll_res, 200)
    device = enroll_res.json()
    device_headers = {"x-device-id": device["device_id"], "x-device-token": device["device_token"]}

    register_res = client.post(
        "/api/v1/agent/documents",
        headers=device_headers,
        json={
            "source_path": SOURCE_PATH,
            "filename": FILE_NAME,
            "mime_type": FILE_MIME,
            "size_bytes": FILE_SIZE,
            "content_hash": FILE_HASH,
        },
    )
    assert_status(register_res, 200)
    document_id = register_res.json()["document_id"]

    upload_res = client.post(f"/api/v1/agent/documents/{document_id}/upload-url", headers=device_headers)
    assert_status(upload_res, 200)
    object_key = upload_res.json()["object_key"]

    finalize_res = client.post(
        f"/api/v1/agent/documents/{document_id}/finalize",
        headers=device_headers,
        json={"object_key_raw": object_key},
    )
    assert_status(finalize_res, 200)

    review_list_res = client.get("/api/v1/review/tasks", headers=user_headers)
    assert_status(review_list_res, 200)
    tasks = review_list_res.json()
    if not tasks:
        raise AssertionError("Expected at least one review task")
    review_task_id = tasks[0]["review_task_id"]

    patch_res = client.patch(
        f"/api/v1/review/tasks/{review_task_id}/invoice",
        headers=user_headers,
        json={
            "invoice_number": "INV-1001",
            "invoice_date": "2026-03-15",
            "currency": "GBP",
            "subtotal": 100.0,
            "tax_total": 20.0,
            "total": 120.0,
            "vendor_name": "Demo Vendor Ltd",
            "line_items": [
                {
                    "line_number": 1,
                    "description": "Consulting",
                    "quantity": 1,
                    "unit_price": 100,
                    "amount": 100,
                    "tax_amount": 20,
                }
            ],
        },
    )
    assert_status(patch_res, 200)

    approve_res = client.post(
        f"/api/v1/review/tasks/{review_task_id}/decision",
        headers=user_headers,
        json={"action": "approve"},
    )
    assert_status(approve_res, 200)

    invoices_res = client.get("/api/v1/invoices", headers=user_headers)
    assert_status(invoices_res, 200)
    invoices = invoices_res.json()
    if not invoices:
        raise AssertionError("Expected persisted invoice after approval")

    print("Smoke test passed")
    print({"tenant_id": tenant_id, "document_id": document_id, "review_task_id": review_task_id})


if __name__ == "__main__":
    run_migrations()
    run_smoke()
