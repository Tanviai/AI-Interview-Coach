"""
Built-in offline question bank providing rich domain-specific mock interview questions
when OpenAI API keys are not provided or the network is offline.
"""
from typing import List, Dict, Any
import random

OFFLINE_QUESTION_BANK: Dict[str, List[Dict[str, Any]]] = {
    "HR": [
        {
            "question": "Tell me about yourself, your background, and why you are interested in this position.",
            "category": "HR",
            "ideal_points": ["Brief academic background", "Key technical projects", "Career motivation", "Cultural fit"]
        },
        {
            "question": "Where do you see yourself in 3 to 5 years, and how does this role align with your aspirations?",
            "category": "HR",
            "ideal_points": ["Growth in technical depth", "Mentorship/leadership", "Commitment to learning"]
        },
        {
            "question": "Why do you want to work at our company specifically over other alternatives?",
            "category": "HR",
            "ideal_points": ["Knowledge of company products/culture", "Alignment with company mission", "Personal impact"]
        },
        {
            "question": "What are your top two strengths, and what is one area you are actively trying to improve?",
            "category": "HR",
            "ideal_points": ["Self-awareness", "Specific example of improvement", "Growth mindset"]
        },
        {
            "question": "How do you handle workplace pressure or conflicting deadlines across multiple projects?",
            "category": "HR",
            "ideal_points": ["Prioritization frameworks", "Communication with stakeholders", "Stress management"]
        }
    ],
    "Behavioral": [
        {
            "question": "Describe a time when you faced a major technical challenge on a project. How did you diagnose the problem and what was the outcome?",
            "category": "Behavioral",
            "ideal_points": ["Situation context", "Specific technical hurdle", "Actions and tools used", "Quantifiable result"]
        },
        {
            "question": "Tell me about a situation where you had a disagreement with a team member or peer on architectural direction. How did you resolve it?",
            "category": "Behavioral",
            "ideal_points": ["Professional communication", "Focus on data/facts rather than ego", "Collaborative compromise"]
        },
        {
            "question": "Give an example of a project where requirements changed significantly mid-way. How did you adapt your plan?",
            "category": "Behavioral",
            "ideal_points": ["Agility", "Re-evaluating priorities", "Managing stakeholder expectations"]
        },
        {
            "question": "Describe a time you failed to deliver something on time or made a mistake in production. What did you learn and how did you rectify it?",
            "category": "Behavioral",
            "ideal_points": ["Accountability", "Immediate mitigation steps", "Root cause analysis and post-mortem"]
        },
        {
            "question": "Tell me about an instance where you took initiative outside your assigned duties to improve a system or team process.",
            "category": "Behavioral",
            "ideal_points": ["Proactivity", "Problem identification", "Measurable positive impact"]
        }
    ],
    "Frontend": [
        {
            "question": "Explain the Virtual DOM in modern UI libraries like React. How does reconciliation work, and when does it trigger re-renders?",
            "category": "Frontend",
            "ideal_points": ["Diffing algorithm", "Key prop importance", "useMemo / useCallback optimizations"]
        },
        {
            "question": "What is the difference between CSS Flexbox and Grid? When would you choose one over the other?",
            "category": "Frontend",
            "ideal_points": ["1D vs 2D layout systems", "Alignment and responsive design", "Content-first vs layout-first"]
        },
        {
            "question": "Explain how the JavaScript Event Loop works, specifically the difference between the Call Stack, Microtask queue, and Macrotask queue.",
            "category": "Frontend",
            "ideal_points": ["Single-threaded execution", "Promises vs setTimeout execution order", "Non-blocking I/O"]
        },
        {
            "question": "How do you optimize the initial load performance and Core Web Vitals (LCP, FID/INP, CLS) of a Single Page Application?",
            "category": "Frontend",
            "ideal_points": ["Code splitting and lazy loading", "Image optimization", "Tree-shaking", "Asset caching"]
        },
        {
            "question": "What are the common strategies for global state management in modern React (Redux, Zustand, React Context, TanStack Query), and when is each appropriate?",
            "category": "Frontend",
            "ideal_points": ["Server state vs client state", "Unnecessary re-render prevention", "Complexity vs maintainability"]
        }
    ],
    "Backend": [
        {
            "question": "Compare relational databases (SQL like PostgreSQL/MySQL) with NoSQL databases (MongoDB/DynamoDB). How do you choose between them for a high-throughput system?",
            "category": "Backend",
            "ideal_points": ["ACID compliance vs eventual consistency", "Structured schema vs flexible documents", "Vertical vs horizontal scaling"]
        },
        {
            "question": "How do you design a secure, scalable authentication system using JWTs and refresh tokens? What are the vulnerabilities to watch out for?",
            "category": "Backend",
            "ideal_points": ["Token rotation", "HttpOnly cookie storage", "XSS and CSRF prevention", "Revocation strategies"]
        },
        {
            "question": "Explain database indexing. How do B-Trees work, and what are the trade-offs when adding indexes on frequently updated tables?",
            "category": "Backend",
            "ideal_points": ["B-Tree lookup complexity O(log N)", "Read latency vs write overhead", "Composite index column order"]
        },
        {
            "question": "What are microservices vs monolith architectures? What challenges arise with distributed transactions and service communication (REST vs gRPC vs Message Queues)?",
            "category": "Backend",
            "ideal_points": ["Network latency and failure modes", "Saga pattern", "Idempotency", "Observability/tracing"]
        },
        {
            "question": "How do you implement caching with Redis? Walk me through Cache-Aside vs Write-Through patterns and how you handle cache stampede/invalidation.",
            "category": "Backend",
            "ideal_points": ["TTL expiration", "Cache stampede mitigation with locks", "Eviction policies (LRU, LFU)"]
        }
    ],
    "AI / ML": [
        {
            "question": "Explain the bias-variance tradeoff in Machine Learning. How do you detect and prevent overfitting during model training?",
            "category": "AI / ML",
            "ideal_points": ["High bias = underfitting, High variance = overfitting", "Regularization (L1/L2)", "Cross-validation", "Dropout"]
        },
        {
            "question": "How does the Self-Attention mechanism work in the Transformer architecture, and why does it outperform traditional RNNs/LSTMs?",
            "category": "AI / ML",
            "ideal_points": ["Query, Key, Value vectors", "Parallel training capability", "Capturing long-range dependencies"]
        },
        {
            "question": "What is the difference between Precision, Recall, F1-Score, and ROC-AUC? When would you optimize for Recall over Precision?",
            "category": "AI / ML",
            "ideal_points": ["False positives vs False negatives", "Medical diagnosis/fraud detection examples", "Imbalanced class distribution"]
        },
        {
            "question": "Explain Retrieval-Augmented Generation (RAG). How do vector embeddings, semantic search, and prompt chunking work together?",
            "category": "AI / ML",
            "ideal_points": ["Embedding generation", "Vector database indexing (cosine similarity)", "Grounding LLM output to prevent hallucinations"]
        },
        {
            "question": "What is gradient descent and how do optimizers like Adam and RMSprop improve upon standard Stochastic Gradient Descent (SGD)?",
            "category": "AI / ML",
            "ideal_points": ["Learning rate adaptation", "Momentum to escape local minima", "Second-moment tracking"]
        }
    ],
    "Data Science": [
        {
            "question": "How do you handle missing or corrupted data in a large dataset? Compare imputation strategies with row/column removal.",
            "category": "Data Science",
            "ideal_points": ["MCAR vs MAR vs MNAR", "Mean/median/mode vs KNN/regression imputation", "Domain knowledge validation"]
        },
        {
            "question": "Explain the Central Limit Theorem and why it is foundational to A/B testing and hypothesis testing.",
            "category": "Data Science",
            "ideal_points": ["Sample mean distribution approaches normal", "Sample size requirements", "P-values and significance levels"]
        },
        {
            "question": "How do you perform feature selection and feature engineering to improve predictive power while avoiding multicollinearity?",
            "category": "Data Science",
            "ideal_points": ["VIF (Variance Inflation Factor)", "Correlation matrices", "Domain-driven feature creation", "PCA"]
        },
        {
            "question": "Walk me through how you would design an A/B experiment for a web product. What metrics, sample size calculations, and pitfalls would you consider?",
            "category": "Data Science",
            "ideal_points": ["Primary vs secondary metrics", "Statistical power calculation", "Novelty effect and seasonality"]
        }
    ],
    "DSA Basics": [
        {
            "question": "What is the difference between an Array and a Linked List in memory allocation and time complexity for search, insertion, and deletion?",
            "category": "DSA Basics",
            "ideal_points": ["Contiguous memory vs pointer overhead", "O(1) random access vs O(N) traversal", "O(1) insertion at head vs O(N) shift"]
        },
        {
            "question": "Explain how a Hash Map handles hash collisions. Compare Chaining with Open Addressing.",
            "category": "DSA Basics",
            "ideal_points": ["Hash function distribution", "Linked list/tree buckets vs linear/quadratic probing", "Load factor and resizing"]
        },
        {
            "question": "Walk me through how Binary Search works. What are the preconditions, time complexity, and how do you prevent integer overflow in mid calculation?",
            "category": "DSA Basics",
            "ideal_points": ["Sorted array requirement", "O(log N) complexity", "mid = low + (high - low) // 2"]
        },
        {
            "question": "Compare Breadth-First Search (BFS) and Depth-First Search (DFS) on trees and graphs. When is BFS preferred over DFS?",
            "category": "DSA Basics",
            "ideal_points": ["Queue vs Stack/Recursion", "Shortest path in unweighted graphs (BFS)", "Memory footprint differences"]
        },
        {
            "question": "What is Dynamic Programming? Explain the difference between Top-Down (Memoization) and Bottom-Up (Tabulation) approaches.",
            "category": "DSA Basics",
            "ideal_points": ["Overlapping subproblems", "Optimal substructure", "Space-time optimization"]
        }
    ],
    "Technical": [
        {
            "question": "Explain how HTTPS establishes a secure connection. What happens during the SSL/TLS handshake?",
            "category": "Technical",
            "ideal_points": ["Asymmetric encryption for key exchange", "Symmetric encryption for data transfer", "Digital certificates and CAs"]
        },
        {
            "question": "How do you approach automated testing across the testing pyramid (Unit, Integration, End-to-End)?",
            "category": "Technical",
            "ideal_points": ["Test pyramid ratio", "Mocking external dependencies", "CI/CD integration"]
        },
        {
            "question": "Describe the core Git workflow you use in production. How do you resolve merge conflicts and when do you use rebase vs merge?",
            "category": "Technical",
            "ideal_points": ["Feature branching", "Linear history with rebase", "Squash merging on PRs"]
        },
        {
            "question": "What are containers (Docker) vs Virtual Machines? How does containerization improve deployment reliability?",
            "category": "Technical",
            "ideal_points": ["Shared OS kernel vs guest OS overhead", "Image reproducibility", "Resource isolation"]
        }
    ]
}

