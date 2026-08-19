from fastapi import APIRouter

from app.agents.graph import run_agent
from app.schemas.requests import ChatRequest
from app.schemas.responses import ChatResponse

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    result = run_agent(request.query, thread_id=request.thread_id)
    return ChatResponse(**result)
