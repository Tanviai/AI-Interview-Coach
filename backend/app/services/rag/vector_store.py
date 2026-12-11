import os
import json
import chromadb
from typing import List, Dict, Any, Optional
from app.services.rag.document_loader import DocumentChunk

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
CHROMA_PERSIST_DIR = os.path.join(BACKEND_DIR, "data", "chroma_db")
HASH_REGISTRY_PATH = os.path.join(CHROMA_PERSIST_DIR, "indexed_files.json")
COLLECTION_NAME = "interview_knowledge"

class VectorStore:
    """
    Manages persistent ChromaDB vector storage, incremental ingestion,
    embedding generation, and semantic collection queries.
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(VectorStore, cls).__new__(cls)
            cls._instance._init_client()
        return cls._instance

    def _init_client(self):
        os.makedirs(CHROMA_PERSIST_DIR, exist_ok=True)
        # Initialize persistent Chroma client
        self.client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
        
        # Uses Chroma's default fast ONNX all-MiniLM-L6-v2 embedding function
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        self.hash_registry = self._load_hash_registry()

    def _load_hash_registry(self) -> Dict[str, str]:
        if os.path.exists(HASH_REGISTRY_PATH):
            try:
                with open(HASH_REGISTRY_PATH, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save_hash_registry(self):
        try:
            with open(HASH_REGISTRY_PATH, "w", encoding="utf-8") as f:
                json.dump(self.hash_registry, f, indent=2)
        except Exception as e:
            print(f"[VectorStore] Failed to save hash registry: {e}")

    def is_file_unchanged(self, file_path: str, current_hash: str) -> bool:
        """Returns True if the file has already been indexed with the identical SHA256 hash."""
        return self.hash_registry.get(file_path) == current_hash

    def add_chunks(self, chunks: List[DocumentChunk], file_path: Optional[str] = None, file_hash: Optional[str] = None):
        """Adds document chunks and metadata to ChromaDB collection."""
        if not chunks:
            return

        ids = [c.chunk_id for c in chunks]
        documents = [c.text for c in chunks]
        metadatas = [
            {
                "document_name": c.document_name,
                "category": c.category,
                "topic": c.topic,
                "job_role": c.job_role or "General",
                "difficulty": c.difficulty or "Medium",
                "source_path": c.source_path,
                "chunk_index": c.chunk_index,
                "content_hash": c.content_hash
            }
            for c in chunks
        ]

        # Upsert into Chroma collection
        self.collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas
        )

        if file_path and file_hash:
            self.hash_registry[file_path] = file_hash
            self._save_hash_registry()

    def delete_document(self, document_name: str) -> int:
        """Deletes all chunks belonging to a document name."""
        try:
            # Query IDs with matching document_name
            existing = self.collection.get(where={"document_name": document_name})
            ids_to_del = existing.get("ids", [])
            if ids_to_del:
                self.collection.delete(ids=ids_to_del)
            
            # Remove from hash registry
            keys_to_remove = [k for k in self.hash_registry if os.path.basename(k) == document_name]
            for k in keys_to_remove:
                del self.hash_registry[k]
            self._save_hash_registry()

            return len(ids_to_del)
        except Exception as e:
            print(f"[VectorStore] Error deleting document {document_name}: {e}")
            return 0

    def query(
        self,
        query_text: str,
        n_results: int = 4,
        where_filter: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Performs semantic similarity search against the knowledge collection.
        Returns top-N matching chunks with cosine distance, metadata, and document snippets.
        """
        if self.collection.count() == 0:
            return []

        try:
            results = self.collection.query(
                query_texts=[query_text],
                n_results=min(n_results, self.collection.count()),
                where=where_filter
            )

            hits = []
            if results and results.get("ids") and len(results["ids"]) > 0:
                doc_ids = results["ids"][0]
                docs = results["documents"][0]
                metas = results["metadatas"][0]
                distances = results["distances"][0] if results.get("distances") else [0.0] * len(doc_ids)

                for i in range(len(doc_ids)):
                    # Cosine distance in Chroma: similarity = 1 - distance
                    dist = float(distances[i])
                    sim_score = max(0.0, min(1.0, 1.0 - dist))
                    hits.append({
                        "chunk_id": doc_ids[i],
                        "text": docs[i],
                        "metadata": metas[i],
                        "document_name": metas[i].get("document_name", "Unknown"),
                        "category": metas[i].get("category", "General"),
                        "topic": metas[i].get("topic", "General"),
                        "distance": round(dist, 4),
                        "similarity_score": round(sim_score, 4)
                    })

            return hits
        except Exception as e:
            print(f"[VectorStore] Query error: {e}")
            return []

    def get_stats(self) -> Dict[str, Any]:
        """Returns collection metrics: total chunks, documents count, and category breakdown."""
        total_chunks = self.collection.count()
        if total_chunks == 0:
            return {
                "total_chunks": 0,
                "total_documents": 0,
                "categories": {},
                "status": "empty"
            }

        all_meta = self.collection.get(include=["metadatas"])
        metadatas = all_meta.get("metadatas", []) or []

        doc_names = set()
        category_counts = {}

        for m in metadatas:
            if m:
                doc_name = m.get("document_name")
                if doc_name:
                    doc_names.add(doc_name)
                cat = m.get("category", "general")
                category_counts[cat] = category_counts.get(cat, 0) + 1

        return {
            "total_chunks": total_chunks,
            "total_documents": len(doc_names),
            "indexed_files_count": len(self.hash_registry),
            "categories": category_counts,
            "status": "ready"
        }

    def clear(self):
        """Clears all vectors and reset hash registry."""
        self.client.delete_collection(COLLECTION_NAME)
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        self.hash_registry = {}
        self._save_hash_registry()
