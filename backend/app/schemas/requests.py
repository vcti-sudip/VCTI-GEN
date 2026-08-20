from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1)
    conversation_id: Optional[str] = None
    thread_id: Optional[str] = None  # Backwards-compatible alias for older clients.


class DocumentItem(BaseModel):
    id: str
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class RAGIngestRequest(BaseModel):
    documents: List[DocumentItem] = Field(default_factory=list)


class RAGQueryRequest(BaseModel):
    query: str = Field(..., min_length=1)
    top_k: int = 3
