# AI-First CRM — HCP Interaction Logger

> An AI-powered Customer Relationship Management system for pharmaceutical field representatives to log, manage, and analyze interactions with Healthcare Professionals (HCPs).

![Tech Stack](https://img.shields.io/badge/React-18-blue?logo=react) ![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green?logo=fastapi) ![LangGraph](https://img.shields.io/badge/LangGraph-Agent-purple) ![Groq](https://img.shields.io/badge/Groq-gemma2--9b--it-orange)

---

## 🏗️ Architecture

```
Frontend (React + Redux + Vite)
    │
    ├── Structured Form Panel ──────┐
    │                               ├── REST API ──► FastAPI Backend
    └── AI Chat Panel ──────────────┘                     │
                                                          ├── LangGraph Agent
                                                          │     └── 5 AI Tools
                                                          │           ├── log_interaction
                                                          │           ├── edit_interaction
                                                          │           ├── suggest_followups
                                                          │           ├── get_hcp_insights
                                                          │           └── search_hcp
                                                          │
                                                          ├── Groq LLM (gemma2-9b-it)
                                                          └── SQLite Database
```

## ✨ Features

- **Dual Input Modes**: Log interactions via a structured form OR conversational AI chat
- **5 LangGraph Agent Tools**:
  1. `log_interaction` — Record HCP meetings, calls, emails with AI entity extraction
  2. `edit_interaction` — Modify existing interaction records via natural language
  3. `suggest_followups` — AI-powered follow-up action recommendations
  4. `get_hcp_insights` — HCP profile analysis with engagement metrics
  5. `search_hcp` — Search HCPs by name, specialty, institution, territory
- **AI-Powered Features**: Sentiment analysis, conversation summarization, entity extraction
- **Voice Notes**: Browser-based speech recognition for hands-free logging
- **Premium UI**: Dark glassmorphism theme with micro-animations

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, Redux Toolkit, Vite, Axios |
| Backend | Python 3.11+, FastAPI, SQLAlchemy |
| AI Agent | LangGraph (StateGraph), LangChain |
| LLM | Groq Cloud — gemma2-9b-it model |
| Database | SQLite (via SQLAlchemy ORM) |
| Font | Google Inter |

## 🚀 Quick Start

### Prerequisites

- **Node.js** 18+ and npm
- **Python** 3.11+
- **Groq API Key** — Get one free at [console.groq.com](https://console.groq.com/keys)

### 1. Clone & Setup Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate   # Windows
# source venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Configure API key
# Edit .env file and add your Groq API key:
# GROQ_API_KEY=gsk_your_actual_key_here

# Seed the database
python seed.py

# Start the server
uvicorn main:app --reload --port 8000
```

### 2. Setup Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

### 3. Open the App

- Frontend: [http://localhost:5173](http://localhost:5173)
- Backend API Docs: [http://localhost:8000/docs](http://localhost:8000/docs)

## 📁 Project Structure

```
├── backend/
│   ├── main.py              # FastAPI entry point
│   ├── database.py          # SQLAlchemy setup
│   ├── models.py            # ORM models (HCP, Interaction, Product)
│   ├── schemas.py           # Pydantic schemas
│   ├── seed.py              # Database seeder
│   ├── requirements.txt     # Python dependencies
│   ├── .env                 # Environment variables
│   ├── agent/
│   │   ├── graph.py         # LangGraph StateGraph definition
│   │   └── tools.py         # 5 LangGraph tool definitions
│   └── routers/
│       ├── chat.py          # AI chat endpoint
│       ├── interactions.py  # CRUD endpoints
│       └── hcps.py          # HCP search endpoints
│
├── frontend/
│   ├── src/
│   │   ├── main.jsx         # React entry point
│   │   ├── App.jsx          # Main app component
│   │   ├── index.css        # Design system & global styles
│   │   ├── app/store.js     # Redux store
│   │   ├── features/
│   │   │   ├── interaction/interactionSlice.js
│   │   │   └── chat/chatSlice.js
│   │   └── components/
│   │       ├── LogInteractionScreen.jsx
│   │       ├── InteractionForm.jsx
│   │       ├── ChatPanel.jsx
│   │       ├── SentimentSelector.jsx
│   │       └── InteractionHistory.jsx
│   └── package.json
│
└── README.md
```

## 🧠 LangGraph Agent Architecture

The agent uses a **StateGraph** with the following flow:

```
START → Agent Node → (tool_call?) → Tool Node → Agent Node → ... → END
```

- **Agent Node**: Invokes Groq LLM (gemma2-9b-it) with system prompt and conversation history
- **Tool Node**: Executes the selected tool(s) and returns results to the agent
- **Conditional Edge**: Routes to tool execution if LLM requests a tool, otherwise ends
- **Memory**: `MemorySaver` checkpointer maintains conversation state across turns

### Tool Details

| Tool | Purpose | Key Logic |
|------|---------|-----------|
| `log_interaction` | Log new HCP interaction | Extracts entities from natural language, finds/creates HCP, persists to DB |
| `edit_interaction` | Modify existing interaction | Accepts ID + fields to update, tracks before/after changes |
| `suggest_followups` | AI follow-up suggestions | Analyzes interaction context (sentiment, topics) and generates 5 actions |
| `get_hcp_insights` | HCP profile + analytics | Aggregates interaction history, computes engagement score |
| `search_hcp` | Search HCP database | Fuzzy search across name, specialty, institution, territory |

## 🎨 UI Design

The interface features a **split-panel layout**:
- **Left Panel**: Structured form with HCP autocomplete, date/time pickers, sentiment selector, voice note capture, and AI-suggested follow-ups
- **Right Panel**: Conversational AI chat for natural language interaction logging
- **Bottom**: Interaction history grid with animated cards

Design highlights:
- Dark glassmorphism theme
- Google Inter typography
- Micro-animations (fade-in, slide, pulse)
- Sentiment emoji indicators (😊 / 😐 / 😞)
- Responsive layout with mobile support

## 📝 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/chat` | Send message to AI agent |
| GET | `/api/interactions` | List all interactions |
| POST | `/api/interactions` | Create interaction |
| PUT | `/api/interactions/{id}` | Update interaction |
| DELETE | `/api/interactions/{id}` | Delete interaction |
| GET | `/api/hcps` | List/search HCPs |
| GET | `/api/hcps/{id}` | Get HCP details |

## 🔑 Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `GROQ_API_KEY` | Groq Cloud API key | Yes |
| `DATABASE_URL` | Database connection string | No (defaults to SQLite) |

## License

This project was built as part of an assignment for Unstop/Round 1 Interview.
