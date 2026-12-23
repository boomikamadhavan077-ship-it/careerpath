from datetime import date
from typing import List
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.rate_limit import limiter
from app.core.security import AuthenticatedUser
from app.models.placement import ActivityHistory, DailyGoal
from app.schemas.placement import (
    ActivityHistoryResponse,
    DailyGoalCreateRequest,
    DailyGoalResponse,
    DailyGoalUpdateRequest,
)
from app.services import progress_service

router = APIRouter(prefix="/progress", tags=["Personal Progress Dashboard"])


@router.get("/dashboard")
@limiter.limit("60/minute")
def get_dashboard(
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict:
    return progress_service.get_dashboard_summary(db, current_user.user_id)


@router.get("/activity", response_model=List[ActivityHistoryResponse])
@limiter.limit("60/minute")
def get_activity_history(
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[ActivityHistoryResponse]:
    rows = (
        db.query(ActivityHistory)
        .filter(ActivityHistory.user_id == current_user.user_id)
        .order_by(ActivityHistory.created_at.desc())
        .limit(50)
        .all()
    )
    return [ActivityHistoryResponse.model_validate(r) for r in rows]


@router.post("/goals", response_model=DailyGoalResponse)
@limiter.limit("30/minute")
def create_daily_goal(
    request: Request,
    payload: DailyGoalCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> DailyGoalResponse:
    goal = DailyGoal(
        user_id=current_user.user_id,
        goal_date=payload.goal_date or date.today(),
        target_minutes=payload.target_minutes,
        goal_title=payload.goal_title.strip(),
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return DailyGoalResponse.model_validate(goal)


@router.patch("/goals/{goal_id}", response_model=DailyGoalResponse)
@limiter.limit("30/minute")
def update_daily_goal(
    request: Request,
    goal_id: uuid.UUID,
    payload: DailyGoalUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> DailyGoalResponse:
    goal = (
        db.query(DailyGoal)
        .filter(DailyGoal.id == goal_id, DailyGoal.user_id == current_user.user_id)
        .first()
    )
    if not goal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found.")
    if payload.completed_minutes is not None:
        goal.completed_minutes = payload.completed_minutes
        if goal.completed_minutes >= goal.target_minutes:
            goal.is_completed = True
    if payload.is_completed is not None:
        goal.is_completed = payload.is_completed
    db.commit()
    db.refresh(goal)
    return DailyGoalResponse.model_validate(goal)
