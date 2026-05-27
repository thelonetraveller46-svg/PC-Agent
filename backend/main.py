"""
Product Care Orchestrator Agent - Main Application
# Reloading for indexing sync
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from backend.config import settings
from backend.database import init_db
from backend.routers import chat, mail, upload, health, feedback, integrations, standup
from backend.data.mock_data import initialize_mock_data
from backend.agent.instances import knowledge_base
from backend.database import AsyncSessionLocal
from backend.agent.pcn_processor import start_pcn_processor
import os
import uvicorn
import asyncio

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown logic"""
    # Startup
    print("🚀 Starting Product Care Orchestrator Agent...")
    
    # Initialize database
    await init_db()
    print("✅ Database initialized")
    
    # Ensure uploads directory exists
    os.makedirs("backend/uploads", exist_ok=True)
    print("✅ Uploads directory ready")
    
    # Initialize mock data
    async with AsyncSessionLocal() as session:
        await initialize_mock_data(session)
    
    # Initialize knowledge base in background
    # Use to_thread to run the sync indexing in a background thread
    asyncio.create_task(asyncio.to_thread(knowledge_base.initialize_with_sample_knowledge))
    print("⏳ Knowledge base indexing started in background...")
    
    # Start PCN Background Processor
    start_pcn_processor()
    print("✅ PCN Background Processor started")
    
    print(f"🌐 Server running at http://{settings.HOST}:{settings.PORT}")
    print("📱 Open the web interface in your browser!")
    
    yield
    
    # Shutdown
    print("👋 Shutting down Product Care Orchestrator Agent...")

# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat.router)
app.include_router(mail.router)
app.include_router(upload.router)
app.include_router(health.router)
app.include_router(feedback.router)
app.include_router(integrations.router)
app.include_router(standup.router)

# Mount static files (frontend)
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")

# Extended /api/health is handled by health.router

if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
