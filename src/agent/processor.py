from __future__ import annotations

import csv
import hashlib
import json
import mimetypes
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from agent.client import AgentApiClient
from agent.state import AgentState

STATUS_SKIPPED = "skipped"
STATUS_COMPLETED = "completed"
STATUS_FAILED = "failed"


@dataclass
class ProcessingResult:
    source_path: str
    filename: str
    content_hash: str
    status: str
    document_id: str | None = None
    processing_status: str | None = None
    message: str | None = None


def file_hash(file_path: Path) -> str:
    hasher = hashlib.sha256()
    with file_path.open("rb") as handle:
        while True:
            chunk = handle.read(1024 * 1024)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def process_directory_once(
    client: AgentApiClient,
    state: AgentState,
    input_dir: Path,
    output_dir: Path,
    on_event: Callable[[str], None] | None = None,
) -> list[ProcessingResult]:
    results: list[ProcessingResult] = []
    output_dir.mkdir(parents=True, exist_ok=True)

    for path in input_dir.rglob("*"):
        result = process_path(client, state, path, on_event)
        if result is not None:
            results.append(result)

    write_output_reports(output_dir, results)
    return results


def write_output_reports(output_dir: Path, results: list[ProcessingResult]) -> None:
    summary_csv = output_dir / "processing-summary.csv"
    detailed_json = output_dir / "processing-results.json"

    with summary_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["source_path", "filename", "status", "document_id", "processing_status", "message"])
        for result in results:
            writer.writerow(
                [
                    result.source_path,
                    result.filename,
                    result.status,
                    result.document_id or "",
                    result.processing_status or "",
                    result.message or "",
                ]
            )

    with detailed_json.open("w", encoding="utf-8") as handle:
        json.dump([result.__dict__ for result in results], handle, indent=2)


def process_path(
    client: AgentApiClient,
    state: AgentState,
    path: Path,
    on_event: Callable[[str], None] | None,
) -> ProcessingResult | None:
    if not path.is_file():
        return None

    stat = path.stat()
    if stat.st_size == 0:
        return None

    digest = file_hash(path)
    if state.is_finalized(str(path), digest):
        if on_event:
            on_event(f"Skipped {path.name} (already processed)")
        return ProcessingResult(
            source_path=str(path),
            filename=path.name,
            content_hash=digest,
            status=STATUS_SKIPPED,
            message="Already finalized",
        )

    return process_new_path(client, state, path, stat.st_size, stat.st_mtime, digest, on_event)


def process_new_path(
    client: AgentApiClient,
    state: AgentState,
    path: Path,
    size_bytes: int,
    last_modified: float,
    digest: str,
    on_event: Callable[[str], None] | None,
) -> ProcessingResult:
    try:
        mime, _ = mimetypes.guess_type(str(path))
        doc = client.register_document(
            source_path=str(path),
            filename=path.name,
            mime_type=mime or "application/octet-stream",
            size_bytes=size_bytes,
            content_hash=digest,
        )
        document_id = doc["document_id"]
        state.save_registration(str(path), digest, size_bytes, last_modified, document_id)

        upload = client.get_upload_url(document_id)
        client.upload_file(upload["upload_url"], str(path))
        finalized = client.finalize_document(document_id, upload["object_key"])
        state.mark_finalized(str(path), digest)

        result = ProcessingResult(
            source_path=str(path),
            filename=path.name,
            content_hash=digest,
            status=STATUS_COMPLETED,
            document_id=document_id,
            processing_status=finalized.get("processing_status"),
        )
        if on_event:
            on_event(f"Processed {path.name} -> {result.processing_status}")
        return result
    except Exception as ex:  # noqa: BLE001
        if on_event:
            on_event(f"Failed {path.name}: {ex}")
        return ProcessingResult(
            source_path=str(path),
            filename=path.name,
            content_hash=digest,
            status=STATUS_FAILED,
            message=str(ex),
        )