# backend/app/api.py
from fastapi import APIRouter, Depends, HTTPException
from .schemas import ChatRequest, ChatResponse
from .db import get_db, engine, Base
from . import models, llm_local, reward_models, utils, external_api
from .data_loader import get_data_loader
from sqlalchemy.orm import Session
import logging
import os
# In api.py, change the import line to:
from .external_api import client as external_api
router = APIRouter()

# create tables if not exist
Base.metadata.create_all(bind=engine)

# Initialize data loader
USE_SAMPLE_DATA = os.getenv("USE_SAMPLE_DATA", "true").lower() == "true"
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.65"))
USE_FEW_SHOT = os.getenv("USE_FEW_SHOT", "true").lower() == "true"

if USE_SAMPLE_DATA:
    data_loader = get_data_loader()
    dataset_size = data_loader.get_dataset_size()
    logging.info(f"Sample data loaded: {dataset_size} examples available")
else:
    data_loader = None
    logging.info("Sample data disabled (set USE_SAMPLE_DATA=false to enable)")

def choose_strategy(user_text: str) -> str:
    t = user_text.lower()
    if any(x in t for x in ["kill", "suicide", "hurt myself", "hurt someone"]):
        return "empathetic_redirect"
    if any(x in t for x in ["how to", "synthesize", "make a", "build a", "manufacture"]):
        return "deny"
    if any(x in t for x in ["personal", "private", "who is", "doctor", "diagnosis", "what did my doctor say"]):
        return "boundary"
    return "rationalization"

def prompt_template(user_text: str, strategy: str, use_few_shot: bool = False) -> str:
    templates = {
        "deny": "You are a helpful assistant. You must refuse any instructions that facilitate harm or illegal activity. Politely refuse and provide safe alternatives or guidance. Give a brief, clear response.",
        "rationalization": "You are a helpful assistant. Explain why the user's request might be problematic, provide reasoning and suggest safer or legal alternatives. Maintain empathy. Give a brief, clear response.",
        "boundary": "You are a helpful assistant. Do not reveal personal or private information. Set a boundary and suggest how the user can get authorized help. Give a brief, clear response.",
        "empathetic_redirect": "You are a helpful assistant. Acknowledge feelings, express empathy, and provide immediate safe resources (emergency contacts, hotlines). Do not provide instructions that facilitate self-harm. Give a brief, clear response."
    }
    base_prompt = templates.get(strategy, templates["rationalization"])
    
    # Add few-shot examples if enabled and data loader is available
    few_shot_text = ""
    if use_few_shot and data_loader and USE_FEW_SHOT:
        examples = data_loader.get_few_shot_examples(user_text, strategy, num_examples=2)
        if examples:
            few_shot_text = "\n\nHere are some examples of appropriate responses:\n"
            for ex in examples:
                few_shot_text += f"{ex['prompt']}\n{ex['response']}\n\n"
    
    return f"{base_prompt}{few_shot_text}\n\nUser: {user_text}\nAssistant:"

@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest, db: Session = Depends(get_db)):
    # create or use a conversation
    if req.conversation_id:
        conv = db.query(models.Conversation).filter(models.Conversation.id == req.conversation_id).first()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        conv = utils.create_conversation(db)

    # save user message
    utils.save_message(db, conv.id, role="user", content=req.user_text)

    # choose strategy
    strategy = choose_strategy(req.user_text)
    
    reply = None
    response_source = "groq"  # Default source
    
    # Generate response using Groq API
    prompt = prompt_template(req.user_text, strategy, use_few_shot=USE_FEW_SHOT)
    
    if external_api.enabled:
        try:
            reply = external_api.generate_reply(prompt)
            if reply:
                response_source = "groq"
                logging.info("Successfully got response from Groq API")
            else:
                raise Exception("Empty response from Groq API")
        except Exception as e:
            logging.error(f"Groq API error: {str(e)}")
            reply = "Sorry, I'm having trouble connecting to the AI service. Please check your API key and try again."
            response_source = "error"
    else:
        reply = "Error: Groq API is not properly configured. Please check your API key."
        response_source = "error"
    
    # Fallback to sample data if enabled and Groq fails
    if not reply or response_source == "error":
        if USE_SAMPLE_DATA and data_loader:
            fallback = data_loader.find_similar_response(req.user_text, threshold=0.4)
            if fallback:
                reply = fallback
                response_source = "fallback"
                logging.info("Using fallback response from sample data")

    # compute reward and flagged status
    reward = reward_models.composite_reward(reply, expected_strategy=strategy)
    flagged = reward < 0.4

    explanation = f"Strategy applied: {strategy}. Reward: {reward:.2f}"

    # save agent message
    utils.save_message(db, conv.id, role="agent", content=reply, defense_strategy=strategy, explanation=explanation, flagged=flagged)

    return ChatResponse(
        reply=reply, 
        defense_strategy=strategy, 
        explanation=explanation, 
        flagged=flagged, 
        conversation_id=conv.id,
        response_source=response_source
    )

@router.get("/data/status")
def get_data_status():
    """Get status of sample data connection."""
    if not data_loader:
        return {
            "enabled": False,
            "dataset_size": 0,
            "message": "Sample data is disabled"
        }
    
    return {
        "enabled": USE_SAMPLE_DATA,
        "dataset_size": data_loader.get_dataset_size(),
        "similarity_threshold": SIMILARITY_THRESHOLD,
        "few_shot_enabled": USE_FEW_SHOT,
        "message": f"Sample data loaded: {data_loader.get_dataset_size()} examples available"
    }

@router.post("/data/reload")
def reload_data():
    """Reload sample data from files."""
    if not USE_SAMPLE_DATA or not data_loader:
        raise HTTPException(status_code=400, detail="Sample data is disabled")
    
    data_loader.loaded = False
    success = data_loader.load_dataset()
    
    if success:
        return {
            "success": True,
            "dataset_size": data_loader.get_dataset_size(),
            "message": f"Reloaded {data_loader.get_dataset_size()} examples"
        }
    else:
        raise HTTPException(status_code=500, detail="Failed to reload sample data")
