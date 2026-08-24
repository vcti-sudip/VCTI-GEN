from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from app.apis.dependencies import get_current_user, require_admin, require_upload_permission
from app.databases.repositories import get_document_image
from app.rag.indexer import delete_document, index_document, list_documents as list_document_metadata, safe_document_path
from app.rag.ocr import image_root
from app.schemas.responses import DocumentDeleteResponse, DocumentResponse

from app.rag.vectorstore import add_documents
from app.rag.retrieve import similarity_search
from app.schemas.requests import RAGIngestRequest, RAGQueryRequest
from app.schemas.responses import RAGIngestResponse, RAGQueryResponse

router = APIRouter(tags=["rag"])


@router.get("/rag/documents")
def documents(_: dict = Depends(get_current_user)):
    try:
        return {"documents": list_document_metadata()}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Document metadata database is unavailable: {exc}") from exc


@router.post("/rag/documents", response_model=DocumentResponse)
async def upload_document(file: UploadFile = File(...), _: dict = Depends(require_upload_permission)) -> DocumentResponse:
    try:
        filename = file.filename or ""
        path = safe_document_path(filename)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(await file.read())
        return DocumentResponse(**index_document(filename))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/rag/documents/open/{filename:path}")
def open_document(filename: str, _: dict = Depends(get_current_user)) -> FileResponse:
    try:
        path = safe_document_path(filename)
        if not path.is_file():
            raise FileNotFoundError(filename)
        return FileResponse(path, filename=path.name)
    except Exception as exc:
        raise HTTPException(status_code=404, detail="Document not found") from exc


@router.get("/rag/images/{image_id}")
def open_document_image(image_id: str, _: dict = Depends(get_current_user)) -> FileResponse:
    image = get_document_image(image_id)
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")
    root = image_root().resolve()
    path = (root / image["image_path"]).resolve()
    if root not in path.parents or not path.is_file():
        raise HTTPException(status_code=404, detail="Image file not found")
    return FileResponse(path)


@router.delete("/rag/documents/{filename:path}", response_model=DocumentDeleteResponse)
def remove_document(filename: str, _: dict = Depends(require_admin)) -> DocumentDeleteResponse:
    try:
        return DocumentDeleteResponse(**delete_document(filename))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/rag/ingest", response_model=RAGIngestResponse)
def ingest_documents(payload: RAGIngestRequest, _: dict = Depends(require_admin)) -> RAGIngestResponse:
    docs = [{"id": item.id, "content": item.content, "metadata": item.metadata} for item in payload.documents]
    count = add_documents(docs)
    return RAGIngestResponse(status="ok", stored_count=count, collection_name="knowledge_base")


@router.post("/rag/query", response_model=RAGQueryResponse)
def query_documents(payload: RAGQueryRequest, _: dict = Depends(get_current_user)) -> RAGQueryResponse:
    results = similarity_search(payload.query, limit=payload.top_k)
    return RAGQueryResponse(query=payload.query, results=results)


