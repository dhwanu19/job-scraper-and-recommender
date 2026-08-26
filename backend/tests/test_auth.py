"""
Test suite for the AuthDBService module.
"""

import os
import uuid
import secrets
import pytest
from unittest.mock import patch, MagicMock, ANY
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
import jwt
from sqlalchemy.orm import Session

from services.auth_db import AuthDBService

TEST_EMAIL = "test@example.com"
TEST_PASSWORD = "securePassword123!"
TEST_UUID = uuid.uuid4()
TEST_TOKEN = "test_token"


@pytest.fixture
def auth_service():
    """Create an AuthDBService instance with mocked DB session"""
    with patch("services.auth_db.create_engine"), patch(
        "services.auth_db.sessionmaker"
    ), patch.dict(
        os.environ,
        {
            "JWT_ACCESS_SECRET": "test_access_secret",
            "JWT_REFRESH_SECRET": "test_refresh_secret",
            "ACCESS_TOKEN_EXPIRY": "15",
            "REFRESH_TOKEN_EXPIRY": "7",
            "DATABASE_URL": "sqlite:///:memory:",
        },
    ):
        service = AuthDBService()
        mock_session = MagicMock()
        service.SessionLocal = MagicMock(return_value=mock_session)
        return service


@pytest.fixture
def mock_user():
    """Creates a mock user object for testing"""
    mock_user = MagicMock()
    mock_user.id = TEST_UUID
    mock_user.email = TEST_EMAIL
    mock_user.password = "hashed_password"
    mock_user.is_verified = True
    mock_user.email_verification_token = None
    mock_user.refresh_token = None
    mock_user.reset_password_token = None
    mock_user.reset_password_expires = None
    return mock_user


def test_auth_service_init():
    """Test that AuthDBService initializes correctly"""
    with patch("services.auth_db.create_engine"), patch(
        "services.auth_db.sessionmaker"
    ), patch.dict(
        os.environ,
        {
            "JWT_ACCESS_SECRET": "test_access_secret",
            "JWT_REFRESH_SECRET": "test_refresh_secret",
            "ACCESS_TOKEN_EXPIRY": "15",
            "REFRESH_TOKEN_EXPIRY": "7",
            "DATABASE_URL": "sqlite:///:memory:",
        },
    ):
        service = AuthDBService()
        assert service.jwt_access_secret == "test_access_secret"
        assert service.jwt_refresh_secret == "test_refresh_secret"
        assert service.access_token_expiry == 15
        assert service.refresh_token_expiry == 7
        assert service.database_url == "sqlite:///:memory:"


def test_get_db(auth_service):
    """Test the get_db method yields a session and closes it afterward"""
    session_generator = auth_service.get_db()
    session = next(session_generator)
    
    assert session is auth_service.SessionLocal()
    
    try:
        next(session_generator)
    except StopIteration:
        pass
    
    session.close.assert_called_once()


def test_password_hashing(auth_service):
    """Test password hashing and verification"""
    hashed = auth_service.hash_password(TEST_PASSWORD)
    assert hashed != TEST_PASSWORD
    assert auth_service.verify_password(TEST_PASSWORD, hashed)
    assert not auth_service.verify_password("wrongpassword", hashed)


def test_create_jwt_access_token(auth_service):
    """Test creating an access JWT token"""
    token = auth_service.create_jwt(TEST_UUID, is_access_token=True)
    assert isinstance(token, str)
    
    payload = jwt.decode(token, "test_access_secret", algorithms=["HS256"])
    assert payload["user_id"] == str(TEST_UUID)
    assert "exp" in payload


def test_create_jwt_refresh_token(auth_service):
    """Test creating a refresh JWT token"""
    token = auth_service.create_jwt(TEST_UUID, is_access_token=False)
    assert isinstance(token, str)
    
    payload = jwt.decode(token, "test_refresh_secret", algorithms=["HS256"])
    assert payload["user_id"] == str(TEST_UUID)
    assert "exp" in payload


def test_decode_jwt_valid_access_token(auth_service):
    """Test decoding a valid access token"""
    expiry = datetime.now(timezone.utc) + timedelta(minutes=15)
    token = jwt.encode(
        {"user_id": str(TEST_UUID), "exp": expiry},
        "test_access_secret",
        algorithm="HS256"
    )
    
    payload = auth_service.decode_jwt(token, is_access_token=True)
    assert payload["user_id"] == str(TEST_UUID)


