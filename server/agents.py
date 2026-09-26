from langchain.agents import create_agent
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from dotenv import load_dotenv
import os
import requests
import re
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

try:
    from tools import web_search, scrape_url
except ImportError:
    from server.tools import web_search, scrape_url

# Load environment variables
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
load_dotenv()

# Google API Key setup
google_api_key = os.getenv("GOOGLE_API_KEY")

try:
    from langchain_google_genai import ChatGoogleGenerativeAI
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.0-flash",
        google_api_key=google_api_key,
        temperature=0
    )
except ImportError:
    from langchain_core.language_models.chat_models import BaseChatModel
    from langchain_core.messages import BaseMessage, AIMessage, HumanMessage, SystemMessage
    from langchain_core.outputs import ChatResult, ChatGeneration
    from pydantic import Field
    from typing import List, Optional, Any

    class CustomGoogleGenAI(BaseChatModel):
        api_key: str = Field(default_factory=lambda: os.getenv("GOOGLE_API_KEY", ""))
        model_name: str = "gemini-2.0-flash"
        temperature: float = 0.0

        @property
        def _llm_type(self) -> str:
            return "google-genai-fallback"

        def _generate(
            self,
            messages: List[BaseMessage],
            stop: Optional[List[str]] = None,
            run_manager: Optional[Any] = None,
            **kwargs: Any,
        ) -> ChatResult:
            prompt_text = ""
            for msg in messages:
                if isinstance(msg, SystemMessage):
                    prompt_text += f"System: {msg.content}\n"
                elif isinstance(msg, HumanMessage):
                    prompt_text += f"User: {msg.content}\n"
                elif isinstance(msg, AIMessage):
                    prompt_text += f"Assistant: {msg.content}\n"
                else:
                    prompt_text += f"{msg.content}\n"

            candidate_models = [
                self.model_name,
                "gemini-2.0-flash",
                "gemini-1.5-flash-latest",
                "gemini-2.5-flash",
                "gemini-pro",
                "gemini-1.5-flash",
                "gemini-1.5-pro"
            ]
            candidate_models = list(dict.fromkeys(candidate_models))

            text_out = None
            last_error = ""

            for model in candidate_models:
                for api_ver in ["v1beta", "v1"]:
                    url = f"https://generativelanguage.googleapis.com/{api_ver}/models/{model}:generateContent?key={self.api_key}"
                    headers = {"Content-Type": "application/json"}
                    payload = {
                        "contents": [{"parts": [{"text": prompt_text}]}],
                        "generationConfig": {"temperature": self.temperature}
                    }

                    try:
                        resp = requests.post(url, json=payload, headers=headers, timeout=30)
                        data = resp.json()

                        if "candidates" in data and len(data["candidates"]) > 0:
                            parts = data["candidates"][0].get("content", {}).get("parts", [])
                            if parts and "text" in parts[0]:
                                text_out = parts[0]["text"]
                                break
                        elif "error" in data:
                            last_error = data["error"].get("message", str(data["error"]))
                    except Exception as ex:
                        last_error = str(ex)

                if text_out:
                    break

            if not text_out:
                text_out = f"Google API Error: {last_error}"

            ai_msg = AIMessage(content=text_out)
            return ChatResult(generations=[ChatGeneration(message=ai_msg)])

        def bind_tools(self, tools: Any, **kwargs: Any):
            return self

    llm = CustomGoogleGenAI(api_key=google_api_key or "")

# 1st agent 
def build_search_agent():
    return create_agent(
        model=llm,
        tools=[web_search]
    )

# 2nd agent 
def build_reader_agent():
    return create_agent(
        model=llm,
        tools=[scrape_url]
    )

# writer chain
writer_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are an expert research writer. Write clear, structured and insightful reports."),
    ("human", """Write a detailed research report on the topic below.

Topic: {topic}

Research Gathered:
{research}

Previous Critic Feedback (if any):
{feedback}

Structure the report as:
- Introduction
- Key Findings (minimum 3 well-explained points)
- Conclusion
- Sources (list all URLs found in the research)

If critic feedback is provided, explicitly fix all issues raised to make the report outstanding. Be detailed, factual and professional."""),
])

