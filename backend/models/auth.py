from pydantic import BaseModel, EmailStr

class RegisterRequest(BaseModel):
    """Request model for user registration."""

    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    """Request model for user login."""

    email: EmailStr
    password: str


class AccountDeleteRequest(BaseModel):
    """Request model for user login."""

    email: EmailStr
    password: str


class LogoutRequest(BaseModel):
    """Request model for user logout."""

    user_id: int


class PasswordResetRequest(BaseModel):
    """Request model for password reset."""

    email: EmailStr
    token: str
    new_password: str


class EmailRequest(BaseModel):
    """Request model for email."""

    email: EmailStr
