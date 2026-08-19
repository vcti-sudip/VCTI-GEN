from fastapi import FastAPI

from app.apis.routes.chat import router as chat_router
from app.apis.routes.health import router as health_router
from app.apis.routes.rag import router as rag_router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="LangGraph-based agentic backend with RAG, web tools, and API endpoints.",
    debug=settings.debug,
)

app.include_router(health_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.include_router(rag_router, prefix="/api")


@app.get("/")
def root() -> dict:
    return {"message": settings.app_name, "status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=settings.debug)
