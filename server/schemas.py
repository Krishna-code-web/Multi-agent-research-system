from pydantic import BaseModel, Field
from typing import Optional

# ── AUTHENTICATION SCHEMAS ──

class UserCreate(BaseModel):
    email: str = Field(..., example="user@example.com")
    password: str = Field(..., min_length=6, example="strongpassword123")

class UserResponse(BaseModel):
    id: str
    email: str
    created_at: str

    class Config:
        json_schema_extra = {
            "example": {
                "id": "603d2fd4e1f7863d0859c25e",
                "email": "user@example.com",
                "created_at": "2026-06-01T04:00:00Z"
            }
        }

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

# ── RESEARCH SCHEMAS ──

class ResearchRequest(BaseModel):
    topic: str = Field(..., min_length=1, max_length=200, example="Quantum computing breakthroughs in 2025")

class ResearchSession(BaseModel):
    id: str
    user_id: Optional[str] = None  # Relates the research session to the authenticated user
    topic: str
    status: str  # pending, running, completed, failed
    current_step: int  # 0: idle/pending, 1: search, 2: scrape, 3: write, 4: critique, 5: finished
    search_results: Optional[str] = None
    scraped_content: Optional[str] = None
    report: Optional[str] = None
    feedback: Optional[str] = None
    created_at: str
    updated_at: str
    elapsed_time: float = 0.0

    class Config:
        json_schema_extra = {
            "example": {
                "id": "603d2fd4e1f7863d0859c25f",
                "user_id": "603d2fd4e1f7863d0859c25e",
                "topic": "Quantum computing breakthroughs in 2025",
                "status": "completed",
                "current_step": 5,
                "search_results": "Title: quantum tech...",
                "scraped_content": "Deep reading text...",
                "report": "# Quantum Computing...",
                "feedback": "Score: 9/10...",
                "created_at": "2026-06-01T04:00:00Z",
                "updated_at": "2026-06-01T04:01:00Z",
                "elapsed_time": 60.0
            }
        }
