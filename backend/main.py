"""
Main FastAPI application for authentication and user management.
Provides endpoints for user registration, email verification,
login, logout, and JWT authentication.
"""

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer

from routes import auth, chat
from services.auth_db import AuthDBService

load_dotenv()

auth_db_service = AuthDBService()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def create_app() -> FastAPI:
    """Create and return a FastAPI application with common configuration."""
    application = FastAPI()
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    return application


app = create_app()

@app.get("/")
def read_root():
    """Root endpoint. Returns a welcome message."""
    return {"message": "Welcome to PACE bot!"}

app.include_router(chat.router, prefix="/api/chat", tags=["chat"])
app.include_router(auth.router, prefix="/auth", tags=["auth"])