def get_questions_for_interview(
    role: str,
    interview_type: str,
    total_questions: int = 3,
    difficulty: str = "Medium"
) -> List[Dict[str, Any]]:
    """
    Selects balanced questions matching the role, interview type, and difficulty.
    """
    selected_pools = []
    
    # Map role to domain pools
    role_lower = role.lower()
    if "front" in role_lower or "react" in role_lower or "ui" in role_lower:
        primary_tech = "Frontend"
    elif "back" in role_lower or "node" in role_lower or "api" in role_lower:
        primary_tech = "Backend"
    elif "ai" in role_lower or "ml" in role_lower or "machine" in role_lower:
        primary_tech = "AI / ML"
    elif "data" in role_lower:
        primary_tech = "Data Science"
    else:
        primary_tech = "DSA Basics"

    if interview_type == "HR":
        selected_pools = ["HR"]
    elif interview_type == "Behavioral":
        selected_pools = ["Behavioral"]
    elif interview_type == "Technical":
        selected_pools = [primary_tech, "Technical", "DSA Basics"]
    else:  # Mixed
        selected_pools = ["HR", "Behavioral", primary_tech, "Technical"]

    # Gather candidate questions
    pool_questions = []
    for pool in selected_pools:
        if pool in OFFLINE_QUESTION_BANK:
            pool_questions.extend(OFFLINE_QUESTION_BANK[pool])

    if not pool_questions:
        pool_questions = OFFLINE_QUESTION_BANK["Technical"]

    # Sample without duplicates up to total_questions
    if len(pool_questions) <= total_questions:
        return pool_questions
    return random.sample(pool_questions, total_questions)
