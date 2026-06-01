from fastapi import FastAPI, BackgroundTasks, HTTPException, status, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from datetime import datetime
from bson import ObjectId
from typing import List

from database import sessions_collection, users_collection, serialize_session
from schemas import ResearchRequest, ResearchSession, UserCreate, UserResponse, Token
from pipeline_runner import run_async_research_pipeline
from auth import get_password_hash, verify_password, create_access_token, get_current_user

app = FastAPI(
    title="ResearchMind API",
    description="Asynchronous backend orchestrator for Multi-Agent AI research system with JWT Auth",
    version="1.1.0"
)

# Enable CORS for React Dev Server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Set to specific domains like ["http://localhost:5173"] in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "ResearchMind API is running!"}


# ── AUTHENTICATION ROUTERS ──

@app.post("/api/auth/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def signup(user_data: UserCreate):
    """
    Registers a new, unique user account in MongoDB and hashes their password.
    """
    existing_user = await users_collection.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account is already registered with this email address."
        )
        
    now = datetime.now().isoformat()
    hashed_pwd = get_password_hash(user_data.password)
    
    new_user = {
        "email": user_data.email,
        "hashed_password": hashed_pwd,
        "created_at": now
    }
    
    result = await users_collection.insert_one(new_user)
    
    return {
        "id": str(result.inserted_id),
        "email": user_data.email,
        "created_at": now
    }

@app.post("/api/auth/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Verifies user credentials and generates a signed JWT token for authorization.
    Accepts standard OAuth2 form-data (username/password).
    """
    user = await users_collection.find_one({"email": form_data.username})
    if not user or not verify_password(form_data.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email address or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    access_token = create_access_token(data={"sub": user["email"]})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/api/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    """
    Retrieves currently logged-in user profile details using the active JWT token.
    """
    return {
        "id": str(current_user["_id"]),
        "email": current_user["email"],
        "created_at": current_user["created_at"]
    }


# ── PROTECTED RESEARCH ROUTERS ──

@app.post("/api/research", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_research_session(
    request: ResearchRequest, 
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """
    Initializes a new research session, securely maps it to the logged-in user's
    ID, and schedules the autonomous agents pipeline in a background task.
    """
    now = datetime.now().isoformat()
    user_id_str = str(current_user["_id"])
    
    new_session = {
        "user_id": user_id_str,
        "topic": request.topic,
        "status": "pending",
        "current_step": 0,
        "search_results": None,
        "scraped_content": None,
        "report": None,
        "feedback": None,
        "created_at": now,
        "updated_at": now,
        "elapsed_time": 0.0
    }
    
    # Insert session mapped to owner in MongoDB
    result = await sessions_collection.insert_one(new_session)
    session_id = str(result.inserted_id)
    
    # Register the pipeline execution background task
    background_tasks.add_task(run_async_research_pipeline, session_id, request.topic)
    
    return {
        "message": "Research pipeline triggered successfully",
        "session_id": session_id
    }

@app.get("/api/research", response_model=List[ResearchSession])
async def list_research_sessions(current_user: dict = Depends(get_current_user)):
    """
    Retrieves all research sessions belonging to the authenticated user,
    ordered by creation timestamp descending.
    """
    user_id_str = str(current_user["_id"])
    cursor = sessions_collection.find({"user_id": user_id_str}).sort("created_at", -1)
    sessions = []
    async for document in cursor:
        sessions.append(serialize_session(document))
    return sessions

@app.get("/api/research/{session_id}", response_model=ResearchSession)
async def get_research_session(session_id: str, current_user: dict = Depends(get_current_user)):
    """
    Retrieves live session metrics and progress steps. Asserts that the
    session strictly belongs to the logged-in user to prevent unauthorized access.
    """
    if not ObjectId.is_valid(session_id):
        raise HTTPException(status_code=400, detail="Invalid session ID format")
    
    session = await sessions_collection.find_one({"_id": ObjectId(session_id)})
    if not session:
        raise HTTPException(status_code=404, detail="Research session not found")
        
    # Security check: verify owner
    if session.get("user_id") != str(current_user["_id"]):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You do not have permission to view this research session."
        )
        
    return serialize_session(session)

@app.delete("/api/research/{session_id}", response_model=dict)
async def delete_research_session(session_id: str, current_user: dict = Depends(get_current_user)):
    """
    Deletes a research session. Asserts ownership before executing deletion.
    """
    if not ObjectId.is_valid(session_id):
        raise HTTPException(status_code=400, detail="Invalid session ID format")
        
    session = await sessions_collection.find_one({"_id": ObjectId(session_id)})
    if not session:
        raise HTTPException(status_code=404, detail="Research session not found")
        
    # Security check: verify owner
    if session.get("user_id") != str(current_user["_id"]):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You do not have permission to delete this research session."
        )
        
    await sessions_collection.delete_one({"_id": ObjectId(session_id)})
    return {"message": "Research session deleted successfully"}

if __name__ == "__main__":
    import uvicorn
    # Preserving the user-configured port 3000
    uvicorn.run("main:app", host="0.0.0.0", port=3000, reload=True)
