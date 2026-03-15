# PBI-1: Multi-tenant invoice extraction platform (v1)

[View in Backlog](../backlog.md)

## Overview

Build a multi-tenant SaaS application where each business can install a Windows agent, point it to a directory containing unstructured docs (PDF/Office), and produce validated structured invoice data in SQL.

## Problem Statement

Businesses have invoice data trapped in unstructured files and need reliable extraction with auditability and human review.

## User Stories

- As a tenant admin, I can onboard my tenant, connect my AWS account, and enroll devices.
- As a device agent, I can upload discovered documents securely.
- As an operations/review user, I can review extracted data, correct it, and approve SQL persistence.

## Technical Approach

- Multi-tenant API + SQL data model with tenant isolation.
- Provider abstraction layer for cloud/model agnosticism.
- AWS-first provider implementations for v1.
- Agent enrollment + document upload handshake.
- Extraction pipeline contracts and review workflow.

## UX/UI Considerations

- Minimal admin screens: tenant setup, AWS connection, devices.
- Review screens: queue + detail with validation and approve/reject actions.

## Acceptance Criteria

1. Tenant can be created and AWS connection configured.
2. Enrollment token can enroll agent device.
3. Agent can register documents, upload via signed URL handshake, and finalize processing.
4. Review tasks can be listed, edited, approved, and rejected.
5. Approved data persists into invoices + invoice_line_items tables.
6. Read APIs and CSV export are available.
7. Scope excludes ERP posting, GL coding, vendor-master mapping.

## Dependencies

- FastAPI, SQLAlchemy, Pydantic.
- Optional boto3 for AWS adapters.

## Open Questions

- None for v1 implementation scope.

## Related Tasks

- [1-1 Implement v1 MVP](./1-1.md)
