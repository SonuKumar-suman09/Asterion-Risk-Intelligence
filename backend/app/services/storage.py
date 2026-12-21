"""Persistent dataset storage abstraction (local filesystem & S3-compatible object storage)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from app.core.config import get_settings


class StorageBackend(ABC):
    """Abstract storage interface for uploaded dataset CSVs."""

    @abstractmethod
    def put_bytes(self, key: str, data: bytes) -> str:
        """Persist raw bytes under `key` and return a durable storage reference."""

    @abstractmethod
    def get_bytes(self, reference: str) -> bytes:
        """Read raw bytes from a storage reference."""

    @abstractmethod
    def exists(self, reference: str) -> bool:
        """Return True if the referenced object exists."""

    @abstractmethod
    def delete(self, reference: str) -> None:
        """Delete the referenced object if it exists."""


class LocalStorageBackend(StorageBackend):
    """Local persistent filesystem storage with path-traversal protection."""

    def __init__(self, root_dir: str | Path) -> None:
        self.root = Path(root_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _resolve_safe_key(self, key: str) -> Path:
        clean_name = Path(key).name
        target = (self.root / clean_name).resolve()
        if target.parent != self.root:
            raise ValueError("Invalid storage key.")
        return target

    def _resolve_reference(self, reference: str) -> Path:
        if reference.startswith("local://"):
            return self._resolve_safe_key(reference.removeprefix("local://"))
        candidate = Path(reference).resolve()
        return candidate

    def put_bytes(self, key: str, data: bytes) -> str:
        target = self._resolve_safe_key(key)
        target.write_bytes(data)
        return f"local://{target.name}"

    def get_bytes(self, reference: str) -> bytes:
        path = self._resolve_reference(reference)
        if not path.exists():
            raise FileNotFoundError(f"Stored object not found: {reference}")
        return path.read_bytes()

    def exists(self, reference: str) -> bool:
        return self._resolve_reference(reference).exists()

    def delete(self, reference: str) -> None:
        path = self._resolve_reference(reference)
        if path.exists():
            path.unlink(missing_ok=True)


class S3ObjectStorageBackend(StorageBackend):
    """S3 / R2 / MinIO object storage backend for production deployments."""

    def __init__(
        self,
        *,
        bucket: str,
        prefix: str = "asterion-datasets",
        endpoint_url: str | None = None,
    ) -> None:
        try:
            import boto3  # type: ignore[import-not-found]
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "boto3 is required when STORAGE_BACKEND='s3'."
            ) from exc

        self.bucket = bucket
        self.prefix = prefix.strip("/")
        self.client: Any = boto3.client("s3", endpoint_url=endpoint_url)

    def _object_key(self, key: str) -> str:
        clean = Path(key).name
        return f"{self.prefix}/{clean}" if self.prefix else clean

    def _parse_ref(self, reference: str) -> tuple[str, str]:
        if not reference.startswith("s3://"):
            raise ValueError(f"Invalid S3 reference: {reference}")
        without_scheme = reference.removeprefix("s3://")
        bucket, _, obj_key = without_scheme.partition("/")
        return bucket, obj_key

    def put_bytes(self, key: str, data: bytes) -> str:
        obj_key = self._object_key(key)
        self.client.put_object(Bucket=self.bucket, Key=obj_key, Body=data)
        return f"s3://{self.bucket}/{obj_key}"

    def get_bytes(self, reference: str) -> bytes:
        bucket, obj_key = self._parse_ref(reference)
        resp = self.client.get_object(Bucket=bucket, Key=obj_key)
        return resp["Body"].read()  # type: ignore[no-any-return]

    def exists(self, reference: str) -> bool:
        bucket, obj_key = self._parse_ref(reference)
        try:
            self.client.head_object(Bucket=bucket, Key=obj_key)
            return True
        except Exception:
            return False

    def delete(self, reference: str) -> None:
        bucket, obj_key = self._parse_ref(reference)
        self.client.delete_object(Bucket=bucket, Key=obj_key)


def get_storage_backend() -> StorageBackend:
    """Return configured StorageBackend (`local` for dev, `s3` for production)."""
    settings = get_settings()
    if settings.storage_backend.lower() == "s3":
        if not settings.s3_bucket:
            raise RuntimeError("S3_BUCKET must be set when STORAGE_BACKEND='s3'.")
        return S3ObjectStorageBackend(
            bucket=settings.s3_bucket,
            prefix=settings.s3_prefix,
            endpoint_url=settings.s3_endpoint_url,
        )
    return LocalStorageBackend(settings.upload_dir)
