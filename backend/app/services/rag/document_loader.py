import os
import re
import json
import hashlib
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

class DocumentChunk(BaseModel):
    chunk_id: str
    text: str
    document_name: str
    category: str
    topic: str
    job_role: Optional[str] = "General"
    difficulty: Optional[str] = "Medium"
    source_path: str
    chunk_index: int
    content_hash: str

class DocumentLoader:
    """
    Loads, cleans, chunks, and extracts rich metadata from PDF, TXT, MD, DOCX, and JSON documents.
    """

    @staticmethod
    def compute_sha256(file_path: str) -> str:
        """Computes SHA-256 hash of a file for change and duplicate detection."""
        hasher = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(65536):
                hasher.update(chunk)
        return hasher.hexdigest()

    @staticmethod
    def clean_text(raw_text: str) -> str:
        """Normalizes whitespace and removes unprintable control characters."""
        if not raw_text:
            return ""
        # Remove null bytes and non-printable control chars (except standard newlines/tabs)
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", raw_text)
        # Normalize carriage returns and multiple newlines
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    @classmethod
    def extract_text_from_file(cls, file_path: str) -> str:
        """Extracts text content according to file extension."""
        ext = os.path.splitext(file_path)[1].lower()

        if ext in [".txt", ".md"]:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()

        elif ext == ".json":
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                data = json.load(f)
            # If JSON is an array of QA objects or dictionary
            if isinstance(data, list):
                chunks_text = []
                for item in data:
                    if isinstance(item, dict):
                        parts = []
                        if "topic" in item:
                            parts.append(f"Topic: {item['topic']}")
                        if "question" in item:
                            parts.append(f"Question: {item['question']}")
                        if "reference_answer" in item:
                            parts.append(f"Reference Answer: {item['reference_answer']}")
                        if "key_concepts" in item:
                            parts.append(f"Key Concepts: {', '.join(item['key_concepts'])}")
                        chunks_text.append("\n".join(parts))
                    else:
                        chunks_text.append(str(item))
                return "\n\n---\n\n".join(chunks_text)
            elif isinstance(data, dict):
                return json.dumps(data, indent=2)

        elif ext == ".pdf":
            try:
                import pypdf
                reader = pypdf.PdfReader(file_path)
                pages_text = [page.extract_text() or "" for page in reader.pages]
                return "\n\n".join(pages_text)
            except Exception as e:
                print(f"[DocumentLoader] Error reading PDF {file_path}: {e}")
                return ""

        elif ext in [".docx", ".doc"]:
            try:
                import docx
                doc = docx.Document(file_path)
                return "\n\n".join([p.text for p in doc.paragraphs if p.text.strip()])
            except Exception as e:
                print(f"[DocumentLoader] Error reading DOCX {file_path}: {e}")
                return ""

        return ""

    @classmethod
    def chunk_text(cls, text: str, chunk_size: int = 500, chunk_overlap: int = 80) -> List[str]:
        """
        Splits text into overlapping chunks, respecting paragraph or section boundaries where possible.
        """
        if not text:
            return []

        # Split into paragraph / topic units first
        paragraphs = text.split("\n\n")
        chunks = []
        current_chunk = ""

        for p in paragraphs:
            p = p.strip()
            if not p:
                continue

            if len(current_chunk) + len(p) + 2 <= chunk_size:
                current_chunk = f"{current_chunk}\n\n{p}".strip()
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                
                # If paragraph itself is larger than chunk_size, split by sliding window
                if len(p) > chunk_size:
                    start = 0
                    while start < len(p):
                        end = min(start + chunk_size, len(p))
                        chunks.append(p[start:end].strip())
                        if end >= len(p):
                            break
                        start += (chunk_size - chunk_overlap)
                    current_chunk = ""
                else:
                    # Overlap with end of previous chunk if available
                    overlap_prefix = current_chunk[-chunk_overlap:] if len(current_chunk) >= chunk_overlap else ""
                    current_chunk = f"{overlap_prefix}\n{p}".strip()

        if current_chunk:
            chunks.append(current_chunk)

        return [c for c in chunks if len(c.strip()) > 30]

    @classmethod
    def parse_metadata(cls, file_path: str, chunk_text: str, category: str) -> Dict[str, Any]:
        """Extracts topic, difficulty, and job role heuristics from chunk header or filename."""
        doc_name = os.path.basename(file_path)
        topic = "General"
        difficulty = "Medium"
        job_role = "Software Engineer"

        # Look for explicit '# Topic: ...' or 'Topic: ...'
        topic_match = re.search(r"(?:#+\s*)?Topic:\s*([^\n\r]+)", chunk_text, re.IGNORECASE)
        if topic_match:
            topic = topic_match.group(1).strip()
        else:
            clean_name = os.path.splitext(doc_name)[0].replace("_", " ").title()
            topic = clean_name

        # Infer difficulty
        if any(w in chunk_text.lower() for w in ["advanced", "internals", "architectural", "bcnf", "distributed"]):
            difficulty = "Hard"
        elif any(w in chunk_text.lower() for w in ["fundamentals", "basics", "1nf", "preconditions"]):
            difficulty = "Easy"

        # Map category to primary job role
        role_map = {
            "python": "Backend / Python Engineer",
            "java": "Java / Backend Engineer",
            "cpp": "Systems / C++ Engineer",
            "dsa": "Software Engineer (DSA)",
            "sql": "Database / Backend Engineer",
            "dbms": "Backend / Systems Architect",
            "operating_system": "Systems Engineer",
            "computer_networks": "Network / Backend Engineer",
            "machine_learning": "Machine Learning Engineer",
            "data_science": "Data Scientist",
            "hr_interviews": "All Roles (HR)",
            "behavioral_interviews": "All Roles (Behavioral)"
        }
        job_role = role_map.get(category.lower(), "Software Engineer")

        return {
            "topic": topic,
            "difficulty": difficulty,
            "job_role": job_role
        }

    @classmethod
    def load_document(cls, file_path: str, category: Optional[str] = None) -> List[DocumentChunk]:
        """Loads a single file, chunks it, and returns a list of DocumentChunk instances."""
        if not os.path.exists(file_path):
            return []

        doc_name = os.path.basename(file_path)
        if not category:
            parent_dir = os.path.basename(os.path.dirname(file_path))
            category = parent_dir if parent_dir != "knowledge_base" else "general"

        raw_text = cls.extract_text_from_file(file_path)
        cleaned = cls.clean_text(raw_text)
        if not cleaned:
            return []

        file_hash = cls.compute_sha256(file_path)
        text_chunks = cls.chunk_text(cleaned)

        result_chunks = []
        for idx, chunk_str in enumerate(text_chunks):
            meta = cls.parse_metadata(file_path, chunk_str, category)
            chunk_id = f"{file_hash[:12]}_{idx}"
            result_chunks.append(DocumentChunk(
                chunk_id=chunk_id,
                text=chunk_str,
                document_name=doc_name,
                category=category,
                topic=meta["topic"],
                job_role=meta["job_role"],
                difficulty=meta["difficulty"],
                source_path=file_path,
                chunk_index=idx,
                content_hash=file_hash
            ))

        return result_chunks
