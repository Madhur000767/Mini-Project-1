"""FastAPI Application Entry Point for RetainIQ."""

import os
import sys
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Ensure root directory is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Ensure Windows C-runtime DLLs for scikit-learn are registered
if os.name == "nt":
    for p in sys.path:
        candidate = Path(p) / "sklearn" / ".libs"
        if candidate.exists():
            try:
                os.add_dll_directory(str(candidate.resolve()))
            except Exception:
                pass

from backend.routes.health import router as health_router
from backend.routes.auth import router as auth_router
from backend.routes.dashboard import router as dashboard_router
from backend.routes.customers import router as customers_router
from backend.routes.predict import router as predict_router
from backend.routes.history import router as history_router
from backend.routes.groq_ai import router as groq_ai_router
from backend.services.engine_service import get_engine_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Warm up engine and database connection
    srv = get_engine_service()
    print("RetainIQ FastAPI initialized. Models: Churn & CLV ready. Database connected.")
    yield


app = FastAPI(
    title="RetainIQ API",
    description="Predictive Customer Retention Engine & Lifetime Value API",
    version="2.0.0",
    lifespan=lifespan
)

# CORS Middleware for local frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Route Handlers
app.include_router(health_router)
app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(customers_router)
app.include_router(predict_router)
app.include_router(history_router)
app.include_router(groq_ai_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
