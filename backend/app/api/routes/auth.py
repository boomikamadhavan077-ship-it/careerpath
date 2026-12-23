import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.config import Settings, get_settings
from app.core.rate_limit import limiter
from app.core.security import AuthenticatedUser
from app.models.communication import SpeakingAttempt
from app.models.placement import Resume
from app.models.profile import Profile
from app.services.storage_service import StorageService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/me")
@limiter.limit("60/minute")
def get_me(
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    """Verify token validity and return current authenticated identity."""
    return {
        "user_id": str(current_user.user_id),
        "email": current_user.email,
    }


@router.delete("/account")
@limiter.limit("5/minute")
async def delete_account(
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> dict:
    """Delete all private storage objects, Postgres data, and Supabase Auth account."""
    storage = StorageService(settings)

    # Delete user's stored files before removing DB/Auth records
    user_resumes = db.query(Resume).filter(Resume.user_id == current_user.user_id).all()
    for res_obj in user_resumes:
        storage.delete_object("resumes", res_obj.storage_path)

    user_attempts = (
        db.query(SpeakingAttempt).filter(SpeakingAttempt.user_id == current_user.user_id).all()
    )
    for att_obj in user_attempts:
        bucket = "audio-recordings" if att_obj.media_type == "audio" else "video-recordings"
        storage.delete_object(bucket, att_obj.storage_path)

    has_supabase_admin = bool(
        settings.supabase_url
        and settings.supabase_service_role_key
        and "your-project-ref" not in settings.supabase_url
    )
    if settings.environment.lower() == "production" and not has_supabase_admin:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Account deletion is unavailable without configured authentication credentials.",
        )

    if has_supabase_admin:
        admin_url = f"{settings.supabase_url.rstrip('/')}/auth/v1/admin/users/{current_user.user_id}"
        key = settings.supabase_service_role_key.strip()
        headers = {
            "apikey": key,
            "Authorization": f"Bearer {key}",
        }

        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.delete(admin_url, headers=headers)

        if response.status_code not in (200, 204, 404):
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to delete authentication account. Please try again later.",
            )

    profile = db.query(Profile).filter(Profile.id == current_user.user_id).first()
    if profile:
        db.delete(profile)
        db.commit()

    return {"message": "Account deleted successfully"}
