# ResearchMind — Multi-Agent Research System

Lightweight, autonomous multi-agent research orchestration built with **LangChain + FastAPI** on the backend and **React (Vite)** on the frontend.

## 🔬 Overview
ResearchMind coordinates four specialized AI agents to execute deep web research queries in an autonomous pipeline:
1. **Search Agent**: Queries the web for live, relevant facts and resources.
2. **Scraper Agent**: Extracts full text content from target URLs.
3. **Writer Chain**: Synthesizes structured research reports with citations.
4. **Critic Chain**: Audits quality, scores reports, and suggests improvements.

Session history and raw agent outputs are saved persistently in **MongoDB**.

---

## ⚡ Features
- **Direct Access Dashboard**: Open-access research console with no login required.
- **Collapsible History Sidebar**: Slide-out sidebar to view and manage past research sessions.
- **Accordion Result Panels**: Expand/collapse individual agent output tabs (**Search**, **Scrape**, **Writer**, **Critic**) or use "Expand All" / "Collapse All".
- **Live Progress Timeline**: Real-time polling and status metrics during research runs.
- **Output Exports**: Export full compiled research logs or raw markdown reports as `.txt` files.

---

## 📋 Requirements
- **Python 3.10+** (Backend)
- **Node.js 18+ & npm** (Frontend)
- **MongoDB** (Running locally or via MongoDB Atlas)

---

## 🔑 Environment Variables

### Backend (`server/.env`)
| Variable | Description | Default |
| :--- | :--- | :--- |
| `MONGO_URI` | MongoDB connection URI | `mongodb://localhost:27017` |
| `MONGO_DB_NAME` | Database name | `researchmind` |
| `TAVILY_API_KEY` | Tavily Web Search API key | Required for web search |

### Frontend (`client/.env`)
| Variable | Description | Default |
| :--- | :--- | :--- |
| `VITE_API_URL` | Backend API URL | `http://localhost:3000` (via dev proxy) |

---

## 🚀 Setup & Execution

### 1. Backend Setup (`server/`)
```bash
cd server

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start FastAPI server (runs on http://localhost:3000)
python main.py
```

### 2. Frontend Setup (`client/`)
```bash
cd client

# Install packages
npm install

# Start Vite dev server (runs on http://localhost:5173)
npm run dev
```

---

## 🛠️ Architecture & API Notes
- **API Endpoints**: Fast REST endpoints live in [`server/main.py`](file:///home/krishna/Desktop/Projects/ResearchMind/server/main.py) (`POST /api/research`, `GET /api/research`, `GET /api/research/{session_id}`, `DELETE /api/research/{session_id}`).
- **Async Execution**: Background research tasks run asynchronously using FastAPI `BackgroundTasks` via [`server/pipeline_runner.py`](file:///home/krishna/Desktop/Projects/ResearchMind/server/pipeline_runner.py).
- **Custom Agent Tools**: LangChain tools are defined in [`server/tools.py`](file:///home/krishna/Desktop/Projects/ResearchMind/server/tools.py).
