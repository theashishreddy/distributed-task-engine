import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from app.config import settings, BASE_DIR
from app.database import init_db
from app.routers import auth_router, tasks_router, metrics_router, websockets_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan event handler for startup and shutdown routines."""
    # Startup: Initialize Database Tables
    init_db()
    print(f"[*] [{settings.APP_NAME}] Initialized successfully.")
    print(f"[*] Execution Mode: {settings.TASK_EXECUTION_MODE} | Storage: {settings.STORAGE_BACKEND}")
    yield
    # Shutdown routines if any
    print(f"[*] [{settings.APP_NAME}] Shutting down.")

app = FastAPI(
    title=settings.APP_NAME,
    description="Enterprise-grade distributed asynchronous background task and report processing engine.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files & Templates
static_dir = str(BASE_DIR / "app" / "static")
templates_dir = str(BASE_DIR / "app" / "templates")

if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

templates = Jinja2Templates(directory=templates_dir)

# Register API Routers
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(tasks_router, prefix=settings.API_V1_STR)
app.include_router(metrics_router, prefix=settings.API_V1_STR)
app.include_router(websockets_router)

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def serve_dashboard(request: Request):
    """Serves the interactive live task monitoring dashboard."""
    return templates.TemplateResponse(request=request, name="dashboard.html")

@app.get("/health", tags=["Health"])
async def health_check():
    """Simple container & service health probe."""
    return {
        "status": "HEALTHY",
        "app": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "mode": settings.TASK_EXECUTION_MODE
    }
