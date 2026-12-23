import os
import re
import uuid
from fastapi import HTTPException, UploadFile, status

MAX_RESUME_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_AUDIO_BYTES = 25 * 1024 * 1024  # 25 MB
MAX_VIDEO_BYTES = 50 * 1024 * 1024  # 50 MB
CHUNK_SIZE_BYTES = 64 * 1024


def sanitize_filename(filename: str) -> str:
    base = os.path.basename(filename or "upload")
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned[:80] or "file"


def build_user_storage_path(user_id: uuid.UUID, module: str, filename: str) -> str:
    safe = sanitize_filename(filename)
    return f"{user_id}/{module}/{uuid.uuid4().hex}_{safe}"


async def read_upload_with_limit(file: UploadFile, max_bytes: int, label: str) -> bytes:
    """Read UploadFile in chunks so oversized files fail immediately without buffering huge payloads."""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(CHUNK_SIZE_BYTES)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail=f"{label} exceeds the {max_bytes // (1024 * 1024)} MB file size limit.",
            )
        chunks.append(chunk)
    return b"".join(chunks)


def validate_resume_upload(filename: str, content: bytes) -> str:
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(content) > MAX_RESUME_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Resume exceeds the 5 MB file size limit.",
        )

    ext = os.path.splitext(filename or "")[1].lower()
    if ext == ".pdf":
        if not content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid PDF file signature.",
            )
        return "pdf"
    if ext == ".docx":
        if not content.startswith(b"PK\x03\x04"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid DOCX archive signature.",
            )
        return "docx"

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Only PDF and DOCX resumes are supported.",
    )


def _has_valid_audio_magic(ext: str, content: bytes) -> bool:
    head = content[:16]
    if ext == ".wav":
        return head.startswith(b"RIFF") and b"WAVE" in head
    if ext == ".mp3":
        return head.startswith(b"ID3") or (len(head) >= 2 and head[0] == 0xFF and (head[1] & 0xE0) == 0xE0)
    if ext == ".ogg":
        return head.startswith(b"OggS")
    if ext == ".webm":
        return head.startswith(b"\x1a\x45\xdf\xa3")
    if ext == ".m4a":
        return len(head) >= 8 and head[4:8] == b"ftyp"
    return False


def _has_valid_video_magic(ext: str, content: bytes) -> bool:
    head = content[:16]
    if ext in (".mp4", ".mov"):
        return len(head) >= 8 and head[4:8] == b"ftyp"
    if ext == ".webm":
        return head.startswith(b"\x1a\x45\xdf\xa3")
    return False


def validate_media_upload(filename: str, content: bytes, media_type: str) -> str:
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded recording is empty.")

    ext = os.path.splitext(filename or "")[1].lower()
    if media_type == "audio":
        if len(content) > MAX_AUDIO_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="Audio recording exceeds the 25 MB limit.",
            )
        allowed_audio = {".m4a", ".mp3", ".wav", ".webm", ".ogg"}
        if ext not in allowed_audio:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported audio format. Allowed: {', '.join(sorted(allowed_audio))}",
            )
        if not _has_valid_audio_magic(ext, content):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid audio file signature.",
            )
        return ext.lstrip(".")

    if media_type == "video":
        if len(content) > MAX_VIDEO_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="Video recording exceeds the 50 MB limit.",
            )
        allowed_video = {".mp4", ".mov", ".webm"}
        if ext not in allowed_video:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported video format. Allowed: {', '.join(sorted(allowed_video))}",
            )
        if not _has_valid_video_magic(ext, content):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid video file signature.",
            )
        return ext.lstrip(".")

    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="media_type must be audio or video.")
