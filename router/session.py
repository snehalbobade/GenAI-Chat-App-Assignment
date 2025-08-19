from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from starlette import status

from models import Session, Message

router = APIRouter(
    prefix="/sessions",
    tags=["sessions"]
)

class CreateSessionRequest(BaseModel):
    session_user: str = Field(min_length=1)

class AddMessageRequest(BaseModel):
    role: str
    content: str = Field(min_length=1)

session_store: list[Session] = []
chat_store: dict[int, list[Message]] = {}


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_session(create_session_request: CreateSessionRequest):
    session = Session(
        session_id=len(session_store) + 1,
        session_user=create_session_request.session_user,
        created_at=datetime.now(timezone.utc)
    )
    session_store.append(session)
    chat_store[session.session_id] = []

    return session

@router.post("/{session_id}/message", status_code=status.HTTP_201_CREATED)
def add_message(add_message_request: AddMessageRequest, session_id: int):
    # Check if session exists
    if session_id not in chat_store:
        raise HTTPException(status_code=404, detail="Session not found")

    # Validate role
    if add_message_request.role not in ["user", "assistant"]:
        raise HTTPException(status_code=400, detail="Invalid role. Must be 'user' or 'assistant'.")

    # Add message to chat store
    message = Message(**add_message_request.model_dump())
    chat_store[session_id].append(message)

    return {"message": "Message added successfully"}


@router.get("/{session_id}/messages", status_code=status.HTTP_200_OK)
def get_messages(session_id: int, role: str = None):
    # Check if session exists
    if session_id not in chat_store:
        raise HTTPException(status_code=404, detail="Session not found")

    messages = chat_store[session_id]
    
    # Filter messages by role if the role parameter is provided
    if role:
        messages = [message for message in messages if message.role == role]

    return messages
