from typing import List
import uuid

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.rate_limit import limiter
from app.core.security import AuthenticatedUser
from app.models.learning import DSAProgress, DSATopic
from app.schemas.learning import DSAProgressUpdateRequest, DSATopicResponse
from app.services import dsa_service

router = APIRouter(prefix="/dsa", tags=["DSA Visual Learning"])


@router.get("/topics", response_model=List[DSATopicResponse])
@limiter.limit("60/minute")
def list_dsa_topics(
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[DSATopicResponse]:
    dsa_service.ensure_dsa_seeded(db)
    topics = db.query(DSATopic).order_by(DSATopic.order_index.asc()).all()
    progress_map = {
        p.topic_id: p
        for p in db.query(DSAProgress).filter(DSAProgress.user_id == current_user.user_id).all()
    }
    res = []
    for t in topics:
        item = DSATopicResponse.model_validate(t)
        if t.id in progress_map:
            item.status = progress_map[t.id].status
            item.notes = progress_map[t.id].notes
        res.append(item)
    return res


@router.patch("/progress/{topic_id}")
@limiter.limit("30/minute")
def update_topic_progress(
    request: Request,
    topic_id: uuid.UUID,
    payload: DSAProgressUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict:
    progress = dsa_service.update_dsa_progress(db, current_user.user_id, topic_id, payload)
    return {"topic_id": str(progress.topic_id), "status": progress.status, "notes": progress.notes}