writer_chain = writer_prompt | llm | StrOutputParser()

# critic chain
critic_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a sharp and constructive research critic. Be honest and specific."),
    ("human", """Review the research report below and evaluate it strictly.

Report:
{report}

Respond in this exact format:

Score: X/10

Strengths:
- ...
- ...

Areas to Improve:
- ...
- ...

One line verdict:
..."""),
])

critic_chain = critic_prompt | llm | StrOutputParser()


# ── LANGGRAPH STATE & NODES ──

class ResearchState(TypedDict):
    topic: str
    search_results: str
    scraped_content: str
    report: str
    feedback: str
    score: int
    revision_count: int

def search_node(state: ResearchState) -> dict:
    search_agent = build_search_agent()
    search_payload = {
        "messages": [("user", f"Find recent, reliable and detailed information about: {state['topic']}")]
    }
    search_result = search_agent.invoke(search_payload)
    content = search_result['messages'][-1].content
    if isinstance(content, list):
        text = "".join([str(item.get("text", item)) if isinstance(item, dict) else str(item) for item in content])
    else:
        text = str(content)
    return {"search_results": text}

def scrape_node(state: ResearchState) -> dict:
    reader_agent = build_reader_agent()
    search_text = state.get("search_results", "")
    reader_payload = {
        "messages": [("user",
            f"Based on the following search results about '{state['topic']}', "
            f"pick the most relevant URL and scrape it for deeper content.\n\n"
            f"Search Results:\n{search_text[:800]}"
        )]
    }
    reader_result = reader_agent.invoke(reader_payload)
    content = reader_result['messages'][-1].content
    if isinstance(content, list):
        text = "".join([str(item.get("text", item)) if isinstance(item, dict) else str(item) for item in content])
    else:
        text = str(content)
    return {"scraped_content": text}

def writer_node(state: ResearchState) -> dict:
    research_combined = (
        f"SEARCH RESULTS:\n{state.get('search_results', '')}\n\n"
        f"DETAILED SCRAPED CONTENT:\n{state.get('scraped_content', '')}"
    )
    writer_payload = {
        'topic': state["topic"],
        'research': research_combined,
        'feedback': state.get("feedback", "None")
    }
    report_raw = writer_chain.invoke(writer_payload)
    report_text = str(report_raw) if not isinstance(report_raw, list) else "".join([str(x) for x in report_raw])
    return {
        "report": report_text,
        "revision_count": state.get("revision_count", 0) + 1
    }

def critic_node(state: ResearchState) -> dict:
    critic_payload = {
        'report': state.get("report", "")
    }
    feedback_raw = critic_chain.invoke(critic_payload)
    feedback_text = str(feedback_raw) if not isinstance(feedback_raw, list) else "".join([str(x) for x in feedback_raw])
    
    score = 7
    match = re.search(r'Score:\s*(\d+)', feedback_text, re.IGNORECASE)
    if match:
        score = int(match.group(1))
    else:
        match_slash = re.search(r'(\d+)\s*/\s*10', feedback_text)
        if match_slash:
            score = int(match_slash.group(1))

    return {
        "feedback": feedback_text,
        "score": score
    }

def evaluate_quality(state: ResearchState) -> str:
    # Loop back to writer if score < 7 and revision_count < 3
    if state.get("score", 0) >= 7 or state.get("revision_count", 0) >= 3:
        return "approve"
    return "revise"

# Build LangGraph State Graph
workflow = StateGraph(ResearchState)
workflow.add_node("search", search_node)
workflow.add_node("scrape", scrape_node)
workflow.add_node("writer", writer_node)
workflow.add_node("critic", critic_node)

workflow.add_edge(START, "search")
workflow.add_edge("search", "scrape")
workflow.add_edge("scrape", "writer")
workflow.add_edge("writer", "critic")

workflow.add_conditional_edges(
    "critic",
    evaluate_quality,
    {
        "approve": END,
        "revise": "writer"
    }
)

research_graph = workflow.compile()
