"""
AI-First CRM HCP Module — FastAPI Backend
==========================================
Main application entry point. Configures CORS, includes routers, and initializes the database.
Run: uvicorn main:app --reload --port 8000
"""

import logging
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from agent.llm import get_model_name, is_configured
from database import engine, Base
from routers import chat, interactions, hcps

load_dotenv()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

# Origins allowed to call this API, comma-separated in CORS_ORIGINS.
DEFAULT_CORS_ORIGINS = (
    "http://localhost:5173,http://127.0.0.1:5173,"
    "http://localhost:5174,http://127.0.0.1:5174,http://localhost:3000"
)
CORS_ORIGINS = [
    origin.strip()
    for origin in (os.getenv("CORS_ORIGINS") or DEFAULT_CORS_ORIGINS).split(",")
    if origin.strip()
]

# Create database tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title="AI-First CRM HCP Module",
    description="Healthcare Professional Interaction Management with LangGraph AI Agent",
    version="1.0.0",
)

# Configure CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat.router)
app.include_router(interactions.router)
app.include_router(hcps.router)


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "service": "AI-First CRM HCP Module",
        "status": "running",
        "version": "1.0.0",
        "endpoints": {
            "chat": "/api/chat",
            "interactions": "/api/interactions",
            "hcps": "/api/hcps",
            "docs": "/docs"
        }
    }


@app.get("/api/health")
async def health_check():
    """API health check.

    The UI uses ``agent_ready`` to decide whether to show the agent as
    active, so these values are read from the real configuration rather
    than hard-coded.
    """
    agent_ready = is_configured()
    return {
        "status": "healthy",
        "groq_configured": agent_ready,
        "agent_ready": agent_ready,
        "model": get_model_name(),
        "database": engine.dialect.name,
    }
