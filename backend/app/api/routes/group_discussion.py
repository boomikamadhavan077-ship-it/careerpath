from typing import List, Optional

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.rate_limit import limiter
from app.core.security import AuthenticatedUser
from app.models.communication import GDAttempt, GDTopic
from app.schemas.communication import GDAttemptCreateRequest, GDAttemptResponse, GDTopicResponse
from app.services import gd_service

router = APIRouter(prefix="/gd", tags=["Group Discussion"])


@router.get("/topics", response_model=List[GDTopicResponse])
@limiter.limit("60/minute")
def list_gd_topics(
    request: Request,
    category: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[GDTopicResponse]:
    gd_service.ensure_gd_topics_seeded(db)
    q = db.query(GDTopic)
    if category:
        q = q.filter(GDTopic.category == category)
    if difficulty:
        q = q.filter(GDTopic.difficulty == difficulty)
    return [GDTopicResponse.model_validate(t) for t in q.all()]


@router.post("/attempts", response_model=GDAttemptResponse)
@limiter.limit("20/minute")
def submit_gd_attempt(
    request: Request,
    payload: GDAttemptCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> GDAttemptResponse:
    attempt = gd_service.create_gd_attempt(db, current_user.user_id, payload)
    return GDAttemptResponse.model_validate(attempt)


@router.get("/attempts", response_model=List[GDAttemptResponse])
@limiter.limit("60/minute")
def list_gd_attempts(
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[GDAttemptResponse]:
    rows = (
        db.query(GDAttempt)
        .filter(GDAttempt.user_id == current_user.user_id)
        .order_by(GDAttempt.created_at.desc())
        .all()
    )
    return [GDAttemptResponse.model_validate(r) for r in rows]
