from datetime import date
from typing import Any, Dict, Optional
import uuid

from sqlalchemy.orm import Session

from app.models.placement import ActivityHistory, DailyGoal


def record_activity(
    db: Session,
    *,
    user_id: uuid.UUID,
    module: str,
    action: str,
    reference_id: Optional[uuid.UUID] = None,
    score: Optional[int] = None,
    duration_seconds: int = 0,
    metadata: Optional[Dict[str, Any]] = None,
) -> ActivityHistory:
    """Persist a real user activity event and increment today's goal minutes if applicable."""
    event = ActivityHistory(
        user_id=user_id,
        module=module,
        action=action,
        reference_id=reference_id,
        score=score,
        duration_seconds=max(0, duration_seconds),
        metadata_json=metadata or {},
    )
    db.add(event)

    if duration_seconds > 0:
        today = date.today()
        goals = (
            db.query(DailyGoal)
            .filter(DailyGoal.user_id == user_id, DailyGoal.goal_date == today)
            .all()
        )
        added_mins = max(1, duration_seconds // 60)
        for goal in goals:
            goal.completed_minutes += added_mins
            if goal.completed_minutes >= goal.target_minutes:
                goal.is_completed = True

    db.commit()
    db.refresh(event)
    return event
