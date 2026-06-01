import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

# Load environment variables
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("MONGO_DB_NAME", "researchmind")

client = AsyncIOMotorClient(MONGO_URI)
db = client[DB_NAME]
sessions_collection = db["research_sessions"]
users_collection = db["users"]

def serialize_session(session: dict) -> dict:
    """Helper to convert MongoDB ObjectId to string for JSON responses."""
    if not session:
        return session
    session["id"] = str(session["_id"])
    del session["_id"]
    return session
