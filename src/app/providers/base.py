from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class SignedUpload:
    upload_url: str
    object_key: str


class StorageProvider(ABC):
    @abstractmethod
    def get_signed_upload_url(self, tenant_id: str, document_id: str, filename: str) -> SignedUpload:
        raise NotImplementedError


class QueueProvider(ABC):
    @abstractmethod
    def enqueue(self, tenant_id: str, queue_name: str, payload: dict) -> None:
        raise NotImplementedError


class OcrProvider(ABC):
    @abstractmethod
    def run_ocr(self, tenant_id: str, object_key: str) -> dict:
        raise NotImplementedError


class InvoiceExtractorProvider(ABC):
    @abstractmethod
    def extract_invoice(self, tenant_id: str, object_key: str) -> dict:
        raise NotImplementedError


class LLMExtractorProvider(ABC):
    @abstractmethod
    def extract_with_schema(self, tenant_id: str, text_payload: dict) -> dict:
        raise NotImplementedError


class ClassificationProvider(ABC):
    @abstractmethod
    def classify(self, tenant_id: str, text_payload: dict) -> dict:
        raise NotImplementedError
