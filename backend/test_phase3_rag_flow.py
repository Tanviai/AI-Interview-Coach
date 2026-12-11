import os
import sys
import json
import time
import requests
import chromadb
from typing import Dict, Any

from app.services.rag.document_loader import DocumentLoader
from app.services.rag.vector_store import VectorStore
from app.services.rag.retriever import RetrieverService
from app.services.rag.rag_service import RAGService, KNOWLEDGE_BASE_DIR
from app.services.evaluation_service import EvaluationService
from app.services.llm_service import LLMService
from app.db.session import SessionLocal
from app.models.interview import Interview, InterviewQuestion
from app.models.user import User

BASE_URL = "http://127.0.0.1:8001"
os.environ["SKIP_TTS"] = "1"

def test_1_pdf_ingestion():
    print("\n--- [Test 1] PDF Ingestion & Text Extraction ---")
    pdf_path = os.path.join(KNOWLEDGE_BASE_DIR, "computer_networks", "dns_architecture.pdf")
    assert os.path.exists(pdf_path), f"Sample PDF not found at {pdf_path}"
    
    extracted_text = DocumentLoader.extract_text_from_file(pdf_path)
    print(f"[OK] Extracted {len(extracted_text)} characters from PDF.")
    print(f"[OK] PDF Sample: \"{extracted_text[:120]}...\"")
    assert "DNS" in extracted_text or "Hierarchy" in extracted_text, "Failed to extract key text from PDF."
    
    chunks = DocumentLoader.load_document(pdf_path, category="computer_networks")
    print(f"[OK] Generated {len(chunks)} chunks from PDF document.")
    assert len(chunks) > 0, "PDF chunking returned 0 chunks."

def test_2_chunk_generation():
    print("\n--- [Test 2] Chunk Generation & Overlap Boundaries ---")
    sample_text = (
        "Topic: Operating System Memory\n\n"
        "Virtual memory decouples process logical addresses from physical RAM. " * 8 +
        "\n\n"
        "Page tables maintain the mapping between virtual page numbers and physical frames. " * 8
    )
    chunks = DocumentLoader.chunk_text(sample_text, chunk_size=300, chunk_overlap=50)
    print(f"[OK] Split text into {len(chunks)} chunks with overlapping boundaries.")
    assert len(chunks) >= 2, "Expected text to be split into multiple chunks."
    for idx, c in enumerate(chunks):
        assert len(c) <= 450, f"Chunk {idx} exceeds sensible maximum length."

def test_3_embedding_and_4_chromadb_storage():
    print("\n--- [Test 3 & 4] Embedding Generation & ChromaDB Persistence ---")
    store = VectorStore()
    stats = store.get_stats()
    print(f"[OK] ChromaDB Total Indexed Chunks: {stats['total_chunks']}")
    print(f"[OK] Total Distinct Documents: {stats['total_documents']}")
    print(f"[OK] Category Breakdown: {json.dumps(stats['categories'], indent=2)}")
    assert stats["total_chunks"] >= 50, f"Expected at least 50 chunks indexed, found {stats['total_chunks']}"
    assert "python" in stats["categories"], "Missing python category chunks."
    assert "dbms" in stats["categories"], "Missing dbms category chunks."
    assert "dsa" in stats["categories"], "Missing dsa category chunks."

def test_5_semantic_retrieval():
    print("\n--- [Test 5] Semantic Similarity Retrieval ---")
    query = "Explain 2NF vs 3NF and normalization in relational databases"
    res = RetrieverService.retrieve(query=query, top_k=3)
    
    print(f"[OK] Query: \"{query}\"")
    print(f"[OK] Found: {res.found} (Grounding Mode: {res.grounding_mode})")
    print(f"[OK] Top Matching Sources:")
    for idx, s in enumerate(res.sources):
        print(f"     {idx+1}. {s.document_name} | Topic: {s.topic} | Match Score: {round(s.similarity_score * 100, 1)}%")
    
    assert res.found, "Expected relevant chunks to be retrieved for database normalization."
    assert any("dbms" in s.category.lower() or "sql" in s.category.lower() for s in res.sources), "Retrieved sources should include DBMS/SQL category."

