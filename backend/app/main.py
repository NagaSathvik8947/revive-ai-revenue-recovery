from contextlib import asynccontextmanager
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.webhooks import router as webhooks_router
from app.db.base import Base
from app.db.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager handling application startup and shutdown events."""
    try:
        # Create tables on application server startup
        Base.metadata.create_all(bind=engine)
    except Exception:
        # Operational fallback if database server is offline or pending Alembic migrations
        pass
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="REVIVE — Autonomous Revenue Recovery Intelligence Backend API",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Enable CORS for future React frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", status_code=status.HTTP_200_OK, tags=["Health"])
def health_check():
    """Health check endpoint indicating backend availability."""
    return {
        "status": "healthy",
        "service": "REVIVE Autonomous Revenue Recovery Intelligence Backend",
        "version": "0.1.0",
        "environment": settings.ENVIRONMENT
    }


# Include API routers under /api/v1
app.include_router(webhooks_router, prefix=settings.API_V1_STR)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True
    )
