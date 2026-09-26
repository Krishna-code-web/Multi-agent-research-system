import time
import asyncio
from datetime import datetime
from bson import ObjectId
from database import sessions_collection
from agents import research_graph

def ensure_string(content) -> str:
    """
    Safely converts agent or chain outputs to standard strings.
    Handles newer LangChain/OpenAI message structures where .content
    can be a list of rich text/reference dictionaries instead of a raw string.
    """
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict):
                if "text" in item:
                    parts.append(str(item["text"]))
            else:
                parts.append(str(item))
        return "".join(parts)
    return str(content)

async def run_async_research_pipeline(session_id: str, topic: str):
    """
    Asynchronously runs the multi-agent research pipeline using LangGraph.
    Monitors graph node events and streams state updates to MongoDB.
    Includes conditional feedback loop: if Critic score < 7, loops back to Writer (up to 3 revisions).
    """
    start_time = time.time()
    oid = ObjectId(session_id)
    
    initial_state = {
        "topic": topic,
        "search_results": "",
        "scraped_content": "",
        "report": "",
        "feedback": "",
        "score": 0,
        "revision_count": 0
    }
    
    try:
        await sessions_collection.update_one(
            {"_id": oid},
            {
                "$set": {
                    "status": "running",
                    "current_step": 1,
                    "updated_at": datetime.now().isoformat()
                }
            }
        )
        
        async for event in research_graph.astream(initial_state):
            for node_name, state_update in event.items():
                if node_name == "search":
                    search_res = ensure_string(state_update.get("search_results", ""))
                    await sessions_collection.update_one(
                        {"_id": oid},
                        {
                            "$set": {
                                "search_results": search_res,
                                "current_step": 2,
                                "updated_at": datetime.now().isoformat()
                            }
                        }
                    )
                elif node_name == "scrape":
                    scraped_res = ensure_string(state_update.get("scraped_content", ""))
                    await sessions_collection.update_one(
                        {"_id": oid},
                        {
                            "$set": {
                                "scraped_content": scraped_res,
                                "current_step": 3,
                                "updated_at": datetime.now().isoformat()
                            }
                        }
                    )
                elif node_name == "writer":
                    report_res = ensure_string(state_update.get("report", ""))
                    await sessions_collection.update_one(
                        {"_id": oid},
                        {
                            "$set": {
                                "report": report_res,
                                "current_step": 4,
                                "updated_at": datetime.now().isoformat()
                            }
                        }
                    )
                elif node_name == "critic":
                    feedback_res = ensure_string(state_update.get("feedback", ""))
                    score = state_update.get("score", 7)
                    await sessions_collection.update_one(
                        {"_id": oid},
                        {
                            "$set": {
                                "feedback": f"{feedback_res}\n\n[LangGraph Auditor: Verified Quality Score {score}/10]",
                                "updated_at": datetime.now().isoformat()
                            }
                        }
                    )

        elapsed_time = round(time.time() - start_time, 1)
        
        await sessions_collection.update_one(
            {"_id": oid},
            {
                "$set": {
                    "current_step": 5,
                    "status": "completed",
                    "elapsed_time": elapsed_time,
                    "updated_at": datetime.now().isoformat()
                }
            }
        )
        
    except Exception as e:
        elapsed_time = round(time.time() - start_time, 1)
        await sessions_collection.update_one(
            {"_id": oid},
            {
                "$set": {
                    "status": "failed",
                    "feedback": f"An error occurred during LangGraph pipeline execution: {str(e)}",
                    "current_step": 5,
                    "elapsed_time": elapsed_time,
                    "updated_at": datetime.now().isoformat()
                }
            }
        )