def test_6_metadata_filtering():
    print("\n--- [Test 6] Metadata Filtering by Category ---")
    query = "memory management and garbage collection"
    
    # Filter by category = 'python'
    python_res = RetrieverService.retrieve(query=query, category="python", top_k=2)
    assert python_res.found, "Expected python memory management chunks."
    for s in python_res.sources:
        print(f"[OK] Python Filter Hit: {s.document_name} (Category: {s.category})")
        assert s.category == "python", f"Expected category 'python', got '{s.category}'"
    
    # Filter by category = 'java'
    java_res = RetrieverService.retrieve(query=query, category="java", top_k=2)
    assert java_res.found, "Expected java memory management chunks."
    for s in java_res.sources:
        print(f"[OK] Java Filter Hit: {s.document_name} (Category: {s.category})")
        assert s.category == "java", f"Expected category 'java', got '{s.category}'"

def test_7_question_generation_with_rag():
    print("\n--- [Test 7] RAG-Augmented Question Generation ---")
    class MockSession:
        id = 999
        role = "Backend Engineer"
        company = "Stripe"
        difficulty = "Hard"
        experience_level = "Senior"
        type = "Technical"
        duration_minutes = 15
        persona = "Friendly"

    session = MockSession()
    q1_data = LLMService.generate_first_question(session=session)
    print(f"[OK] Q1 Generated: \"{q1_data['question_text']}\"")
    print(f"[OK] Q1 Grounding Mode: {q1_data.get('grounding_mode')}")
    print(f"[OK] Q1 Retrieved Sources Count: {len(q1_data.get('retrieved_sources', []))}")
    
    assert q1_data["question_text"], "Generated question must not be empty."
    assert q1_data.get("grounding_mode") == "rag_grounded", "Question 1 should be grounded in RAG knowledge."
    assert len(q1_data.get("retrieved_sources", [])) > 0, "Question 1 should carry source citations."

def test_8_answer_evaluation_with_rag():
    print("\n--- [Test 8] RAG-Augmented Answer Evaluation ---")
    question = "Can you explain the difference between 2NF and 3NF in database normalization?"
    candidate_answer = (
        "In 2NF, a table must be in 1NF and have no partial dependencies on composite primary keys; all non-key attributes must depend on the whole key. "
        "In 3NF, it must be in 2NF and have no transitive dependencies, meaning non-key columns cannot depend on other non-key columns. "
        "For example, separating employee department details into a distinct department table prevents update anomalies."
    )
    
    eval_res = EvaluationService.evaluate_answer(
        question_text=question,
        user_answer=candidate_answer,
        role="Backend Engineer",
        interview_type="Technical"
    )
    
    print(f"[OK] Overall Score: {eval_res.overall_score}/10")
    print(f"[OK] Grounding Mode: {eval_res.grounding_mode}")
    print(f"[OK] Sources Used: {len(eval_res.retrieved_sources)}")
    print(f"[OK] Strengths: {eval_res.strengths}")
    print(f"[OK] Missing Concepts: {eval_res.missing_concepts}")
    
    assert eval_res.grounding_mode == "rag_grounded", "Evaluation should be marked as RAG grounded."
    assert len(eval_res.retrieved_sources) > 0, "Evaluation should retain retrieved knowledge sources."
    assert eval_res.overall_score >= 6.0, "Accurate answer should receive a passing score."

