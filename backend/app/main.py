"""
AgriGuard AI — FastAPI Application Entry Point
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import os
import logging

from app.core.config import settings
from app.database.session import init_db
from app.api.routes import auth, scan, history, alerts, insights, whatsapp, insurance

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info("AgriGuard AI backend starting up...")
    await init_db()

    # Pre-load ML models in background
    if not settings.MOCK_ML_PIPELINE:
        from app.models.inference import gatekeeper, classifier, segmentation
        logger.info("Pre-loading ML models...")

    # Ensure upload directory exists
    os.makedirs("./uploads", exist_ok=True)
    os.makedirs(settings.FAISS_INDEX_PATH, exist_ok=True)
    os.makedirs(settings.RAG_DOCS_DIR, exist_ok=True)
    os.makedirs(settings.MODEL_WEIGHTS_DIR, exist_ok=True)

    logger.info("AgriGuard AI is ready.")
    yield
    logger.info("AgriGuard AI shutting down.")


app = FastAPI(
    title="AgriGuard AI",
    description="Location-aware, predictive, voice-first crop health advisory system",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files for uploads
if os.path.exists("./uploads"):
    app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Auth"])
app.include_router(scan.router, prefix="/api/v1/scan", tags=["Scan"])
app.include_router(history.router, prefix="/api/v1/history", tags=["History"])
app.include_router(alerts.router, prefix="/api/v1/alerts", tags=["Alerts"])
app.include_router(insights.router, prefix="/api/v1/insights", tags=["Insights"])
app.include_router(whatsapp.router, prefix="/api/v1", tags=["WhatsApp"])
app.include_router(insurance.router, prefix="/api/v1", tags=["Insurance Claim"])


@app.get("/")
async def root():
    return {
        "service": "AgriGuard AI",
        "version": "1.0.0",
        "status": "operational",
        "docs": "/docs",
        "mock_mode": settings.MOCK_ML_PIPELINE,
    }


@app.get("/health")
async def health():
    return {"status": "healthy", "mock_mode": settings.MOCK_ML_PIPELINE}
