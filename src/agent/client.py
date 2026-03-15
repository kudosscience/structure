from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

import httpx


class AgentApiClient:
    def __init__(self, api_base_url: str):
        self.api_base_url = api_base_url.rstrip("/")
        self.device_id: str | None = None
        self.device_token: str | None = None

    @property
    def _headers(self) -> dict[str, str]:
        if not self.device_id or not self.device_token:
            raise RuntimeError("Device is not enrolled")
        return {
            "x-device-id": self.device_id,
            "x-device-token": self.device_token,
        }

    def enroll(self, enrollment_token: str, display_name: str):
        response = httpx.post(
            f"{self.api_base_url}/api/v1/devices/enroll",
            json={"enrollment_token": enrollment_token, "display_name": display_name},
            timeout=30,
        )
        response.raise_for_status()
        body = response.json()
        self.device_id = body["device_id"]
        self.device_token = body["device_token"]
        return body

    def heartbeat(self):
        response = httpx.post(
            f"{self.api_base_url}/api/v1/devices/heartbeat",
            headers=self._headers,
            json={"status": "online"},
            timeout=15,
        )
        response.raise_for_status()

    def register_document(self, source_path: str, filename: str, mime_type: str, size_bytes: int, content_hash: str) -> dict:
        response = httpx.post(
            f"{self.api_base_url}/api/v1/agent/documents",
            headers=self._headers,
            json={
                "source_path": source_path,
                "filename": filename,
                "mime_type": mime_type,
                "size_bytes": size_bytes,
                "content_hash": content_hash,
            },
            timeout=30,
        )
        response.raise_for_status()
        return response.json()

    def get_upload_url(self, document_id: str) -> dict:
        response = httpx.post(
            f"{self.api_base_url}/api/v1/agent/documents/{document_id}/upload-url",
            headers=self._headers,
            timeout=30,
        )
        response.raise_for_status()
        return response.json()

    def upload_file(self, upload_url: str, file_path: str):
        parsed = urlparse(upload_url)
        if parsed.netloc == "example-s3-upload.local":
            return
        data = Path(file_path).read_bytes()
        response = httpx.put(upload_url, content=data, timeout=120)
        response.raise_for_status()

    def finalize_document(self, document_id: str, object_key_raw: str) -> dict:
        response = httpx.post(
            f"{self.api_base_url}/api/v1/agent/documents/{document_id}/finalize",
            headers=self._headers,
            json={"object_key_raw": object_key_raw},
            timeout=30,
        )
        response.raise_for_status()
        return response.json()
