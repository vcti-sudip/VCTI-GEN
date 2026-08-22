from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.apis.routes.chat import router as chat_router
from app.apis.routes.auth import router as auth_router
from app.apis.routes.conversations import router as conversations_router
from app.apis.routes.admin import router as admin_router
from app.apis.routes.health import router as health_router
from app.apis.routes.rag import router as rag_router
from app.core.config import settings
from app.agents.checkpointer import close_checkpointer, setup_checkpointer
from app.databases.auth_repository import ensure_admin_user
from app.databases.connection import init_db

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="LangGraph-based agentic backend with RAG, web tools, and API endpoints.",
    debug=settings.debug,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def initialize_database() -> None:
    init_db()
    ensure_admin_user()
    await setup_checkpointer()


@app.on_event("shutdown")
async def close_database_checkpointer() -> None:
    await close_checkpointer()


app.include_router(health_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(conversations_router, prefix="/api")
app.include_router(admin_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.include_router(rag_router, prefix="/api")


@app.get("/")
def root() -> dict:
    return {"message": settings.app_name, "status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=settings.debug)
