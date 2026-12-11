from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from app.db.session import get_db
from app.models.user import User
from app.models.mentor import MentorChat
from app.services.mentor_service import CareerMentorService
from app.api.deps import get_current_user

router = APIRouter(prefix="/mentor", tags=["mentor"])

class MentorChatRequest(BaseModel):
    message: str
    topic: Optional[str] = None

class MentorMessageOut(BaseModel):
    id: int
    sender: str
    message: str
    created_at: datetime

    class Config:
        from_attributes = True

class MentorChatResponse(BaseModel):
    reply: str
    user_message_id: int
    assistant_message_id: int
    created_at: datetime

@router.post("/chat", response_model=MentorChatResponse)
def send_mentor_message(
    payload: MentorChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Sends a question to the AI Career Mentor and receives targeted advice."""
    if not payload.message.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Message cannot be empty.")

    # 1. Save user's message
    user_msg = MentorChat(
        user_id=current_user.id,
        message=payload.message.strip(),
        sender="user"
    )
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    # 2. Fetch recent history for context
    past_chats = db.query(MentorChat).filter(
        MentorChat.user_id == current_user.id
    ).order_by(MentorChat.created_at.desc()).limit(6).all()

    history_list = [{"sender": c.sender, "message": c.message} for c in reversed(past_chats)]

    # 3. Generate Mentor response
    reply_text = CareerMentorService.get_mentor_reply(payload.message, history_list)

    # 4. Save assistant's message
    assistant_msg = MentorChat(
        user_id=current_user.id,
        message=reply_text,
        sender="assistant"
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return {
        "reply": reply_text,
        "user_message_id": user_msg.id,
        "assistant_message_id": assistant_msg.id,
        "created_at": assistant_msg.created_at
    }

@router.get("/history", response_model=List[MentorMessageOut])
def get_mentor_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves the complete career mentoring conversation transcript."""
    messages = db.query(MentorChat).filter(
        MentorChat.user_id == current_user.id
    ).order_by(MentorChat.created_at.asc()).all()
    
    return messages
