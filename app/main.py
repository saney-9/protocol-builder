"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.config import settings
from app.core.database import Neo4jConnection, init_database
from app.api.routes import study, protocol, auth, ai, review, upload
from app.services.auth_service import AuthService


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")

    # Initialize database
    if Neo4jConnection.verify_connectivity():
        init_database()
        logger.info("Database initialization complete")
        # Seed default admin user
        AuthService().seed_admin()
    else:
        logger.warning(
            "Neo4j is not available. The API will start but database "
            "operations will fail. Ensure Neo4j is running."
        )

    yield

    # Shutdown
    Neo4jConnection.close()
    logger.info("Application shutdown complete")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Clinical Protocol Generation Tool — generates structured, "
        "ICH M11-compliant clinical trial protocols from structured study data. "
        "Built with USDM graph model, SPIRIT validation, and automated document export."
    ),
    lifespan=lifespan,
)

# CORS — allow Streamlit frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(auth.router, prefix="/api/v1")
app.include_router(study.router, prefix="/api/v1")
app.include_router(protocol.router, prefix="/api/v1")
app.include_router(ai.router, prefix="/api/v1")
app.include_router(review.router, prefix="/api/v1")
app.include_router(upload.router, prefix="/api/v1")


@app.get("/", tags=["Health"])
def root():
    return {
        "application": settings.app_name,
        "version": settings.app_version,
        "status": "running",
    }


@app.get("/health", tags=["Health"])
def health_check():
    db_ok = Neo4jConnection.verify_connectivity()
    return {
        "status": "healthy" if db_ok else "degraded",
        "database": "connected" if db_ok else "disconnected",
    }