def test_decode_jwt_valid_refresh_token(auth_service):
    """Test decoding a valid refresh token"""
    expiry = datetime.now(timezone.utc) + timedelta(days=7)
    token = jwt.encode(
        {"user_id": str(TEST_UUID), "exp": expiry},
        "test_refresh_secret",
        algorithm="HS256"
    )
    
    payload = auth_service.decode_jwt(token, is_access_token=False)
    assert payload["user_id"] == str(TEST_UUID)


def test_decode_jwt_invalid_token(auth_service):
    """Test decoding an invalid token"""
    with pytest.raises(HTTPException) as excinfo:
        auth_service.decode_jwt("invalid_token", is_access_token=True)
    assert excinfo.value.status_code == 401
    assert "Invalid token" in excinfo.value.detail


def test_decode_jwt_expired_token(auth_service):
    """Test decoding an expired token"""
    expiry = datetime.now(timezone.utc) - timedelta(minutes=1)
    token = jwt.encode(
        {"user_id": str(TEST_UUID), "exp": expiry},
        "test_access_secret",
        algorithm="HS256"
    )
    
    with pytest.raises(HTTPException) as excinfo:
        auth_service.decode_jwt(token, is_access_token=True)
    assert excinfo.value.status_code == 401


def test_token_to_user_id_valid(auth_service):
    """Test extracting user_id from a valid token"""
    expiry = datetime.now(timezone.utc) + timedelta(minutes=15)
    token = jwt.encode(
        {"user_id": str(TEST_UUID), "exp": expiry},
        "test_access_secret",
        algorithm="HS256"
    )
    
    user_id = auth_service.token_to_user_id(token)
    assert user_id == str(TEST_UUID)


def test_token_to_user_id_missing_id(auth_service):
    """Test handling a token without user_id"""
    expiry = datetime.now(timezone.utc) + timedelta(minutes=15)
    token = jwt.encode(
        {"exp": expiry},
        "test_access_secret",
        algorithm="HS256"
    )
    
    with pytest.raises(HTTPException) as excinfo:
        auth_service.token_to_user_id(token)
    assert excinfo.value.status_code == 401
    assert "missing user_id" in excinfo.value.detail


def test_token_to_user_id_expired(auth_service):
    """Test handling an expired token"""
    expiry = datetime.now(timezone.utc) - timedelta(minutes=1)
    token = jwt.encode(
        {"user_id": str(TEST_UUID), "exp": expiry},
        "test_access_secret",
        algorithm="HS256"
    )
    
    with pytest.raises(HTTPException) as excinfo:
        auth_service.token_to_user_id(token)
    assert excinfo.value.status_code == 401
    assert "expired" in excinfo.value.detail.lower()


def test_token_to_user_id_invalid(auth_service):
    """Test handling an invalid token"""
    with pytest.raises(HTTPException) as excinfo:
        auth_service.token_to_user_id("invalid_token")
    assert excinfo.value.status_code == 401
    assert "Invalid token" in excinfo.value.detail


def test_validate_email_format_valid(auth_service):
    """Test validating a valid email"""
    with patch("services.auth_db.validate_email") as mock_validate:
        assert auth_service.validate_email_format(TEST_EMAIL) is True
        mock_validate.assert_called_once_with(TEST_EMAIL)


def test_validate_email_format_invalid(auth_service):
    """Test validating an invalid email"""
    with pytest.raises(HTTPException) as excinfo:
        auth_service.validate_email_format("not_an_email")
    assert excinfo.value.status_code == 400
    assert "Invalid email format" in excinfo.value.detail


def test_get_user_by_email_found(auth_service, mock_user):
    """Test getting a user by email when found"""
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = mock_user
    
    user = auth_service.get_user_by_email(TEST_EMAIL)
    assert user is mock_user
    
    auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
    query_mock.filter.assert_called_once()
    filter_mock.first.assert_called_once()
    auth_service.SessionLocal().close.assert_called_once()
    auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
    query_mock.filter.assert_called_once()
    filter_mock.first.assert_called_once()
    auth_service.SessionLocal().close.assert_called_once()


def test_get_user_by_email_not_found(auth_service):
    """Test getting a user by email when not found"""
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = None
    
    user = auth_service.get_user_by_email(TEST_EMAIL)
    assert user is None
    
    auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
    query_mock.filter.assert_called_once()
    filter_mock.first.assert_called_once()
    auth_service.SessionLocal().close.assert_called_once()


