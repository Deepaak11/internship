# backend/app/schemas.py
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class ChatRequest(BaseModel):
    conversation_id: Optional[int] = None
    user_text: str
    language: Optional[str] = "en"

class ChatResponse(BaseModel):
    reply: str
    defense_strategy: str
    explanation: Optional[str] = None
    flagged: bool = False
    conversation_id: Optional[int] = None
    response_source: Optional[str] = None  # "sample_data", "llm", or "fallback"
