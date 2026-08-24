from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"


class ChatResponse(BaseModel):
    answer: str
    tools_used: List[Dict[str, Any]] = Field(default_factory=list)
    sources: List[Any] = Field(default_factory=list)
    thread_id: str


class RAGIngestResponse(BaseModel):
    status: str
    stored_count: int
    collection_name: str


class RAGQueryResponse(BaseModel):
    query: str
    results: List[Dict[str, Any]] = Field(default_factory=list)


class DocumentResponse(BaseModel):
    document_id: str
    filename: str
    file_hash: str | None = None
    status: str
    changed: bool = True
    chunks: int = 0
    file_size: int | None = None
    content_type: str | None = None
    image_count: int = 0


class DocumentDeleteResponse(BaseModel):
    filename: str
    deleted: bool