def test_register_user_success(auth_service):
    """Test successful user registration"""
    with patch.object(auth_service, "validate_email_format", return_value=True):
        query_mock = auth_service.SessionLocal().query.return_value
        filter_mock = query_mock.filter.return_value
        filter_mock.first.return_value = None
        
        with patch("secrets.token_urlsafe", return_value="verification_token"):
            with patch.object(auth_service, "hash_password", return_value="hashed_password"):
                with patch.object(auth_service, "UserModel") as mock_user_model:
                    mock_new_user = MagicMock()
                    mock_new_user.id = TEST_UUID
                    mock_new_user.email_verification_token = "verification_token"
                    mock_user_model.return_value = mock_new_user
                    
                    user_id, token = auth_service.register_user(TEST_EMAIL, TEST_PASSWORD)
                    
                    assert user_id == TEST_UUID
                    assert token == "verification_token"
                    
                    auth_service.validate_email_format.assert_called_once_with(TEST_EMAIL)
                    auth_service.hash_password.assert_called_once_with(TEST_PASSWORD)
                    mock_user_model.assert_called_once()
                    auth_service.SessionLocal().add.assert_called_once_with(mock_new_user)
                    auth_service.SessionLocal().commit.assert_called_once()
                    auth_service.SessionLocal().refresh.assert_called_once_with(mock_new_user)
                    auth_service.SessionLocal().close.assert_called_once()


def test_register_user_email_exists(auth_service, mock_user):
    """Test registration with an existing email"""
    with patch.object(auth_service, "validate_email_format", return_value=True):
        query_mock = auth_service.SessionLocal().query.return_value
        filter_mock = query_mock.filter.return_value
        filter_mock.first.return_value = mock_user
        
        with pytest.raises(HTTPException) as excinfo:
            auth_service.register_user(TEST_EMAIL, TEST_PASSWORD)
        
        assert excinfo.value.status_code == 400
        assert "Email already registered" in excinfo.value.detail
        
        auth_service.validate_email_format.assert_called_once_with(TEST_EMAIL)
        auth_service.SessionLocal().close.assert_called_once()


def test_verify_email_success(auth_service, mock_user):
    """Test successful email verification"""
    mock_user.is_verified = False
    mock_user.email_verification_token = TEST_TOKEN
    
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = mock_user
    
    result = auth_service.verify_email(TEST_TOKEN, TEST_EMAIL)
    
    assert result is True
    assert mock_user.is_verified is True
    assert mock_user.email_verification_token is None
    
    auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
    query_mock.filter.assert_called_once()
    filter_mock.first.assert_called_once()
    auth_service.SessionLocal().commit.assert_called_once()
    auth_service.SessionLocal().close.assert_called_once()


def test_verify_email_invalid_token(auth_service):
    """Test email verification with invalid token"""
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = None
    
    with pytest.raises(HTTPException) as excinfo:
        auth_service.verify_email(TEST_TOKEN, TEST_EMAIL)
    
    assert excinfo.value.status_code == 400
    assert "Invalid or expired token" in excinfo.value.detail
    
    auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
    query_mock.filter.assert_called_once()
    filter_mock.first.assert_called_once()
    auth_service.SessionLocal().close.assert_called_once()

def test_login_user_success(auth_service, mock_user):
    """Test successful user login"""
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = mock_user
    
    with patch.object(auth_service, "verify_password", return_value=True):
        with patch.object(auth_service, "create_jwt") as mock_create_jwt:
            mock_create_jwt.side_effect = ["access_token", "refresh_token"]
            
            tokens = auth_service.login_user(TEST_EMAIL, TEST_PASSWORD)
            
            assert tokens == {"access_token": "access_token", "refresh_token": "refresh_token"}
            assert mock_user.refresh_token == "refresh_token"
            
            auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
            query_mock.filter.assert_called_once()
            filter_mock.first.assert_called_once()
            auth_service.verify_password.assert_called_once_with(TEST_PASSWORD, mock_user.password)
            assert mock_create_jwt.call_count == 2
            mock_create_jwt.assert_any_call(mock_user.id, is_access_token=True)
            mock_create_jwt.assert_any_call(mock_user.id, is_access_token=False)
            auth_service.SessionLocal().commit.assert_called_once()
            auth_service.SessionLocal().close.assert_called_once()


def test_login_user_invalid_credentials(auth_service):
    """Test login with invalid credentials"""
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = None
    
    with pytest.raises(HTTPException) as excinfo:
        auth_service.login_user(TEST_EMAIL, TEST_PASSWORD)
    
    assert excinfo.value.status_code == 400
    assert "Invalid credentials" in excinfo.value.detail
    
    auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
    query_mock.filter.assert_called_once()
    filter_mock.first.assert_called_once()
    auth_service.SessionLocal().close.assert_called_once()


