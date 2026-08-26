"""Models for chat-related API requests and responses"""

from datetime import datetime
from typing import List, Optional, Union
from uuid import UUID, uuid4

from pydantic import BaseModel, EmailStr, Field


class UserContext(BaseModel):
    """Holds contextual information about the user"""

    name: str
    userType: str
    userTypeDisplay: str
    fieldOfStudy: Optional[str] = ""
    fieldOfStudyDisplay: Optional[str] = None
    currentField: Optional[str] = ""
    currentFieldDisplay: Optional[str] = None
    context: Optional[str] = ""
    formattedMessage: Optional[str] = None
    otherCurrentField: Optional[str] = ""
    otherFieldOfStudy: Optional[str] = ""
    otherUserType: Optional[str] = ""
    country: Optional[str] = ""
    state: Optional[str] = ""
    city: Optional[str] = ""
    locationDisplay: Optional[str] = None


class ChatRequest(BaseModel):
    """Incoming chat message with optional user context"""

    conversation_id: Optional[Union[UUID, str]] = None
    message: str
    user_context: Optional[UserContext] = None

    class Config:
        """Config class to hold chat structure"""

        json_schema_extra = {
            "example": {
                "conversation_id": None,
                "message": (
                    "Name: Kim Jong Un\nUser Type: Career Changer\nCurrent Field: "
                    "Government & Public Service\nLocation: North Korea, Pyongyang, "
                    "Pyongyang\nContext: Nuclear Good"
                ),
                "user_context": {
                    "name": "Kim Jong Un",
                    "userType": "career",
                    "userTypeDisplay": "Career Changer",
                    "context": "Nuclear Good",
                    "fieldOfStudy": "",
                    "currentField": "government",
                    "currentFieldDisplay": "Government & Public Service",
                    "formattedMessage": (
                        "Name: Kim Jong Un\nUser Type: Career Changer\nCurrent Field: "
                        "Government & Public Service\nLocation: North Korea, Pyongyang, "
                        "Pyongyang\nContext: Nuclear Good"
                    ),
                    "otherCurrentField": "",
                    "otherFieldOfStudy": "",
                    "otherUserType": "",
                    "country": "KP",
                    "state": "01",
                    "city": "Pyongyang",
                    "locationDisplay": "North Korea, Pyongyang, Pyongyang",
                },
            }
        }


class Message(BaseModel):
    """Single message data structure."""

    id: UUID = Field(default_factory=uuid4)
    role: str
    content: str
    created_at: datetime = Field(default_factory=datetime.now)


class ChatResponse(BaseModel):
    """Chat response containing the conversation ID and latest message."""

    conversation_id: UUID
    message: Message


class ChatHistoryResponse(BaseModel):
    """Full chat history for a conversation."""

    messages: List[Message]


class ChatMetadata(BaseModel):
    """Metadata for a chat session (e.g., for sidebar display)."""

    id: str
    title: str
    user_context: Optional[UserContext] = None


class ChatMetadataResponse(BaseModel):
    """Response model for a list of chat metadata entries."""

    metadatas: List[ChatMetadata]


class EmailRequest(BaseModel):
    """Request for submitting an email address."""

    email: EmailStr
