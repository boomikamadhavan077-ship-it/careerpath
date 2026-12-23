from typing import List, Optional
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.config import Settings, get_settings
from app.core.rate_limit import limiter
from app.core.security import AuthenticatedUser
from app.models.communication import SpeakingAttempt, SpeakingChallenge, SpeakingFeedback
from app.schemas.communication import (
    SpeakingAttemptResponse,
    SpeakingChallengeDayResponse,
    SpeakingFeedbackResponse,
)
from app.services import speech_service
from app.services.storage_service import StorageService
from app.utils.file_validator import MAX_AUDIO_BYTES, MAX_VIDEO_BYTES, read_upload_with_limit

router = APIRouter(prefix="/communication", tags=["30-Day Communication"])


def _serialize_attempt(db: Session, attempt: SpeakingAttempt, user_id: uuid.UUID) -> SpeakingAttemptResponse:
    feedback = (
        db.query(SpeakingFeedback)
        .filter(SpeakingFeedback.attempt_id == attempt.id, SpeakingFeedback.user_id == user_id)
        .first()
    )
    comparison = None
    if feedback and attempt.attempt_number > 1:
        prev_attempt = (
            db.query(SpeakingAttempt)
            .filter(
                SpeakingAttempt.user_id == user_id,
                SpeakingAttempt.day_number == attempt.day_number,
                SpeakingAttempt.attempt_number == attempt.attempt_number - 1,
            )
            .first()
        )
        if prev_attempt:
            prev_fb = (
                db.query(SpeakingFeedback)
                .filter(SpeakingFeedback.attempt_id == prev_attempt.id)
                .first()
            )
            if prev_fb:
                comparison = {
                    "wpm_delta": round(feedback.wpm - prev_fb.wpm, 2),
                    "filler_delta": float(feedback.filler_word_count - prev_fb.filler_word_count),
                    "completeness_delta": float(
                        feedback.sentence_completeness_score - prev_fb.sentence_completeness_score
                    ),
                }

    return SpeakingAttemptResponse(
        id=attempt.id,
        day_number=attempt.day_number,
        attempt_number=attempt.attempt_number,
        media_type=attempt.media_type,
        duration_seconds=attempt.duration_seconds,
        processing_status=attempt.processing_status,
        retention_days=attempt.retention_days,
        created_at=attempt.created_at,
        feedback=SpeakingFeedbackResponse.model_validate(feedback) if feedback else None,
        comparison_with_previous=comparison,
    )


@router.get("/challenge", response_model=List[SpeakingChallengeDayResponse])
@limiter.limit("60/minute")
def list_30_day_challenge(
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[SpeakingChallengeDayResponse]:
    speech_service.ensure_30_day_challenges_seeded(db)
    days = db.query(SpeakingChallenge).order_by(SpeakingChallenge.day_number.asc()).all()
    return [SpeakingChallengeDayResponse.model_validate(d) for d in days]


@router.get("/days/{day_number}", response_model=SpeakingChallengeDayResponse)
@limiter.limit("60/minute")
def get_challenge_day(
    request: Request,
    day_number: int,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> SpeakingChallengeDayResponse:
    speech_service.ensure_30_day_challenges_seeded(db)
    day = db.query(SpeakingChallenge).filter(SpeakingChallenge.day_number == day_number).first()
    if not day:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge day not found.")
    return SpeakingChallengeDayResponse.model_validate(day)


@router.post("/attempts", response_model=SpeakingAttemptResponse)
@limiter.limit("10/minute")
async def upload_speaking_attempt(
    request: Request,
    background_tasks: BackgroundTasks,
    day_number: int = Form(..., ge=1, le=30),
    media_type: str = Form("audio"),
    duration_seconds: int = Form(..., ge=5, le=600),
    transcript_override: Optional[str] = Form(None),
    file: UploadFile = File(...),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> SpeakingAttemptResponse:
    max_bytes = MAX_VIDEO_BYTES if media_type == "video" else MAX_AUDIO_BYTES
    content = await read_upload_with_limit(file, max_bytes, "Recording")
    attempt, ext = speech_service.create_speaking_attempt(
        db=db,
        settings=settings,
        user_id=current_user.user_id,
        day_number=day_number,
        media_type=media_type,
        duration_seconds=duration_seconds,
        filename=file.filename or f"recording.{ 'm4a' if media_type == 'audio' else 'mp4' }",
        content=content,
        content_type=file.content_type or "application/octet-stream",
        transcript_override=transcript_override,
    )

    if attempt.processing_status != "completed":
        background_tasks.add_task(
            speech_service.process_speaking_attempt_bg,
            attempt.id,
            current_user.user_id,
            media_type,
            ext,
            attempt.storage_path,
            settings,
        )

    return _serialize_attempt(db, attempt, current_user.user_id)


@router.get("/attempts", response_model=List[SpeakingAttemptResponse])
@limiter.limit("60/minute")
def list_attempts(
    request: Request,
    day_number: Optional[int] = Query(default=None, ge=1, le=30),
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[SpeakingAttemptResponse]:
    q = db.query(SpeakingAttempt).filter(SpeakingAttempt.user_id == current_user.user_id)
    if day_number is not None:
        q = q.filter(SpeakingAttempt.day_number == day_number)
    rows = q.order_by(SpeakingAttempt.created_at.desc()).offset(offset).limit(limit).all()
    return [_serialize_attempt(db, row, current_user.user_id) for row in rows]


@router.get("/attempts/{attempt_id}", response_model=SpeakingAttemptResponse)
@limiter.limit("60/minute")
def get_attempt(
    request: Request,
    attempt_id: uuid.UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> SpeakingAttemptResponse:
    attempt = (
        db.query(SpeakingAttempt)
        .filter(SpeakingAttempt.id == attempt_id, SpeakingAttempt.user_id == current_user.user_id)
        .first()
    )
    if not attempt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Speaking attempt not found.")
    return _serialize_attempt(db, attempt, current_user.user_id)


@router.get("/attempts/{attempt_id}/media-url")
@limiter.limit("30/minute")
def get_attempt_media_url(
    request: Request,
    attempt_id: uuid.UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> dict:
    attempt = (
        db.query(SpeakingAttempt)
        .filter(SpeakingAttempt.id == attempt_id, SpeakingAttempt.user_id == current_user.user_id)
        .first()
    )
    if not attempt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Speaking attempt not found.")
    bucket = "audio-recordings" if attempt.media_type == "audio" else "video-recordings"
    signed_url = StorageService(settings).create_signed_url(bucket, attempt.storage_path, expires_in=180)
    return {"signed_url": signed_url, "expires_in_seconds": 180}


@router.delete("/attempts/{attempt_id}")
@limiter.limit("20/minute")
def delete_attempt(
    request: Request,
    attempt_id: uuid.UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> dict:
    speech_service.delete_speaking_attempt(db, settings, current_user.user_id, attempt_id)
    return {"message": "Recording deleted permanently"}
