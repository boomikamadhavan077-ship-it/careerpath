from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.config import Settings, get_settings
from app.core.rate_limit import limiter
from app.core.security import AuthenticatedUser
from app.models.learning import (
    CodingProblem,
    CodingSubmission,
    LearningModule,
    ProgrammingLanguage,
    UserModuleProgress,
)
from app.schemas.learning import (
    CodingProblemResponse,
    CodingSubmissionCreateRequest,
    CodingSubmissionResponse,
    LearningModuleResponse,
    ProgrammingLanguageResponse,
)
from app.services import programming_service

router = APIRouter(prefix="/programming", tags=["Programming & Coding Sandbox"])


@router.get("/languages", response_model=List[ProgrammingLanguageResponse])
@limiter.limit("60/minute")
def list_languages(
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[ProgrammingLanguageResponse]:
    programming_service.ensure_programming_seeded(db)
    return [ProgrammingLanguageResponse.model_validate(lang) for lang in db.query(ProgrammingLanguage).all()]


@router.get("/modules", response_model=List[LearningModuleResponse])
@limiter.limit("60/minute")
def list_modules(
    request: Request,
    language_id: Optional[uuid.UUID] = Query(default=None),
    role: Optional[str] = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[LearningModuleResponse]:
    programming_service.ensure_programming_seeded(db)
    q = db.query(LearningModule).order_by(LearningModule.order_index.asc())
    if language_id:
        q = q.filter(LearningModule.language_id == language_id)

    completed_ids = {
        row.module_id
        for row in db.query(UserModuleProgress)
        .filter(UserModuleProgress.user_id == current_user.user_id, UserModuleProgress.is_completed.is_(True))
        .all()
    }

    modules = q.all()
    if role:
        modules = [m for m in modules if role in (m.role_tags or [])]

    result = []
    for mod in modules:
        item = LearningModuleResponse.model_validate(mod)
        item.is_completed = mod.id in completed_ids
        result.append(item)
    return result


@router.post("/modules/{module_id}/complete")
@limiter.limit("30/minute")
def complete_module(
    request: Request,
    module_id: uuid.UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict:
    programming_service.ensure_programming_seeded(db)
    programming_service.mark_module_completed(db, current_user.user_id, module_id)
    return {"message": "Lesson marked as completed"}


@router.get("/problems", response_model=List[CodingProblemResponse])
@limiter.limit("60/minute")
def list_coding_problems(
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[CodingProblemResponse]:
    programming_service.ensure_programming_seeded(db)
    return [CodingProblemResponse.model_validate(p) for p in db.query(CodingProblem).all()]


@router.post("/submissions", response_model=CodingSubmissionResponse)
@limiter.limit("10/minute")
def submit_coding_solution(
    request: Request,
    payload: CodingSubmissionCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> CodingSubmissionResponse:
    sub = programming_service.submit_code_to_judge0(db, settings, current_user.user_id, payload)
    return CodingSubmissionResponse.model_validate(sub)


@router.get("/submissions", response_model=List[CodingSubmissionResponse])
@limiter.limit("60/minute")
def list_submissions(
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[CodingSubmissionResponse]:
    rows = (
        db.query(CodingSubmission)
        .filter(CodingSubmission.user_id == current_user.user_id)
        .order_by(CodingSubmission.created_at.desc())
        .limit(20)
        .all()
    )
    return [CodingSubmissionResponse.model_validate(r) for r in rows]