def test_login_user_invalid_password(auth_service, mock_user):
    """Test login with invalid password"""
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = mock_user
    
    with patch.object(auth_service, "verify_password", return_value=False):
        with pytest.raises(HTTPException) as excinfo:
            auth_service.login_user(TEST_EMAIL, TEST_PASSWORD)
        
        assert excinfo.value.status_code == 400
        assert "Invalid credentials" in excinfo.value.detail
        
        auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
        query_mock.filter.assert_called_once()
        filter_mock.first.assert_called_once()
        auth_service.verify_password.assert_called_once_with(TEST_PASSWORD, mock_user.password)
        auth_service.SessionLocal().close.assert_called_once()


def test_login_user_unverified_email(auth_service, mock_user):
    """Test login with unverified email"""
    mock_user.is_verified = False
    
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = mock_user
    
    with patch.object(auth_service, "verify_password", return_value=True):
        with pytest.raises(HTTPException) as excinfo:
            auth_service.login_user(TEST_EMAIL, TEST_PASSWORD)
        
        assert excinfo.value.status_code == 400
        assert "Email is not verified" in excinfo.value.detail
        
        auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
        query_mock.filter.assert_called_once()
        filter_mock.first.assert_called_once()
        auth_service.verify_password.assert_called_once_with(TEST_PASSWORD, mock_user.password)
        auth_service.SessionLocal().close.assert_called_once()

def test_logout_user_success(auth_service, mock_user):
    """Test successful user logout"""
    mock_user.refresh_token = "current_refresh_token"
    
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = mock_user
    
    result = auth_service.logout_user(TEST_UUID)
    
    assert result is True
    assert mock_user.refresh_token is None
    
    auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
    query_mock.filter.assert_called_once()
    filter_mock.first.assert_called_once()
    auth_service.SessionLocal().commit.assert_called_once()
    auth_service.SessionLocal().close.assert_called_once()


def test_logout_user_not_found(auth_service):
    """Test logout with user not found"""
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = None
    
    with pytest.raises(HTTPException) as excinfo:
        auth_service.logout_user(TEST_UUID)
    
    assert excinfo.value.status_code == 404
    assert "User not found" in excinfo.value.detail
    
    auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
    query_mock.filter.assert_called_once()
    filter_mock.first.assert_called_once()
    auth_service.SessionLocal().close.assert_called_once()

def test_request_password_reset_success(auth_service, mock_user):
    """Test successful password reset request"""
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = mock_user
    
    with patch("services.auth_db.secrets.token_urlsafe", return_value="reset_token"):
        token = auth_service.request_password_reset(TEST_EMAIL)
        
        assert token == "reset_token"
        assert mock_user.reset_password_token == "reset_token"
        assert mock_user.reset_password_expires is not None
        
        auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
        query_mock.filter.assert_called_once()
        filter_mock.first.assert_called_once()
        auth_service.SessionLocal().commit.assert_called_once()
        auth_service.SessionLocal().close.assert_called_once()


def test_request_password_reset_invalid_email(auth_service):
    """Test password reset request with invalid email"""
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = None
    
    with pytest.raises(HTTPException) as excinfo:
        auth_service.request_password_reset(TEST_EMAIL)
    
    assert excinfo.value.status_code == 400
    assert "Invalid email" in excinfo.value.detail
    
    auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
    query_mock.filter.assert_called_once()
    filter_mock.first.assert_called_once()
    auth_service.SessionLocal().close.assert_called_once()


def test_reset_password_success(auth_service, mock_user):
    """Test successful password reset"""
    mock_user.reset_password_token = TEST_TOKEN
    mock_user.reset_password_expires = datetime.now(timezone.utc) + timedelta(minutes=10)
    
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = mock_user
    
    with patch.object(auth_service, "hash_password", return_value="new_hashed_password"):
        result = auth_service.reset_password(TEST_EMAIL, "new_password")
        
        assert result is True
        assert mock_user.password == "new_hashed_password"
        assert mock_user.reset_password_token is None
        assert mock_user.reset_password_expires is None
        
        auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
        query_mock.filter.assert_called_once()
        filter_mock.first.assert_called_once()
        auth_service.hash_password.assert_called_once_with("new_password")
        auth_service.SessionLocal().commit.assert_called_once()
        auth_service.SessionLocal().close.assert_called_once()


def test_reset_password_invalid_email(auth_service):
    """Test password reset with invalid email"""
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = None
    
    with pytest.raises(HTTPException) as excinfo:
        auth_service.reset_password(TEST_EMAIL, "new_password")
    
    assert excinfo.value.status_code == 400
    assert "Invalid email" in excinfo.value.detail
    
    auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
    query_mock.filter.assert_called_once()
    filter_mock.first.assert_called_once()
    auth_service.SessionLocal().close.assert_called_once()


