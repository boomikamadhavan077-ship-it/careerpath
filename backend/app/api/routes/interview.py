from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.rate_limit import limiter
from app.core.security import AuthenticatedUser
from app.models.placement import InterviewAttempt, InterviewQuestion
from app.schemas.placement import (
    InterviewAnswerSubmitRequest,
    InterviewAttemptResponse,
    InterviewQuestionResponse,
    MockInterviewCreateRequest,
    MockInterviewResponse,
)
from app.services import interview_service

router = APIRouter(prefix="/interview", tags=["Interview Preparation"])


@router.get("/questions", response_model=List[InterviewQuestionResponse])
@limiter.limit("60/minute")
def list_questions(
    request: Request,
    category: Optional[str] = Query(default=None),
    role: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    limit: int = Query(default=25, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[InterviewQuestionResponse]:
    interview_service.ensure_interview_questions_seeded(db)
    query = db.query(InterviewQuestion)
    if category:
        query = query.filter(InterviewQuestion.category == category)
    if role:
        query = query.filter(InterviewQuestion.role == role)
    if difficulty:
        query = query.filter(InterviewQuestion.difficulty == difficulty)
    rows = query.offset(offset).limit(limit).all()
    return [InterviewQuestionResponse.model_validate(r) for r in rows]


@router.post("/mock", response_model=MockInterviewResponse)
@limiter.limit("20/minute")
def start_mock_interview(
    request: Request,
    payload: MockInterviewCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> MockInterviewResponse:
    session_obj = interview_service.create_mock_interview(db, current_user.user_id, payload)
    return MockInterviewResponse.model_validate(session_obj)


@router.post("/mock/{mock_id}/answer", response_model=InterviewAttemptResponse)
@limiter.limit("30/minute")
def submit_mock_answer(
    request: Request,
    mock_id: uuid.UUID,
    payload: InterviewAnswerSubmitRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> InterviewAttemptResponse:
    attempt = interview_service.submit_interview_answer(
        db=db,
        user_id=current_user.user_id,
        payload=payload,
        mock_interview_id=mock_id,
    )
    return InterviewAttemptResponse.model_validate(attempt)


@router.post("/project-practice", response_model=InterviewAttemptResponse)
@limiter.limit("30/minute")
def submit_project_practice(
    request: Request,
    payload: InterviewAnswerSubmitRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> InterviewAttemptResponse:
    attempt = interview_service.submit_interview_answer(
        db=db,
        user_id=current_user.user_id,
        payload=payload,
        mock_interview_id=None,
    )
    return InterviewAttemptResponse.model_validate(attempt)


@router.get("/history", response_model=List[InterviewAttemptResponse])
@limiter.limit("60/minute")
def list_interview_history(
    request: Request,
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[InterviewAttemptResponse]:
    rows = (
        db.query(InterviewAttempt)
        .filter(InterviewAttempt.user_id == current_user.user_id)
        .order_by(InterviewAttempt.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [InterviewAttemptResponse.model_validate(r) for r in rows]
