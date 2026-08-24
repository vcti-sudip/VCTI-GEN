from __future__ import annotations

import asyncio
import json
import re
from time import perf_counter

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.agents.graph import arun_agent
from app.apis.dependencies import get_current_user
from app.databases.conversation_repository import add_message, add_tool_executions, create_conversation, get_conversation, get_memory_context, opening_message_title, set_opening_message_title, update_conversation_summary
from app.schemas.requests import ChatRequest
from app.schemas.responses import ChatResponse

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, user: dict = Depends(get_current_user)) -> ChatResponse:
    conversation_id, history, _ = _prepare_conversation(request, user)
    add_message(conversation_id, "user", request.query)
    result = await arun_agent(request.query, thread_id=conversation_id, chat_history=history)
    assistant = add_message(conversation_id, "assistant", result["answer"], {"tools_used": result["tools_used"], "sources": result["sources"]})
    add_tool_executions(conversation_id, assistant["id"], result["tools_used"])
    update_conversation_summary(conversation_id, user["id"], request.query, result["answer"])
    result["thread_id"] = conversation_id
    return ChatResponse(**result)


def _prepare_conversation(request: ChatRequest, user: dict) -> tuple[str, list[dict[str, str]], bool]:
    conversation_id = request.conversation_id or request.thread_id
    if conversation_id:
        if not get_conversation(conversation_id, user["id"]):
            raise HTTPException(status_code=404, detail="Conversation not found")
        set_opening_message_title(conversation_id, user["id"], request.query)
    else:
        conversation_id = create_conversation(user["id"], opening_message_title(request.query))["id"]
    summary, recent_messages = get_memory_context(conversation_id, user["id"])
    history = ([{"role": "system", "content": f"Conversation memory summary: {summary}"}] if summary else []) + recent_messages
    return conversation_id, history, bool(history)


def _event(event: str, payload: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(payload)}\n\n"


@router.post("/chat/stream")
async def stream_chat(request: ChatRequest, user: dict = Depends(get_current_user)):
    conversation_id, history, memory_loaded = _prepare_conversation(request, user)

    async def generate():
        started_at = perf_counter()
        add_message(conversation_id, "user", request.query)
        yield _event("conversation", {"conversation_id": conversation_id})
        yield _event("stage", {"stage": "Loading Memory"})
        if memory_loaded:
            yield _event("memory", {"loaded": True, "label": "Context Loaded"})
        yield _event("stage", {"stage": "Routing"})
        query = request.query.lower()
        if any(word in query for word in ("weather", "temperature", "rain", "forecast")):
            yield _event("stage", {"stage": "Calling Weather Tool"})
        elif any(word in query for word in ("document", "fiber", "optical", "rag", "knowledge base")):
            yield _event("stage", {"stage": "Searching Knowledge Base"})
        elif "http" in query or "scrape" in query:
            yield _event("stage", {"stage": "Scraping Page"})
        elif any(word in query for word in ("search", "latest", "news", "web")):
            yield _event("stage", {"stage": "Searching Web"})
        else:
            yield _event("stage", {"stage": "Selecting Tool"})
        yield _event("stage", {"stage": "Generating Answer"})
        task = asyncio.create_task(arun_agent(request.query, conversation_id, history))
        try:
            result = await task
            answer = result["answer"]
            for token in re.findall(r"\S+\s*", answer):
                yield _event("token", {"token": token})
                await asyncio.sleep(0)
            generation_ms = round((perf_counter() - started_at) * 1000)
            assistant = add_message(conversation_id, "assistant", answer, {"tools_used": result["tools_used"], "sources": result["sources"], "generation_ms": generation_ms})
            add_tool_executions(conversation_id, assistant["id"], result["tools_used"])
            update_conversation_summary(conversation_id, user["id"], request.query, answer)
            yield _event("stage", {"stage": "Complete"})
            yield _event("complete", {"conversation_id": conversation_id, "tools_used": result["tools_used"], "sources": result["sources"], "generation_ms": generation_ms})
        except asyncio.CancelledError:
            task.cancel()
            raise
        except Exception as exc:
            # A provider/network failure must not leave an apparently vanished
            # chat. Persist a recoverable assistant turn in this conversation.
            answer = "I could not complete the request because the agent service is temporarily unavailable. Please try again later."
            assistant = add_message(
                conversation_id,
                "assistant",
                answer,
                {"tools_used": [], "sources": [], "error": str(exc)},
            )
            update_conversation_summary(conversation_id, user["id"], request.query, answer)
            yield _event("token", {"token": answer})
            yield _event(
                "complete",
                {"conversation_id": conversation_id, "tools_used": [], "sources": [], "status": "error"},
            )

    return StreamingResponse(generate(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
