import os
import shutil
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query
from pydantic import BaseModel

from app.models.user import User
from app.api.deps import get_current_user
from app.services.rag.rag_service import RAGService, CATEGORIES, KNOWLEDGE_BASE_DIR

router = APIRouter()

class SearchQueryIn(BaseModel):
    query: str
    category: Optional[str] = None
    top_k: Optional[int] = 3

class DocumentDeleteIn(BaseModel):
    document_name: str

@router.get("/stats")
def get_knowledge_base_stats(
    current_user: User = Depends(get_current_user)
):
    """Retrieves metrics on the knowledge base: total chunks, documents count, and category breakdown."""
    try:
        stats = RAGService.get_stats()
        return stats
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch knowledge base statistics: {str(e)}"
        )

@router.post("/search")
def search_knowledge_base(
    search_data: SearchQueryIn,
    current_user: User = Depends(get_current_user)
):
    """Executes a semantic similarity search across the knowledge base."""
    if not search_data.query.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Query cannot be empty.")

    try:
        result = RAGService.search(
            query=search_data.query,
            category=search_data.category,
            top_k=search_data.top_k or 3
        )
        return result.model_dump()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {str(e)}"
        )

@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    category: str = Form(...),
    current_user: User = Depends(get_current_user)
):
    """
    Uploads a new PDF, TXT, DOCX, or JSON document to a specific category,
    extracts text, chunks it, and indexes it into ChromaDB.
    """
    category_clean = category.lower().strip()
    if category_clean not in CATEGORIES:
        category_clean = "general"

    filename = file.filename or "uploaded_document.txt"
    ext = os.path.splitext(filename)[1].lower()
    if ext not in [".txt", ".md", ".json", ".pdf", ".docx", ".doc"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Please upload PDF, TXT, MD, DOCX, or JSON."
        )

    cat_dir = os.path.join(KNOWLEDGE_BASE_DIR, category_clean)
    os.makedirs(cat_dir, exist_ok=True)
    destination_path = os.path.join(cat_dir, filename)

    try:
        with open(destination_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Ingest into vector store
        res = RAGService.ingest_file(destination_path, category=category_clean)
        return res
    except Exception as e:
        if os.path.exists(destination_path):
            os.remove(destination_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload and ingest document: {str(e)}"
        )

@router.post("/reindex")
def reindex_knowledge_base(
    force: bool = Query(False, description="Set True to wipe collection and completely re-embed all files"),
    current_user: User = Depends(get_current_user)
):
    """
    Triggers re-indexing across all 12 knowledge categories.
    Skips unchanged files unless force=True.
    """
    try:
        result = RAGService.ingest_all(force_reindex=force)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Re-indexing failed: {str(e)}"
        )

@router.delete("/document")
def delete_document(
    del_data: DocumentDeleteIn,
    current_user: User = Depends(get_current_user)
):
    """Removes a document and all its chunks from the ChromaDB vector collection and disk."""
    if not del_data.document_name.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="document_name is required.")

    try:
        result = RAGService.delete_document(del_data.document_name)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Document deletion failed: {str(e)}"
        )