def test_9_handling_irrelevant_query():
    print("\n--- [Test 9] Handling Irrelevant Query (Threshold Filtering) ---")
    irrelevant_query = "quantum alien planetary cooking recipe for spacecraft 84920348"
    res = RetrieverService.retrieve(query=irrelevant_query, top_k=3)
    
    print(f"[OK] Irrelevant Query: \"{irrelevant_query}\"")
    print(f"[OK] Found: {res.found}")
    print(f"[OK] Grounding Mode: {res.grounding_mode}")
    print(f"[OK] Sources Returned: {len(res.sources)}")
    
    assert not res.found, "Irrelevant query should not pass similarity threshold."
    assert res.grounding_mode == "general_knowledge", "Should fall back to general_knowledge."

def test_10_handling_empty_knowledge_base():
    print("\n--- [Test 10] Handling Empty Knowledge Base Gracefully ---")
    # Query ChromaDB with non-existent category
    empty_res = RetrieverService.retrieve(query="What is a hash table?", category="non_existent_category_xyz")
    
    print(f"[OK] Empty Category Query Found: {empty_res.found}")
    print(f"[OK] Fallback Grounding Mode: {empty_res.grounding_mode}")
    print(f"[OK] Sources: {empty_res.sources}")
    
    assert not empty_res.found, "Non-existent category should yield empty results."
    assert empty_res.grounding_mode == "general_knowledge", "Empty category must fall back safely."

def test_11_compare_rag_enabled_vs_disabled():
    print("\n--- [Test 11] Comparative Analysis: RAG-Enabled vs RAG-Disabled Evaluation ---")
    question = "Explain how the Python Global Interpreter Lock (GIL) affects multithreading and memory management."
    candidate_answer = "Python has a lock that stops multiple threads from executing at once. It uses reference counting."
    
    # 1. RAG-Enabled (standard)
    eval_rag = EvaluationService.evaluate_answer(question_text=question, user_answer=candidate_answer, role="Python Developer")
    
    # 2. RAG-Disabled (Simulate by querying without reference context)
    eval_no_rag = EvaluationService._generate_rubric_evaluation(
        question_text=question,
        answer=candidate_answer,
        role="Python Developer",
        interview_type="Technical",
        rag_res=None
    )
    
    print(f"\n[Comparison Results]")
    print(f"| Metric                      | RAG Enabled              | RAG Disabled (General)   |")
    print(f"|-----------------------------|--------------------------|--------------------------|")
    print(f"| Grounding Mode              | {eval_rag.grounding_mode:<24} | {eval_no_rag.grounding_mode:<24} |")
    print(f"| Sources Cited               | {len(eval_rag.retrieved_sources):<24} | {len(eval_no_rag.retrieved_sources):<24} |")
    print(f"| Missing Concepts Identified | {len(eval_rag.missing_concepts):<24} | {len(eval_no_rag.missing_concepts):<24} |")
    print(f"| Overall Score               | {eval_rag.overall_score:<24} | {eval_no_rag.overall_score:<24} |")
    print(f"| Summary Sample              | \"{eval_rag.summary[:40]}...\" | \"{eval_no_rag.summary[:40]}...\" |")
    
    assert eval_rag.grounding_mode == "rag_grounded"
    assert eval_no_rag.grounding_mode == "general_knowledge"

