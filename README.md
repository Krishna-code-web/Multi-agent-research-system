# ResearchMind — Multi-Agent Research System

Lightweight multi-agent research orchestration using LangChain + FastAPI.

**Overview**
- Autonomous pipeline: search → scrape → write → critique.
- FastAPI backend (server/) + Vite frontend (client/).
- Stores user sessions and results in MongoDB.

**Requirements**
- Python 3.10+ for the server
- Node 18+ / npm for the client

**Important environment variables**
- `MONGO_URI` — MongoDB connection string (default: `mongodb://localhost:27017`)
- `MONGO_DB_NAME` — Database name (default: `researchmind`)
- `JWT_SECRET_KEY` — Secret for signing JWTs
- `TAVILY_API_KEY` — API key for Tavily web search tool
- `ACCESS_TOKEN_EXPIRE_MINUTES` — JWT expiry (optional)

**Server setup & run**
```bash
cd server
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

API: the server exposes auth (`/api/auth/*`) and research endpoints (`/api/research`). See `server/main.py` for details.

**Client setup & run**
```bash
cd client
npm install
npm run dev
```

**Development notes**
- Background research jobs are scheduled via FastAPI `BackgroundTasks` and executed by `server/pipeline_runner.py`.
- Custom LangChain tools live in `server/tools.py`.
- Secure your `.env` and do not commit secrets to git. `.gitignore` already excludes common env and venv files.


