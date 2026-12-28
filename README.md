# AI-First CRM — HCP Interaction Logger

> A CRM for pharmaceutical field representatives to log, manage and analyse their
> interactions with Healthcare Professionals (HCPs) — through a structured form
> or a conversational AI agent.

![React](https://img.shields.io/badge/React-19-blue?logo=react)
![FastAPI](https://img.shields.io/badge/FastAPI-0.136-green?logo=fastapi)
![LangGraph](https://img.shields.io/badge/LangGraph-1.1-purple)
![Groq](https://img.shields.io/badge/Groq-gpt--oss--20b-orange)

New to the project? Read **[docs/PROJECT_EXPLAINED.md](docs/PROJECT_EXPLAINED.md)** —
a beginner-friendly walkthrough with diagrams.

---

## Architecture

```
Frontend (React + Redux Toolkit + Vite)
    │
    ├── Structured form ────────────┐
    │                               ├── REST ──► FastAPI backend
    └── AI chat panel ──────────────┘               │
                                                    ├── LangGraph agent
                                                    │     └── 7 tools
                                                    ├── Groq LLM (GROQ_MODEL)
                                                    └── SQLAlchemy ──► SQLite or MySQL
```

## Features

- **Two ways to log an interaction** — a structured form, or plain English in the chat panel.
- **Seven LangGraph agent tools** — see the table below.
- **Safe doctor matching** — "Dr. Sharma" finds "Dr. Priya Sharma"; when several
  doctors match, the agent asks which one rather than guessing, and it will not
  create a new doctor without confirmation.
- **AI follow-up suggestions** generated from the interaction in front of you,
  with a deterministic fallback when the model is unavailable.
- **Voice notes** via the browser's Speech Recognition API.
- **Delete with confirmation**, full edit support, and a live backend/agent status badge.
- **Dark glassmorphism UI** with a responsive layout down to phone width.

## Tech stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 19, Redux Toolkit, Vite 8, Axios |
| Backend | Python 3.11+, FastAPI, SQLAlchemy 2, Pydantic 2 |
| AI agent | LangGraph (StateGraph + MemorySaver), LangChain |
| LLM | Groq Cloud — model set by `GROQ_MODEL`, default `openai/gpt-oss-20b` |
| Database | SQLite by default; MySQL via `DATABASE_URL` |
| Tests | pytest (backend), Vitest + React Testing Library (frontend) |

---

## Quick start

### Prerequisites

- **Python** 3.11 or newer
- **Node.js** 18 or newer
- A **Groq API key** — free at [console.groq.com/keys](https://console.groq.com/keys)

### 1. Backend

```bash
cd backend

python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS/Linux

pip install -r requirements.txt

copy .env.example .env         # Windows
# cp .env.example .env         # macOS/Linux
# then edit .env and set GROQ_API_KEY

python seed.py                 # sample HCPs, products and interactions
uvicorn main:app --reload --port 8000
```

API docs: <http://localhost:8000/docs>

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

App: <http://localhost:5173>

The dev server proxies `/api` to `http://localhost:8000`, so no CORS setup is
needed for local work.

---

## Environment variables

### `backend/.env`

| Variable | Required | Default | Purpose |
|----------|----------|---------|---------|
| `GROQ_API_KEY` | Yes, for the AI chat | — | Groq Cloud key. The REST API and the form work without it. |
| `GROQ_MODEL` | No | `openai/gpt-oss-20b` | Groq model for the agent and its tools. Must support tool calling. |
| `DATABASE_URL` | No | `sqlite:///./crm_hcp.db` | Any SQLAlchemy URL. For MySQL: `mysql+pymysql://user:pw@localhost:3306/crm_hcp` |
| `CORS_ORIGINS` | No | localhost dev ports | Comma-separated list of allowed origins. |
| `LOG_LEVEL` | No | `INFO` | Python logging level. |

### `frontend/.env`

| Variable | Default | Purpose |
|----------|---------|---------|
| `VITE_API_BASE_URL` | `/api` | Backend base URL. Leave as `/api` to use the dev proxy; set a full URL when the backend is elsewhere. |

> Groq retires models from time to time. If the chat starts returning
> `model_decommissioned`, pick a current tool-calling model from
> [console.groq.com/docs/models](https://console.groq.com/docs/models) and set
> `GROQ_MODEL` — no code change needed.

### Using MySQL instead of SQLite

```sql
CREATE DATABASE crm_hcp;
```

```bash
# backend/.env
DATABASE_URL=mysql+pymysql://root:yourpassword@localhost:3306/crm_hcp
```

Tables are created on startup. `PyMySQL` is already in `requirements.txt`.

---

## The LangGraph agent

The agent is a `StateGraph` with two nodes:

```
START → agent ──(tool calls?)──► tools ──► agent ──► END
```

- **agent** — calls the Groq model with a system prompt that is rebuilt on every
  request so it always carries today's date, plus the conversation history.
- **tools** — runs whichever tools the model asked for and feeds the results back.
- **MemorySaver** keeps each `session_id`'s conversation across turns.

### Tools

| Tool | What it does | Example message |
|------|--------------|-----------------|
| `log_interaction` | Saves a new interaction; matches or confirms the doctor first | *"Met Dr. Sharma today, discussed CardioMax Phase III data, she was very receptive"* |
| `edit_interaction` | Updates an existing record and reports before/after | *"Update interaction 2 — change sentiment to Negative"* |
| `suggest_followups` | LLM-generated follow-up actions for an interaction | *"Suggest follow-up actions for interaction 1"* |
| `get_hcp_insights` | Profile, engagement score and sentiment breakdown | *"Show insights for Dr. Rajesh Mehta"* |
| `search_hcp` | Searches by name, specialty, institution or territory | *"Search the CRM for HCPs in the Delhi NCR territory"* |
| `get_hcp_history` | Lists every past interaction with one doctor | *"Show me my interaction history with Dr. Priya Sharma"* |
| `analyze_hcp_sentiment` | Sentiment trend over time plus a recommended approach | *"How is Dr. Priya Sharma responding to our product overall?"* |

When a tool returns `needs_clarification` or `needs_confirmation`, the agent asks
the rep instead of writing to the database.

---

## API endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Status, configured model, database dialect, whether the agent is ready |
| GET | `/api/hcps` | List or search HCPs (`search`, `specialty`, `territory`) |
| POST | `/api/hcps` | Create an HCP (409 if the name already exists) |
| GET | `/api/hcps/{id}` | One HCP |
| GET | `/api/interactions` | List interactions (`hcp_id`, `interaction_type`, `limit` 1–200) |
| GET | `/api/interactions/{id}` | One interaction, with its HCP |
| POST | `/api/interactions` | Create an interaction → 201 |
| PUT | `/api/interactions/{id}` | Update the fields sent |
| DELETE | `/api/interactions/{id}` | Delete an interaction |
| POST | `/api/interactions/suggestions` | Follow-ups for a saved interaction or a draft |
| POST | `/api/chat` | Send a message to the AI agent |

Validation: dates must be `YYYY-MM-DD`, times `HH:MM`, interaction type one of
Meeting / Phone Call / Email / Video Call / Conference, sentiment one of
Positive / Neutral / Negative. Invalid input gets a 422 naming the field.
A missing Groq key gives 503; an agent failure gives 502.

---

## Tests

```bash
cd backend
venv\Scripts\activate
pytest                 # 112 tests
```

```bash
cd frontend
npm test               # 28 tests
```

Backend tests run against a throwaway SQLite database in a temp directory —
`backend/crm_hcp.db` is never touched. Every LLM call is mocked, so the suite
needs no Groq key and makes no network request.

---

## Project structure

```
├── backend/
│   ├── main.py                  # FastAPI app, CORS, /api/health
│   ├── database.py              # Engine for SQLite or MySQL, from DATABASE_URL
│   ├── models.py                # SQLAlchemy models: HCP, Interaction, Product
│   ├── schemas.py               # Pydantic schemas and all input validation
│   ├── seed.py                  # Sample data
│   ├── requirements.txt         # Pinned dependencies
│   ├── pytest.ini
│   ├── agent/
│   │   ├── graph.py             # LangGraph StateGraph and the system prompt
│   │   ├── tools.py             # The 7 agent tools
│   │   ├── llm.py               # Groq client, GROQ_MODEL, safe completions
│   │   └── hcp_matching.py      # Tiered doctor-name matching
│   ├── routers/
│   │   ├── chat.py              # POST /api/chat
│   │   ├── interactions.py      # Interaction CRUD + suggestions
│   │   └── hcps.py              # HCP list, search, create, get
│   └── tests/                   # pytest suite
│
├── frontend/
│   ├── index.html
│   ├── vite.config.js           # Dev proxy and Vitest config
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── index.css            # Design tokens and global styles
│       ├── api/client.js        # The single Axios client
│       ├── app/store.js         # Redux store
│       ├── features/
│       │   ├── interaction/     # Form, list and suggestions state
│       │   ├── chat/            # Chat state
│       │   └── health/          # Backend/agent status
│       ├── components/          # LogInteractionScreen, InteractionForm,
│       │                        # ChatPanel, SentimentSelector, InteractionHistory
│       └── test/                # Vitest setup and helpers
│
└── docs/PROJECT_EXPLAINED.md    # Beginner-friendly walkthrough
```

---

## Author

Abhinav Kante — built as an assignment project.
