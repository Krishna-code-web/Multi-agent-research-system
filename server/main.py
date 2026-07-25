from fastapi import FastAPI, BackgroundTasks, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
from bson import ObjectId
from typing import List

from database import sessions_collection, serialize_session
from schemas import ResearchRequest, ResearchSession
from pipeline_runner import run_async_research_pipeline

app = FastAPI(
    title="ResearchMind API",
    description="Asynchronous backend orchestrator for Multi-Agent AI research system",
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


# ── RESEARCH ROUTERS ──

@app.post("/api/research", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_research_session(
    request: ResearchRequest, 
    background_tasks: BackgroundTasks
):
    """
    Initializes a new research session and schedules the autonomous agents pipeline in a background task.
    """
    now = datetime.now().isoformat()
    
    new_session = {
        "user_id": None,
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
    
    # Insert session in MongoDB
    result = await sessions_collection.insert_one(new_session)
    session_id = str(result.inserted_id)
    
    # Register the pipeline execution background task
    background_tasks.add_task(run_async_research_pipeline, session_id, request.topic)
    
    return {
        "message": "Research pipeline triggered successfully",
        "session_id": session_id
    }

@app.get("/api/research", response_model=List[ResearchSession])
async def list_research_sessions():
    """
    Retrieves all research sessions, ordered by creation timestamp descending.
    """
    cursor = sessions_collection.find().sort("created_at", -1)
    sessions = []
    async for document in cursor:
        sessions.append(serialize_session(document))
    return sessions

@app.get("/api/research/{session_id}", response_model=ResearchSession)
async def get_research_session(session_id: str):
    """
    Retrieves live session metrics and progress steps.
    """
    if not ObjectId.is_valid(session_id):
        raise HTTPException(status_code=400, detail="Invalid session ID format")
    
    session = await sessions_collection.find_one({"_id": ObjectId(session_id)})
    if not session:
        raise HTTPException(status_code=404, detail="Research session not found")
        
    return serialize_session(session)

@app.delete("/api/research/{session_id}", response_model=dict)
async def delete_research_session(session_id: str):
    """
    Deletes a research session.
    """
    if not ObjectId.is_valid(session_id):
        raise HTTPException(status_code=400, detail="Invalid session ID format")
        
    session = await sessions_collection.find_one({"_id": ObjectId(session_id)})
    if not session:
        raise HTTPException(status_code=404, detail="Research session not found")
        
    await sessions_collection.delete_one({"_id": ObjectId(session_id)})
    return {"message": "Research session deleted successfully"}

if __name__ == "__main__":
    import uvicorn
    # Preserving the user-configured port 3000
    uvicorn.run("main:app", host="0.0.0.0", port=3000, reload=True)

