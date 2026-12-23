from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.rate_limit import limiter
from app.core.security import AuthenticatedUser
from app.models.learning import AptitudeCategory, AptitudeQuestion, AptitudeTopic, TestAttempt
from app.schemas.learning import (
    AptitudeCategoryResponse,
    AptitudeQuestionPublic,
    AptitudeTestSubmitRequest,
    AptitudeTestSubmitResponse,
    AptitudeTopicResponse,
    TestAttemptSummary,
)
from app.services import aptitude_service

router = APIRouter(prefix="/aptitude", tags=["Aptitude Preparation"])


@router.get("/categories", response_model=List[AptitudeCategoryResponse])
@limiter.limit("60/minute")
def list_categories(
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[AptitudeCategoryResponse]:
    aptitude_service.ensure_aptitude_seeded(db)
    return [AptitudeCategoryResponse.model_validate(c) for c in db.query(AptitudeCategory).all()]


@router.get("/topics", response_model=List[AptitudeTopicResponse])
@limiter.limit("60/minute")
def list_topics(
    request: Request,
    category_id: Optional[uuid.UUID] = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[AptitudeTopicResponse]:
    aptitude_service.ensure_aptitude_seeded(db)
    q = db.query(AptitudeTopic)
    if category_id:
        q = q.filter(AptitudeTopic.category_id == category_id)
    return [AptitudeTopicResponse.model_validate(t) for t in q.all()]


@router.get("/topics/{topic_id}/formula-sheet")
@limiter.limit("30/minute")
def download_formula_sheet(
    request: Request,
    topic_id: uuid.UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> Response:
    aptitude_service.ensure_aptitude_seeded(db)
    topic = db.query(AptitudeTopic).filter(AptitudeTopic.id == topic_id).first()
    if not topic:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found.")
    lines = [
        f"CAREERPATH FORMULA & CHEAT SHEET: {topic.title}",
        "=" * 55,
        "",
        "CONCEPT SUMMARY:",
        topic.concept_explanation,
        "",
        "IMPORTANT FORMULAS:",
        *[f"• {f}" for f in topic.important_formulas],
        "",
        "CHEAT SHEET TIPS:",
        topic.cheat_sheet_summary,
    ]
    return Response(
        content="\n".join(lines).encode("utf-8"),
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{topic.slug}_formulas.txt"'},
    )


@router.get("/questions", response_model=List[AptitudeQuestionPublic])
@limiter.limit("60/minute")
def list_questions(
    request: Request,
    topic_id: Optional[uuid.UUID] = Query(default=None),
    company_tag: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=50),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[AptitudeQuestionPublic]:
    aptitude_service.ensure_aptitude_seeded(db)
    q = db.query(AptitudeQuestion)
    if topic_id:
        q = q.filter(AptitudeQuestion.topic_id == topic_id)
    if company_tag:
        q = q.filter(AptitudeQuestion.company_tag == company_tag)
    if difficulty:
        q = q.filter(AptitudeQuestion.difficulty == difficulty)
    return [AptitudeQuestionPublic.model_validate(item) for item in q.limit(limit).all()]


@router.post("/tests/submit", response_model=AptitudeTestSubmitResponse)
@limiter.limit("30/minute")
def submit_test(
    request: Request,
    payload: AptitudeTestSubmitRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> AptitudeTestSubmitResponse:
    return aptitude_service.submit_aptitude_test(db, current_user.user_id, payload)


@router.get("/history", response_model=List[TestAttemptSummary])
@limiter.limit("60/minute")
def list_test_history(
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[TestAttemptSummary]:
    rows = (
        db.query(TestAttempt)
        .filter(TestAttempt.user_id == current_user.user_id)
        .order_by(TestAttempt.created_at.desc())
        .limit(30)
        .all()
    )
    return [TestAttemptSummary.model_validate(r) for r in rows]
