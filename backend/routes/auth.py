"""
Authentication routes for user management.
Provides endpoints for user registration, email verification,
login, logout, and JWT authentication.
"""

import os
from email.message import EmailMessage

import aiosmtplib
from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException
from models.auth import (AccountDeleteRequest, EmailRequest, LoginRequest,
                         LogoutRequest, PasswordResetRequest, RegisterRequest)
from services.auth_db import AuthDBService
from services.mongodb import MongoDBService

router = APIRouter()
mongodb_service = MongoDBService()
auth_db_service = AuthDBService()

load_dotenv()


async def send_email(to_email: str, subject: str, body: str):
    """Sends an email asynchronously using aiosmtplib."""
    message = EmailMessage()
    message["From"] = os.getenv("EMAIL_FROM")
    message["To"] = to_email
    message["Subject"] = subject
    message.set_content(body)

    await aiosmtplib.send(
        message,
        hostname=os.getenv("EMAIL_HOST"),
        port=int(os.getenv("EMAIL_PORT")),
        username=os.getenv("EMAIL_USER"),
        password=os.getenv("EMAIL_PASS"),
        start_tls=True,
    )


@router.post("/register")
async def register(
    data: RegisterRequest
):
    """Registers a new user with email validation and verification."""
    try:
        auth_db_service.validate_email_format(data.email)

        existing_user = auth_db_service.get_user_by_email(data.email)
        if existing_user:
            raise HTTPException(status_code=400, detail="Email already registered")

        user_id, verification_token = auth_db_service.register_user(
            data.email, data.password
        )

        verification_link = f"http://localhost:5173/verify-email?token={verification_token}&email={data.email}"

        await send_email(
            data.email,
            "Verify Your Email",
            f"Click here to verify your email: {verification_link}",
        )

        return {"message": "Registration successful. Please verify your email."}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Registration failed: {str(exc)}"
        ) from exc


@router.get("/verify-email")
async def verify_email(
    _token: str, email: str
):
    """Verifies a user's email using a token."""
    user = auth_db_service.get_user_by_email(email)
    if user is None:
        raise HTTPException(status_code=400, detail="Invalid or expired token")

    auth_db_service.verify_email(_token, email)
    return {"message": "Email verification successful"}


@router.post("/login")
async def login(data: LoginRequest):
    """Logs in a user and generates access and refresh tokens."""
    try:
        tokens = auth_db_service.login_user(data.email, data.password)
        return tokens
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Login failed: {str(exc)}"
        ) from exc


@router.post("/logout")
async def logout(data: LogoutRequest):
    """Logs out a user by invalidating their refresh token."""
    success = auth_db_service.logout_user(data.user_id)
    if success:
        return {"message": "Logged out successfully"}
    raise HTTPException(status_code=404, detail="User not found")


@router.post("/reset-password-req")
async def request_password_reset(
    data: EmailRequest
):
    """Sends request for password reset"""
    try:
        print("Requesting password reset")
        reset_token = auth_db_service.request_password_reset(data.email)

        reset_link = f"http://localhost:5173/reset-password?token={reset_token}&email={data.email}"

        print(reset_link)

        await send_email(
            data.email,
            "Reset Your Password",
            f"Click here to reset your password: {reset_link}",
        )

        return {
            "message": f"A password reset link has been sent to your email reset_token {reset_token}, email {data.email}, link {reset_link}"
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Password reset request failed: {str(exc)}"
        ) from exc


@router.post("/reset-password")
async def do_password_reset(
    data: PasswordResetRequest
):
    """Resets password given link has not expired"""
    try:
        auth_db_service.validate_reset_token(data.token, data.email)
        print("token good, resetting password")
        auth_db_service.reset_password(data.email, data.new_password)

        return {"message": "Password has been reset successfully."}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Password reset failed: {str(exc)}"
        ) from exc


@router.delete("/delete-account")
async def delete_account(
    data: AccountDeleteRequest
):
    """Delete account"""
    try:
        user_id = auth_db_service.delete_account(data.email, data.password)

        mongodb_service.delete_all_chats(str(user_id))

        return {"message": "Account successfully deleted."}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Account deletion failed: {str(exc)}"
        ) from exc


def decode_jwt(token: str, secret: str):
    """Decodes a JWT token."""
    return auth_db_service.decode_jwt(
        token, is_access_token=(secret == os.getenv("JWT_ACCESS_SECRET"))
    )