def test_12_backend_rag_api_endpoints():
    print("\n--- [Test 12] Backend RAG Management API Endpoints ---")
    
    # Check if live server is up; if not, use in-memory TestClient
    client = None
    use_live = False
    try:
        r = requests.get(f"{BASE_URL}/api/v1/health", timeout=1)
        if r.status_code == 200:
            use_live = True
    except Exception:
        use_live = False

    if use_live:
        print("[OK] Testing against live FastAPI server on port 8001.")
        login_r = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
            "email": "tanvimangal89@gmail.com",
            "password": "Tanvi123@"
        })
        token = login_r.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # 1. GET /api/v1/rag/stats
        stats_r = requests.get(f"{BASE_URL}/api/v1/rag/stats", headers=headers)
        assert stats_r.status_code == 200, f"Stats failed: {stats_r.text}"
        stats_data = stats_r.json()
        print(f"[OK] GET /api/v1/rag/stats -> Total Chunks: {stats_data.get('total_chunks')}, Total Docs: {stats_data.get('total_documents')}")
        
        # 2. POST /api/v1/rag/search
        search_r = requests.post(f"{BASE_URL}/api/v1/rag/search", json={
            "query": "TCP 3-way handshake and TIME_WAIT state",
            "category": "computer_networks",
            "top_k": 2
        }, headers=headers)
        assert search_r.status_code == 200, f"Search failed: {search_r.text}"
        search_res = search_r.json()
        print(f"[OK] POST /api/v1/rag/search -> Found: {search_res.get('found')}, Top Hit: {search_res.get('sources', [{}])[0].get('topic')}")
        assert search_res.get("found"), "Expected search to return relevant network sources."
        
        # 3. POST /api/v1/rag/reindex
        reindex_r = requests.post(f"{BASE_URL}/api/v1/rag/reindex?force=false", headers=headers)
        assert reindex_r.status_code == 200, f"Reindex failed: {reindex_r.text}"
        reindex_res = reindex_r.json()
        print(f"[OK] POST /api/v1/rag/reindex -> Status: {reindex_res.get('status')}, Skipped Unchanged: {reindex_res.get('skipped_unchanged')}")
    else:
        print("[OK] Live server not listening; testing endpoints in-process via FastAPI router handlers.")
        from app.api.v1.rag import (
            get_knowledge_base_stats,
            search_knowledge_base,
            reindex_knowledge_base,
            SearchQueryIn
        )
        from app.models.user import User
        
        test_user = User(id=1, email="tanvimangal89@gmail.com")
        
        # 1. GET /api/v1/rag/stats
        stats_data = get_knowledge_base_stats(current_user=test_user)
        assert "total_chunks" in stats_data, f"Stats response invalid: {stats_data}"
        print(f"[OK] GET /api/v1/rag/stats -> Total Chunks: {stats_data.get('total_chunks')}, Total Docs: {stats_data.get('total_documents')}")
        
        # 2. POST /api/v1/rag/search
        search_res = search_knowledge_base(
            search_data=SearchQueryIn(
                query="TCP 3-way handshake and TIME_WAIT state",
                category="computer_networks",
                top_k=2
            ),
            current_user=test_user
        )
        print(f"[OK] POST /api/v1/rag/search -> Found: {search_res.get('found')}, Top Hit: {search_res.get('sources', [{}])[0].get('topic')}")
        assert search_res.get("found"), "Expected search to return relevant network sources."
        
        # 3. POST /api/v1/rag/reindex
        reindex_res = reindex_knowledge_base(force=False, current_user=test_user)
        print(f"[OK] POST /api/v1/rag/reindex -> Status: {reindex_res.get('status')}, Skipped Unchanged: {reindex_res.get('skipped_unchanged')}")
        assert reindex_res.get("status") == "success", "Expected reindex to succeed."

def run_all_tests():
    print("=" * 75)
    print("  PHASE 3: Full RAG System Verification & Comparative Test Suite")
    print("=" * 75)
    
    test_1_pdf_ingestion()
    test_2_chunk_generation()
    test_3_embedding_and_4_chromadb_storage()
    test_5_semantic_retrieval()
    test_6_metadata_filtering()
    test_7_question_generation_with_rag()
    test_8_answer_evaluation_with_rag()
    test_9_handling_irrelevant_query()
    test_10_handling_empty_knowledge_base()
    test_11_compare_rag_enabled_vs_disabled()
    test_12_backend_rag_api_endpoints()
    
    print("\n" + "=" * 75)
    print("  ALL 12 PHASE 3 RAG TESTS PASSED SUCCESSFULLY! ")
    print("=" * 75)

if __name__ == "__main__":
    run_all_tests()
