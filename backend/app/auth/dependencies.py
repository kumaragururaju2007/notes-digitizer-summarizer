from typing import Optional
from fastapi import Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import User
from app.auth.security import decode_access_token

def extract_token_from_request(request: Request) -> Optional[str]:
    """Extract JWT token from Authorization header or access_token cookie."""
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        return auth_header.split(" ")[1]
    
    cookie_token = request.cookies.get("access_token")
    if cookie_token:
        return cookie_token
        
    return None

def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Dependency that returns the authenticated User or raises 401 Unauthorized."""
    token = extract_token_from_request(request)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in."
        )

    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid. Please sign in again."
        )

    user_id = payload["sub"]
    user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or inactive. Please sign in again."
        )

    return user

def get_current_user_optional(request: Request, db: Session = Depends(get_db)) -> Optional[User]:
    """Dependency that returns User if authenticated, otherwise returns None without throwing."""
    try:
        return get_current_user(request, db)
    except HTTPException:
        return None
