import time
import asyncio
from datetime import datetime
from bson import ObjectId
from database import sessions_collection
from agents import build_search_agent, build_reader_agent, writer_chain, critic_chain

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
                # Ignored: references/metadata blocks that do not contain raw body text
            else:
                parts.append(str(item))
        return "".join(parts)
    return str(content)

async def run_async_research_pipeline(session_id: str, topic: str):
    """
    Asynchronously runs the 4-step multi-agent research pipeline.
    Utilizes asyncio.to_thread for blocking LangChain invokations to maintain FastAPI responsiveness.
    Updates the session details and steps (0 to 5) directly in MongoDB.
    """
    start_time = time.time()
    oid = ObjectId(session_id)
    
    try:
        # ---- Step 1: Search Agent ----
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
        
        search_agent = build_search_agent()
        search_payload = {
            "messages": [("user", f"Find recent, reliable and detailed information about: {topic}")]
        }
        # Run blocking langchain call in separate thread to prevent blocking event loop
        search_result = await asyncio.to_thread(search_agent.invoke, search_payload)
        search_results_text = ensure_string(search_result['messages'][-1].content)
        
        await sessions_collection.update_one(
            {"_id": oid},
            {
                "$set": {
                    "search_results": search_results_text,
                    "current_step": 2,
                    "updated_at": datetime.now().isoformat()
                }
            }
        )
        
        # ---- Step 2: Scraper Agent ----
        reader_agent = build_reader_agent()
        reader_payload = {
            "messages": [("user",
                f"Based on the following search results about '{topic}', "
                f"pick the most relevant URL and scrape it for deeper content.\n\n"
                f"Search Results:\n{search_results_text[:800]}"
            )]
        }
        reader_result = await asyncio.to_thread(reader_agent.invoke, reader_payload)
        scraped_content_text = ensure_string(reader_result['messages'][-1].content)
        
        await sessions_collection.update_one(
            {"_id": oid},
            {
                "$set": {
                    "scraped_content": scraped_content_text,
                    "current_step": 3,
                    "updated_at": datetime.now().isoformat()
                }
            }
        )
        
        # ---- Step 3: Writer Chain ----
        research_combined = (
            f"SEARCH RESULTS:\n{search_results_text}\n\n"
            f"DETAILED SCRAPED CONTENT:\n{scraped_content_text}"
        )
        
        writer_payload = {
            'topic': topic,
            'research': research_combined
        }
        report_raw = await asyncio.to_thread(writer_chain.invoke, writer_payload)
        report_text = ensure_string(report_raw)
        
        await sessions_collection.update_one(
            {"_id": oid},
            {
                "$set": {
                    "report": report_text,
                    "current_step": 4,
                    "updated_at": datetime.now().isoformat()
                }
            }
        )
        
        # ---- Step 4: Critic Chain ----
        critic_payload = {
            'report': report_text
        }
        feedback_raw = await asyncio.to_thread(critic_chain.invoke, critic_payload)
        feedback_text = ensure_string(feedback_raw)
        
        elapsed_time = round(time.time() - start_time, 1)
        
        # ---- Pipeline Completed ----
        await sessions_collection.update_one(
            {"_id": oid},
            {
                "$set": {
                    "feedback": feedback_text,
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
                    "feedback": f"An error occurred during multi-agent research processing: {str(e)}",
                    "current_step": 5,
                    "elapsed_time": elapsed_time,
                    "updated_at": datetime.now().isoformat()
                }
            }
        )
