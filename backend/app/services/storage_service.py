import logging
from pathlib import Path
from typing import Optional

import httpx
from fastapi import HTTPException, status

from app.core.config import Settings

logger = logging.getLogger("careerpath.storage")

LOCAL_FALLBACK_ROOT = Path(__file__).resolve().parents[2] / ".local_storage"


class StorageService:
    """Private file storage via Supabase Storage with safe local fallback for unit tests/offline dev."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.use_supabase = bool(
            settings.supabase_url
            and settings.supabase_service_role_key
            and "your-project-ref" not in settings.supabase_url
            and "your-supabase-service-role-key" not in settings.supabase_service_role_key
        )

    def _headers(self, content_type: str = "application/octet-stream") -> dict:
        key = self.settings.supabase_service_role_key.strip()
        return {
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Content-Type": content_type,
        }

    def upload_bytes(self, bucket: str, path: str, data: bytes, content_type: str) -> str:
        if not self.use_supabase:
            target = LOCAL_FALLBACK_ROOT / bucket / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            return path

        url = f"{self.settings.supabase_url.rstrip('/')}/storage/v1/object/{bucket}/{path}"
        with httpx.Client(timeout=30.0) as client:
            res = client.post(url, headers=self._headers(content_type), content=data)
        if res.status_code not in (200, 201):
            logger.error("Supabase storage upload failed (%s): %s", res.status_code, res.text)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to store file in private storage.",
            )
        return path

    def download_bytes(self, bucket: str, path: str) -> bytes:
        if not self.use_supabase:
            target = LOCAL_FALLBACK_ROOT / bucket / path
            if not target.exists():
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found.")
            return target.read_bytes()

        url = f"{self.settings.supabase_url.rstrip('/')}/storage/v1/object/{bucket}/{path}"
        with httpx.Client(timeout=30.0) as client:
            res = client.get(url, headers=self._headers())
        if res.status_code != 200:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file could not be retrieved.")
        return res.content

    def create_signed_url(self, bucket: str, path: str, expires_in: int = 120) -> Optional[str]:
        if not self.use_supabase:
            return None

        url = f"{self.settings.supabase_url.rstrip('/')}/storage/v1/object/sign/{bucket}/{path}"
        with httpx.Client(timeout=15.0) as client:
            res = client.post(
                url,
                headers=self._headers("application/json"),
                json={"expiresIn": expires_in},
            )
        if res.status_code != 200:
            return None
        payload = res.json()
        signed_path = payload.get("signedURL") or payload.get("signedUrl")
        if not signed_path:
            return None
        if signed_path.startswith("http"):
            return signed_path
        return f"{self.settings.supabase_url.rstrip('/')}/storage/v1{signed_path}"

    def delete_object(self, bucket: str, path: str) -> None:
        if not self.use_supabase:
            target = LOCAL_FALLBACK_ROOT / bucket / path
            if target.exists():
                target.unlink()
            return

        url = f"{self.settings.supabase_url.rstrip('/')}/storage/v1/object/{bucket}/{path}"
        with httpx.Client(timeout=15.0) as client:
            client.delete(url, headers=self._headers())
