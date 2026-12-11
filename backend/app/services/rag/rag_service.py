import os
import shutil
from typing import List, Dict, Any, Optional
from app.services.rag.document_loader import DocumentLoader, DocumentChunk
from app.services.rag.vector_store import VectorStore
from app.services.rag.retriever import RetrieverService, RetrievalResult

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
KNOWLEDGE_BASE_DIR = os.path.join(BACKEND_DIR, "knowledge_base")

CATEGORIES = [
    "python",
    "java",
    "cpp",
    "dsa",
    "sql",
    "dbms",
    "operating_system",
    "computer_networks",
    "machine_learning",
    "data_science",
    "hr_interviews",
    "behavioral_interviews"
]

class RAGService:
    """
    Unified manager for the knowledge base: file ingestion, incremental re-indexing,
    vector storage synchronization, and semantic retrieval coordination.
    """

    @classmethod
    def ensure_directories(cls):
        """Creates the 12 knowledge base category folders if not already present."""
        os.makedirs(KNOWLEDGE_BASE_DIR, exist_ok=True)
        for cat in CATEGORIES:
            os.makedirs(os.path.join(KNOWLEDGE_BASE_DIR, cat), exist_ok=True)

    @classmethod
    def ingest_all(cls, force_reindex: bool = False) -> Dict[str, Any]:
        """
        Scans knowledge_base directory and ingests all supported documents into ChromaDB.
        Skips unchanged files unless force_reindex is True.
        """
        cls.ensure_directories()
        store = VectorStore()
        if force_reindex:
            store.clear()

        indexed_count = 0
        skipped_count = 0
        total_chunks = 0
        errors = []

        for root, _, files in os.walk(KNOWLEDGE_BASE_DIR):
            parent_dir = os.path.basename(root)
            category = parent_dir if parent_dir in CATEGORIES else "general"

            for file in files:
                ext = os.path.splitext(file)[1].lower()
                if ext not in [".txt", ".md", ".json", ".pdf", ".docx", ".doc"]:
                    continue

                file_path = os.path.join(root, file)
                try:
                    file_hash = DocumentLoader.compute_sha256(file_path)

                    if not force_reindex and store.is_file_unchanged(file_path, file_hash):
                        skipped_count += 1
                        continue

                    # Load and chunk
                    chunks = DocumentLoader.load_document(file_path, category=category)
                    if chunks:
                        store.add_chunks(chunks, file_path=file_path, file_hash=file_hash)
                        indexed_count += 1
                        total_chunks += len(chunks)
                    else:
                        errors.append(f"No valid text extracted from {file}")
                except Exception as e:
                    errors.append(f"Failed to ingest {file}: {str(e)}")

        stats = store.get_stats()
        return {
            "status": "success",
            "indexed_files": indexed_count,
            "skipped_unchanged": skipped_count,
            "new_chunks_added": total_chunks,
            "errors": errors,
            "current_stats": stats
        }

    @classmethod
    def ingest_file(cls, file_path: str, category: str) -> Dict[str, Any]:
        """Ingests a single uploaded document directly into the vector store."""
        store = VectorStore()
        file_hash = DocumentLoader.compute_sha256(file_path)
        chunks = DocumentLoader.load_document(file_path, category=category)
        if not chunks:
            raise ValueError(f"Could not extract text or generate chunks from {file_path}")

        store.add_chunks(chunks, file_path=file_path, file_hash=file_hash)
        return {
            "status": "success",
            "document_name": os.path.basename(file_path),
            "category": category,
            "chunks_added": len(chunks)
        }

    @classmethod
    def delete_document(cls, document_name: str) -> Dict[str, Any]:
        """Removes a document from the vector collection and disk if present."""
        store = VectorStore()
        deleted_chunks = store.delete_document(document_name)

        # Remove from knowledge base directory if file exists
        deleted_file = False
        for root, _, files in os.walk(KNOWLEDGE_BASE_DIR):
            if document_name in files:
                try:
                    os.remove(os.path.join(root, document_name))
                    deleted_file = True
                except Exception as e:
                    print(f"[RAGService] Error removing file {document_name} from disk: {e}")

        return {
            "status": "success",
            "document_name": document_name,
            "chunks_removed": deleted_chunks,
            "file_deleted_from_disk": deleted_file
        }

    @classmethod
    def get_stats(cls) -> Dict[str, Any]:
        """Returns vector database metrics and available categories."""
        cls.ensure_directories()
        store = VectorStore()
        stats = store.get_stats()
        stats["available_categories"] = CATEGORIES
        return stats

    @classmethod
    def search(
        cls,
        query: str,
        category: Optional[str] = None,
        top_k: int = 3
    ) -> RetrievalResult:
        """Executes semantic search against the knowledge collection."""
        return RetrieverService.retrieve(query=query, category=category, top_k=top_k)
