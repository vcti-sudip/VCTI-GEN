from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.apis.dependencies import get_current_user
from app.databases.conversation_repository import create_conversation, delete_conversation, get_conversation, get_messages, list_conversations, rename_conversation

router = APIRouter(prefix="/conversations", tags=["conversations"])


class ConversationCreate(BaseModel):
    title: str = Field(default="New chat", min_length=1, max_length=120)


class ConversationRename(BaseModel):
    title: str = Field(min_length=1, max_length=120)


@router.get("")
def conversations(search: str | None = Query(default=None), user: dict = Depends(get_current_user)):
    return {"conversations": list_conversations(user["id"], search)}


@router.post("")
def new_conversation(payload: ConversationCreate, user: dict = Depends(get_current_user)):
    return create_conversation(user["id"], payload.title)


@router.get("/{conversation_id}")
def conversation(conversation_id: str, user: dict = Depends(get_current_user)):
    item = get_conversation(conversation_id, user["id"])
    if not item:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {**item, "messages": get_messages(conversation_id, user["id"])}


@router.patch("/{conversation_id}")
def rename(conversation_id: str, payload: ConversationRename, user: dict = Depends(get_current_user)):
    item = rename_conversation(conversation_id, user["id"], payload.title)
    if not item:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return item


@router.delete("/{conversation_id}")
def remove(conversation_id: str, user: dict = Depends(get_current_user)):
    if not delete_conversation(conversation_id, user["id"]):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"deleted": True}
