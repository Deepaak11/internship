# backend/app/utils.py
from .models import Conversation, Message
from .db import SessionLocal
from sqlalchemy.orm import Session
from datetime import datetime

def create_conversation(db: Session):
    conv = Conversation()
    db.add(conv); db.commit(); db.refresh(conv)
    return conv

def save_message(db: Session, conversation_id: int, role: str, content: str, defense_strategy=None, explanation=None, flagged=False, meta=None):
    m = Message(conversation_id=conversation_id, role=role, content=content, defense_strategy=defense_strategy, explanation=explanation, flagged=flagged, meta=meta or {})
    db.add(m); db.commit(); db.refresh(m)
    return m
