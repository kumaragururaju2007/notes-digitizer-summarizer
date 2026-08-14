import re
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, field_validator

EMAIL_REGEX = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

def validate_email_str(v: str) -> str:
    if not v or not isinstance(v, str):
        raise ValueError('Please enter a valid email address.')
    v_clean = v.strip().lower()
    if not re.match(EMAIL_REGEX, v_clean):
        raise ValueError('Please enter a valid email address (e.g. student@notewise.ai).')
    return v_clean

class UserRegister(BaseModel):
    name: str
    email: str
    password: str
    confirm_password: str
    college: Optional[str] = None
    student_id: Optional[str] = None

    @field_validator('name')
    def validate_name(cls, v):
        if not v or not v.strip():
            raise ValueError('Please enter your full name.')
        return v.strip()

    @field_validator('email')
    def validate_email(cls, v):
        return validate_email_str(v)

    @field_validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long.')
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter.')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter.')
        if not re.search(r'[0-9]', v):
            raise ValueError('Password must contain at least one number.')
        return v

class UserLogin(BaseModel):
    email: str
    password: str
    remember_me: Optional[bool] = False

    @field_validator('email')
    def validate_email(cls, v):
        return validate_email_str(v)

class ForgotPasswordRequest(BaseModel):
    email: str

    @field_validator('email')
    def validate_email(cls, v):
        return validate_email_str(v)

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str
    confirm_password: str

    @field_validator('new_password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long.')
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter.')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter.')
        if not re.search(r'[0-9]', v):
            raise ValueError('Password must contain at least one number.')
        return v

from pydantic import BaseModel, ConfigDict, field_validator

class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    avatar: Optional[str] = "🎓"
    streak_days: Optional[int] = 0
    college: Optional[str] = None
    student_id: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class AuthResponse(BaseModel):
    authenticated: bool
    user: UserResponse
    token: Optional[str] = None
    message: Optional[str] = None
