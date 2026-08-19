from fastapi import APIRouter

from app.rag.vectorstore import add_documents, list_documents, similarity_search
from app.schemas.requests import RAGIngestRequest, RAGQueryRequest
from app.schemas.responses import RAGIngestResponse, RAGQueryResponse

router = APIRouter(tags=["rag"])


@router.post("/rag/ingest", response_model=RAGIngestResponse)
def ingest_documents(payload: RAGIngestRequest) -> RAGIngestResponse:
    docs = [{"id": item.id, "content": item.content, "metadata": item.metadata} for item in payload.documents]
    count = add_documents(docs)
    return RAGIngestResponse(status="ok", stored_count=count, collection_name="knowledge_base")


@router.post("/rag/query", response_model=RAGQueryResponse)
def query_documents(payload: RAGQueryRequest) -> RAGQueryResponse:
    results = similarity_search(payload.query, limit=payload.top_k)
    return RAGQueryResponse(query=payload.query, results=results)


@router.get("/rag/documents")
def list_documents_route(limit: int = 10):
    return {"documents": list_documents(limit=limit)}
