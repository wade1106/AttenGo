"""FastAPI application entry point."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.ai_config import check_ollama_health
from app.api.v1 import router as api_router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    print("🚀 Starting up AttenGo...")

    # Check Ollama health if using local models
    if settings.llm_provider.lower() == "ollama":
        if check_ollama_health():
            print(f"✅ Ollama is running at {settings.llm_base_url}")
        else:
            print(f"⚠️  Warning: Ollama is not accessible at {settings.llm_base_url}")
            print("   AI features will not work until Ollama is started.")

    yield

    # Shutdown
    print("🛑 Shutting down...")


app = FastAPI(
    title="AttenGo API",
    description="Multi-tenant AI Business Platform with LINE Integration",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(api_router, prefix="/api")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "AttenGo API",
        "version": "0.1.0",
        "status": "running",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
    )