import os
import json
import shutil
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import init_db, get_db, Interaction
from app.agent import run_agent

app = FastAPI(title="AI-First CRM HCP Backend")

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
@app.on_event("startup")
def startup_event():
    init_db()
    # Create temp directory for upload voice notes
    os.makedirs("temp_audio", exist_ok=True)

# Pydantic Schemas
class ChatRequest(BaseModel):
    message: str
    chat_history: List[Dict[str, str]] = []
    interaction_id: Optional[int] = None
    consent_given: bool = False

class ChatResponse(BaseModel):
    assistant_message: str
    updated_fields: Dict[str, Any]
    suggested_followups: List[str]
    interaction_id: Optional[int]
    error: Optional[str] = None

# REST Endpoints
@app.post("/api/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    result = run_agent(
        message=request.message,
        chat_history=request.chat_history,
        interaction_id=request.interaction_id,
        consent_given=request.consent_given
    )
    return result



@app.get("/api/interactions")
def get_interactions(db: Session = Depends(get_db)):
    """Retrieve list of recent interactions."""
    records = db.query(Interaction).order_by(Interaction.id.desc()).all()
    return [r.to_dict() for r in records]

@app.get("/api/interactions/{interaction_id}")
def get_interaction_details(interaction_id: int, db: Session = Depends(get_db)):
    """Retrieve full details of a specific interaction."""
    record = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return record.to_dict()
