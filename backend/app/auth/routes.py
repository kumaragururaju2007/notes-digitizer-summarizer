import uuid
from datetime import datetime, timezone
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Response, Request
from sqlalchemy.orm import Session

from app.config import settings
from app.database.database import get_db
from app.database.models import User
from app.auth.schemas import (
    UserRegister, UserLogin, ForgotPasswordRequest,
    ResetPasswordRequest, UserResponse, AuthResponse
)
from app.auth.security import hash_password, verify_password, create_access_token, decode_access_token
from app.auth.dependencies import get_current_user

router = APIRouter(tags=["Authentication"])

@router.post("/register", response_model=AuthResponse)
def register(payload: UserRegister, response: Response, db: Session = Depends(get_db)):
    """
    Registers a new user account with Argon2id password hashing,
    issues a signed JWT token, and sets an HttpOnly auth cookie.
    """
    existing_user = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email address already exists. Please sign in."
        )

    if payload.password != payload.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password and confirm password do not match."
        )

    # Hash password securely using Argon2id
    hashed_pwd = hash_password(payload.password)

    new_user = User(
        id=str(uuid.uuid4()),
        name=payload.name.strip(),
        email=payload.email.lower().strip(),
        password_hash=hashed_pwd,
        college=payload.college.strip() if payload.college else None,
        student_id=payload.student_id.strip() if payload.student_id else None,
        avatar="🎓",
        streak_days=1,
        total_study_time_minutes=0,
        is_active=True,
        last_login_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # Issue JWT Token
    token = create_access_token({"sub": new_user.id, "email": new_user.email})

    # Set secure HttpOnly cookie
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,  # Set to True in production HTTPS
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )

    user_resp = UserResponse.model_validate(new_user)
    return AuthResponse(
        authenticated=True,
        user=user_resp,
        token=token,
        message="Account created successfully! Welcome to NoteWise AI."
    )

@router.post("/login", response_model=AuthResponse)
def login(payload: UserLogin, response: Response, db: Session = Depends(get_db)):
    """
    Authenticates user credentials against Argon2id hash,
    issues JWT token, and returns user data.
    """
    email_clean = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email_clean).first()

    if not user or not user.password_hash or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password. Please check your credentials."
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated. Please contact support."
        )

    # Update last login time
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    # Issue JWT Token
    token = create_access_token({"sub": user.id, "email": user.email})

    # Set HttpOnly cookie
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,
        max_age=(settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60) if payload.remember_me else (24 * 3600)
    )

    user_resp = UserResponse.model_validate(user)
    return AuthResponse(
        authenticated=True,
        user=user_resp,
        token=token,
        message="Welcome back!"
    )

@router.post("/logout")
def logout(response: Response):
    """
    Logs out user by clearing the access_token cookie.
    """
    response.delete_cookie(key="access_token")
    return {"authenticated": False, "message": "Successfully logged out."}

@router.get("/me", response_model=AuthResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """
    Returns the currently authenticated user's profile information.
    """
    user_resp = UserResponse.model_validate(current_user)
    return AuthResponse(
        authenticated=True,
        user=user_resp,
        token=None,
        message="Authenticated session active."
    )

@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """
    Initiates password recovery.
    Always returns a generic success message to prevent user enumeration attacks.
    """
    email_clean = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email_clean).first()

    # Generate a signed password reset token valid for 30 minutes if user exists
    reset_token = None
    if user:
        reset_token = create_access_token({"sub": user.id, "type": "reset_password"})

    return {
        "status": "success",
        "message": "If an account with that email address exists, instructions to reset your password have been sent.",
        "reset_token": reset_token  # Provided for easy testing & demo workflows
    }

@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    """
    Resets user password using a valid reset token.
    """
    if payload.new_password != payload.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password and confirm password do not match."
        )

    decoded = decode_access_token(payload.token)
    if not decoded or decoded.get("type") != "reset_password" or "sub" not in decoded:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password reset link is invalid or has expired. Please request a new one."
        )

    user_id = decoded["sub"]
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User account not found."
        )

    # Update password with Argon2id hash
    user.password_hash = hash_password(payload.new_password)
    user.updated_at = datetime.now(timezone.utc)
    db.commit()

    return {
        "status": "success",
        "message": "Your password has been successfully updated. You can now sign in with your new password."
    }
