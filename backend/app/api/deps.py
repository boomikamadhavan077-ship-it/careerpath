from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import AuthenticatedUser, verify_supabase_token
from app.database.session import get_db

bearer_scheme = HTTPBearer(auto_error=True)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> AuthenticatedUser:
    """Validate Bearer JWT and return the authenticated user identity."""
    return verify_supabase_token(credentials.credentials, settings)


def get_db_session(db: Session = Depends(get_db)) -> Session:
    return db