def test_reset_password_expired_token(auth_service, mock_user):
    """Test password reset with expired token"""
    mock_user.reset_password_token = TEST_TOKEN
    mock_user.reset_password_expires = datetime.now(timezone.utc) - timedelta(minutes=1)
    
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = mock_user
    
    with pytest.raises(HTTPException) as excinfo:
        auth_service.reset_password(TEST_EMAIL, "new_password")
    
    assert excinfo.value.status_code == 400
    assert "expired" in excinfo.value.detail.lower()
    
    auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
    query_mock.filter.assert_called_once()
    filter_mock.first.assert_called_once()
    auth_service.SessionLocal().close.assert_called_once()


def test_validate_reset_token_valid(auth_service, mock_user):
    """Test validating a valid reset token"""
    mock_user.reset_password_token = TEST_TOKEN
    mock_user.reset_password_expires = datetime.now(timezone.utc) + timedelta(minutes=10)
    
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = mock_user
    
    result = auth_service.validate_reset_token(TEST_TOKEN, TEST_EMAIL)
    
    assert result is True
    
    auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
    query_mock.filter.assert_called_once()
    filter_mock.first.assert_called_once()
    auth_service.SessionLocal().close.assert_called_once()


def test_validate_reset_token_invalid(auth_service):
    """Test validating an invalid reset token"""
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = None
    
    with pytest.raises(HTTPException) as excinfo:
        auth_service.validate_reset_token(TEST_TOKEN, TEST_EMAIL)
    
    assert excinfo.value.status_code == 400
    assert "Invalid reset token" in excinfo.value.detail
    
    auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
    query_mock.filter.assert_called_once()
    filter_mock.first.assert_called_once()
    auth_service.SessionLocal().close.assert_called_once()


def test_validate_reset_token_expired(auth_service, mock_user):
    """Test validating an expired reset token"""
    mock_user.reset_password_token = TEST_TOKEN
    mock_user.reset_password_expires = datetime.now(timezone.utc) - timedelta(minutes=1)
    
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = mock_user
    
    with pytest.raises(HTTPException) as excinfo:
        auth_service.validate_reset_token(TEST_TOKEN, TEST_EMAIL)
    
    assert excinfo.value.status_code == 400
    assert "expired" in excinfo.value.detail.lower()
    
    auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
    query_mock.filter.assert_called_once()
    filter_mock.first.assert_called_once()
    auth_service.SessionLocal().close.assert_called_once()


def test_delete_account_success(auth_service, mock_user):
    """Test successful account deletion"""
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = mock_user
    
    with patch.object(auth_service, "verify_password", return_value=True):
        user_id = auth_service.delete_account(TEST_EMAIL, TEST_PASSWORD)
        
        assert user_id == TEST_UUID
        
        auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
        query_mock.filter.assert_called_once()
        filter_mock.first.assert_called_once()
        auth_service.verify_password.assert_called_once_with(TEST_PASSWORD, mock_user.password)
        auth_service.SessionLocal().delete.assert_called_once_with(mock_user)
        auth_service.SessionLocal().commit.assert_called_once()
        auth_service.SessionLocal().close.assert_called_once()


def test_delete_account_invalid_credentials(auth_service):
    """Test account deletion with invalid credentials"""
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = None
    
    with pytest.raises(HTTPException) as excinfo:
        auth_service.delete_account(TEST_EMAIL, TEST_PASSWORD)
    
    assert excinfo.value.status_code == 400
    assert "Invalid credentials" in excinfo.value.detail
    
    auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
    query_mock.filter.assert_called_once()
    filter_mock.first.assert_called_once()
    auth_service.SessionLocal().close.assert_called_once()


def test_delete_account_wrong_password(auth_service, mock_user):
    """Test account deletion with wrong password"""
    query_mock = auth_service.SessionLocal().query.return_value
    filter_mock = query_mock.filter.return_value
    filter_mock.first.return_value = mock_user
    
    with patch.object(auth_service, "verify_password", return_value=False):
        with pytest.raises(HTTPException) as excinfo:
            auth_service.delete_account(TEST_EMAIL, TEST_PASSWORD)
        
        assert excinfo.value.status_code == 400
        assert "Invalid credentials" in excinfo.value.detail
        
        auth_service.SessionLocal().query.assert_called_once_with(auth_service.UserModel)
        query_mock.filter.assert_called_once()
        filter_mock.first.assert_called_once()
        auth_service.verify_password.assert_called_once_with(TEST_PASSWORD, mock_user.password)
        auth_service.SessionLocal().close.assert_called_once()
