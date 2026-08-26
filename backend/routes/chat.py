"""Chat routes for handling message exchange, metadata, and conversation history."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from models.chat import (ChatHistoryResponse, ChatMetadata,
                         ChatMetadataResponse, ChatRequest, UserContext)
from services.auth_db import AuthDBService
from services.chat import ChatService

router = APIRouter()
chat_service = ChatService()
auth_service = AuthDBService()
security = HTTPBearer()


@router.post("", response_model=None)
async def create_message(
    chat_request: ChatRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    stream: bool = Query(False, description="stream the response"),
):
    """Send a message and get a response"""
    response = await chat_service.process_message(
        message=chat_request.message,
        conversation_id=(
            str(chat_request.conversation_id) if chat_request.conversation_id else None
        ),
        user_id=auth_service.token_to_user_id(credentials.credentials),
        user_context=(
            chat_request.user_context.model_dump()
            if chat_request.user_context
            else None
        ),
        stream=stream,
    )
    return response


@router.get("/metadata", response_model=ChatMetadataResponse)
async def get_user_chats(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Fetch metadata for all chats owned by the user"""
    chats = await chat_service.get_user_chats(
        user_id=auth_service.token_to_user_id(credentials.credentials)
    )
    return chats


@router.get("/{conversation_id}", response_model=ChatHistoryResponse)
async def get_conversation_history(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    conversation_id: str = Path(..., description="conversation_id"),
):
    """Fetch the full history of a specific conversation"""
    messages = await chat_service.get_conversation_history(
        user_id=auth_service.token_to_user_id(credentials.credentials),
        conversation_id=conversation_id,
    )
    if not messages:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
        )
    return ChatHistoryResponse(messages=messages)


@router.get("/metadata/{conversation_id}", response_model=ChatMetadata)
async def get_chat_metadata(
    conversation_id: str = Path(..., description="conversation_id"),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """Fetch metadata for a specific chat"""
    metadata = await chat_service.get_chat_metadata(
        user_id=auth_service.token_to_user_id(credentials.credentials),
        conversation_id=conversation_id,
    )
    if not metadata:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found"
        )
    return metadata


@router.put("/metadata/{conversation_id}", response_model=ChatMetadata)
async def update_chat_metadata(
    conversation_id: str = Path(..., description="conversation_id"),
    user_context: Optional[UserContext] = None,
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """Update metadata (e.g., context) for a specific chat"""
    user_id = auth_service.token_to_user_id(credentials.credentials)
    metadata = await chat_service.update_chat_metadata(
        user_id=user_id,
        conversation_id=conversation_id,
        user_context=user_context.model_dump() if user_context else None,
    )
    if not metadata:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found"
        )
    return metadata


@router.delete("/delete/all", status_code=204)
async def delete_all_chats(
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """Delete all chats for a user"""
    user_id = auth_service.token_to_user_id(credentials.credentials)
    success = await chat_service.delete_all_chats(user_id)
    if not success:
        raise HTTPException(status_code=500, detail="Error in deleting all chats")
    return


@router.delete("/delete/{conversation_id}", status_code=204)
async def delete_chat_by_id(
    conversation_id: str, credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """Delete a specific conversation"""
    user_id = auth_service.token_to_user_id(credentials.credentials)
    success = await chat_service.delete_chat(user_id, conversation_id)
    if not success:
        raise HTTPException(status_code=500, detail="Error in deleting chat")
    return
