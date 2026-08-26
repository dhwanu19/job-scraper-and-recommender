"""Service for handling authentication database interactions."""

import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple
from uuid import UUID, uuid4

import jwt
from dotenv import load_dotenv
from email_validator import EmailNotValidError, validate_email
from fastapi import HTTPException
from passlib.context import CryptContext
from sqlalchemy import Boolean, Column, DateTime, String, create_engine
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base, sessionmaker

class AuthDBService:
    """Handles authentication database operations and JWT management."""

    def __init__(self):
        """Initialize the AuthDBService with database connection, models, and JWT settings."""
        load_dotenv()

        self.jwt_access_secret = os.getenv("JWT_ACCESS_SECRET")
        self.jwt_refresh_secret = os.getenv("JWT_REFRESH_SECRET")
        self.access_token_expiry = int(str(os.getenv("ACCESS_TOKEN_EXPIRY", "15")))
        self.refresh_token_expiry = int(str(os.getenv("REFRESH_TOKEN_EXPIRY", "7")))

        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

        self.database_url = os.getenv("DATABASE_URL")
        self.engine = create_engine(self.database_url)
        self.SessionLocal = sessionmaker(
            autocommit=False, autoflush=False, bind=self.engine
        )
        self.Base = declarative_base()

        class User(self.Base):
            """User model for authentication."""

            __tablename__ = "users"

            id = Column(UUID(as_uuid=True), primary_key=True, index=True, default=uuid4)
            email = Column(String, unique=True, index=True, nullable=False)
            password = Column(String, nullable=False)  # Hashed password
            is_verified = Column(Boolean, default=False)
            email_verification_token = Column(String, nullable=True)
            refresh_token = Column(String, nullable=True)
            reset_password_token = Column(String, nullable=True)
            reset_password_expires = Column(DateTime(timezone=True), nullable=True)

        self.UserModel = User
        self.Base.metadata.create_all(bind=self.engine)


    def get_db(self):
        """Creates and yields a database session dependency for FastAPI."""
        db_session = self.SessionLocal()
        try:
            yield db_session
        finally:
            db_session.close()

    def hash_password(self, password: str) -> str:
        """Hashes a password using bcrypt."""
        return self.pwd_context.hash(password)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verifies a password against its hashed version."""
        return self.pwd_context.verify(plain_password, hashed_password)

    def create_jwt(self, user_id: UUID, is_access_token: bool = True) -> str:
        """Create a JWT for the given user ID.

        Args:
            user_id: User UUID to encode in token
            is_access_token: If True, creates access token, otherwise refresh token

        Returns:
            JWT token string
        """
        if is_access_token:
            expiry = datetime.now(timezone.utc) + timedelta(
                minutes=self.access_token_expiry
            )
            secret = self.jwt_access_secret
        else:
            # Convert days to minutes for refresh token
            expiry = datetime.now(timezone.utc) + timedelta(
                days=self.refresh_token_expiry
            )
            secret = self.jwt_refresh_secret

        return jwt.encode(
            {"user_id": str(user_id), "exp": expiry}, secret, algorithm="HS256"
        )

    def decode_jwt(self, token: str, is_access_token: bool = True) -> Dict[str, Any]:
        """Decodes and validates a JWT token.

        Args:
            token: JWT token to decode
            is_access_token: If True, validates as access token, otherwise as refresh token

        Returns:
            Decoded payload

        Raises:
            HTTPException: For invalid or expired tokens
        """
        try:
            secret = (
                self.jwt_access_secret if is_access_token else self.jwt_refresh_secret
            )
            return jwt.decode(token, secret, algorithms=["HS256"])
        except Exception as exc:
            raise HTTPException(status_code=401, detail="Invalid token") from exc

    def token_to_user_id(self, jwt_token: str) -> str:
        """
        Decode a JWT token and extract the user ID.

        Args:
            jwt_token (str): The JWT access token.

        Returns:
            str: The extracted user ID.

        Raises:
            HTTPException: If token is invalid or expired.
        """
        try:
            payload = jwt.decode(
                jwt_token, self.jwt_access_secret, algorithms=["HS256"]
            )
            user_id = payload.get("user_id")
            if not user_id:
                raise HTTPException(
                    status_code=401, detail="Invalid token: missing user_id"
                )
            return user_id
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token expired")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid token")

    def validate_email_format(self, email: str) -> bool:
        """Validates email format.

        Args:
            email: Email address to validate

        Returns:
            True if valid

        Raises:
            HTTPException: If email format is invalid
        """
        try:
            validate_email(email)
            return True
        except EmailNotValidError as exc:
            raise HTTPException(status_code=400, detail="Invalid email format") from exc

    def get_user_by_email(self, email: str) -> Optional[Any]:
        """Fetches a user by email.

        Args:
            email: Email to search for

        Returns:
            User object if found, None otherwise
        """
        db_session = self.SessionLocal()
        try:
            return (
                db_session.query(self.UserModel)
                .filter(self.UserModel.email == email)
                .first()
            )
        finally:
            db_session.close()

    def register_user(self, email: str, password: str) -> Tuple[UUID, str]:
        """Registers a new user with email validation.

        Args:
            email: User's email
            password: User's plain text password

        Returns:
            Tuple of (user_id, verification_token)

        Raises:
            HTTPException: If email already exists
        """
        # Validate email format
        self.validate_email_format(email)

        db_session = self.SessionLocal()
        try:
            # Check if user already exists
            existing_user = (
                db_session.query(self.UserModel)
                .filter(self.UserModel.email == email)
                .first()
            )

            if existing_user:
                raise HTTPException(status_code=400, detail="Email already registered")

            verification_token = secrets.token_urlsafe(32)
            hashed_password = self.hash_password(password)

            new_user = self.UserModel(
                email=email,
                password=hashed_password,
                is_verified=False,
                email_verification_token=verification_token,
            )

            db_session.add(new_user)
            db_session.commit()
            db_session.refresh(new_user)

            return new_user.id, verification_token
        finally:
            db_session.close()

    def verify_email(self, token: str, email: str) -> bool:
        """Verifies a user's email using a token.

        Args:
            token: Verification token
            email: User's email

        Returns:
            True if verification successful

        Raises:
            HTTPException: If verification fails
        """
        db_session = self.SessionLocal()
        try:
            user = (
                db_session.query(self.UserModel)
                .filter(
                    self.UserModel.email == email,
                    self.UserModel.email_verification_token == token,
                )
                .first()
            )

            if not user:
                raise HTTPException(status_code=400, detail="Invalid or expired token")

            user.is_verified = True
            user.email_verification_token = None
            db_session.commit()

            return True
        finally:
            db_session.close()

    def login_user(self, email: str, password: str) -> Dict[str, str]:
        """Authenticates user and generates JWT tokens.

        Args:
            email: User's email
            password: User's plain text password

        Returns:
            Dict with access_token and refresh_token

        Raises:
            HTTPException: For invalid credentials or unverified email
        """
        db_session = self.SessionLocal()
        try:
            user = (
                db_session.query(self.UserModel)
                .filter(self.UserModel.email == email)
                .first()
            )

            if not user or not self.verify_password(password, user.password):
                raise HTTPException(status_code=400, detail="Invalid credentials")

            if not user.is_verified:
                raise HTTPException(
                    status_code=400, detail="Email is not verified. Please verify email"
                )

            # Generate tokens
            access_token = self.create_jwt(user.id, is_access_token=True)
            refresh_token = self.create_jwt(user.id, is_access_token=False)

            # Store refresh token
            user.refresh_token = refresh_token
            db_session.commit()

            return {"access_token": access_token, "refresh_token": refresh_token}
        finally:
            db_session.close()

    def logout_user(self, user_id: UUID) -> bool:
        """Logs out a user by invalidating their refresh token.

        Args:
            user_id: User's UUID

        Returns:
            True if successful

        Raises:
            HTTPException: If user not found
        """
        db_session = self.SessionLocal()
        try:
            user = (
                db_session.query(self.UserModel)
                .filter(self.UserModel.id == user_id)
                .first()
            )

            if not user:
                raise HTTPException(status_code=404, detail="User not found")

            user.refresh_token = None
            db_session.commit()

            return True
        finally:
            db_session.close()

    def request_password_reset(self, email: str) -> Optional[str]:
        """Creates a password reset token for a user.

        Args:
            email: User's email

        Returns:
            Reset token if successful, None if user not found

        Raises:
            HTTPException: If email doesn't exist
        """
        db_session = self.SessionLocal()
        try:
            user = (
                db_session.query(self.UserModel)
                .filter(self.UserModel.email == email)
                .first()
            )

            if not user:
                raise HTTPException(status_code=400, detail="Invalid email")

            reset_token = secrets.token_urlsafe(32)
            user.reset_password_token = reset_token
            user.reset_password_expires = datetime.now(timezone.utc) + timedelta(
                minutes=15
            )
            db_session.commit()

            return reset_token
        finally:
            db_session.close()

    def reset_password(self, email: str, new_password: str) -> bool:
        """Resets a user's password if reset token is valid.

        Args:
            email: User's email
            new_password: New plain text password

        Returns:
            True if successful

        Raises:
            HTTPException: If reset fails
        """
        db_session = self.SessionLocal()
        try:
            user = (
                db_session.query(self.UserModel)
                .filter(self.UserModel.email == email)
                .first()
            )

            if not user:
                raise HTTPException(status_code=400, detail="Invalid email")

            #  can't compare offset-naive and offset-aware datetimes
            if user.reset_password_expires < datetime.now(timezone.utc):
                raise HTTPException(
                    status_code=400, detail="Password reset link has expired"
                )

            user.password = self.hash_password(new_password)
            user.reset_password_token = None
            user.reset_password_expires = None
            db_session.commit()

            return True
        finally:
            db_session.close()

    def validate_reset_token(self, token: str, email: str) -> bool:
        """Validates that a reset token is valid and not expired.

        Args:
            token: Reset token
            email: User's email

        Returns:
            True if token is valid

        Raises:
            HTTPException: If token is invalid or expired
        """
        db_session = self.SessionLocal()
        try:
            user = (
                db_session.query(self.UserModel)
                .filter(
                    self.UserModel.email == email,
                    self.UserModel.reset_password_token == token,
                )
                .first()
            )

            if not user:
                raise HTTPException(status_code=400, detail="Invalid reset token")

            if user.reset_password_expires < datetime.now(timezone.utc):
                raise HTTPException(status_code=400, detail="Reset token has expired")

            return True
        finally:
            db_session.close()

    def delete_account(self, email: str, password: str) -> UUID:
        """Deletes a user account after verifying credentials.

        Args:
            email: User's email
            password: User's plain text password

        Returns:
            User's UUID if successful

        Raises:
            HTTPException: If credentials are invalid
        """
        db_session = self.SessionLocal()
        try:
            user = (
                db_session.query(self.UserModel)
                .filter(self.UserModel.email == email)
                .first()
            )

            if not user or not self.verify_password(password, user.password):
                raise HTTPException(status_code=400, detail="Invalid credentials")

            user_id = user.id
            db_session.delete(user)
            db_session.commit()

            return user_id
        finally:
            db_session.close()
