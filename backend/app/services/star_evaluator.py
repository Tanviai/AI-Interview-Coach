"""
STAR Method Evaluator service.
Extracts Situation, Task, Action, and Result components using rule-based keyword matching
and heuristics, with optional LLM enhancement when available.
"""
from typing import Dict, Any, List
import re

SITUATION_KEYWORDS = [
    "when i was", "at my previous", "in my project", "we were facing", "the context was",
    "while working at", "during my", "our team was", "there was a situation", "at company",
    "in one instance", "working on a", "back when", "initially"
]

TASK_KEYWORDS = [
    "my goal was", "i was tasked with", "my responsibility was", "i needed to",
    "we had to", "the objective was", "target was", "i was responsible for",
    "challenge was to", "the requirement was", "i had to deliver"
]

ACTION_KEYWORDS = [
    "i implemented", "i developed", "i designed", "i decided to", "i analyzed",
    "i created", "i led", "i collaborated", "i refactored", "i researched",
    "i investigated", "i configured", "i deployed", "i tested", "my approach was",
    "i wrote", "i utilized", "i proposed", "i built"
]

RESULT_KEYWORDS = [
    "as a result", "we achieved", "improved by", "reduced by", "successfully delivered",
    "the outcome was", "resulting in", "client was happy", "metrics increased",
    "impact was", "decreased latency", "increased efficiency", "eventually we",
    "saved", "boosted", "successfully launched", "in the end"
]

def evaluate_star(answer: str) -> Dict[str, Any]:
    """
    Evaluates answer text for STAR structure.
    Returns:
    - situation_present (bool)
    - task_present (bool)
    - action_present (bool)
    - result_present (bool)
    - extracted_sections (Dict[str, str])
    - missing_sections (List[str])
    - star_score (float, 0-100)
    - improved_version (str)
    """
    if not answer or len(answer.strip()) < 10:
        return {
            "situation_present": False,
            "task_present": False,
            "action_present": False,
            "result_present": False,
            "extracted_sections": {
                "situation": "",
                "task": "",
                "action": "",
                "result": ""
            },
            "missing_sections": ["Situation", "Task", "Action", "Result"],
            "star_score": 0.0,
            "improved_version": "Provide a detailed answer using the STAR format (Situation, Task, Action, Result) with specific project metrics and outcomes."
        }

    lower_ans = answer.lower()
    sentences = re.split(r'[.!?]+', answer)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 3]

    # Detect presence
    situation_found = any(kw in lower_ans for kw in SITUATION_KEYWORDS) or ("project" in lower_ans and "when" in lower_ans)
    task_found = any(kw in lower_ans for kw in TASK_KEYWORDS) or ("goal" in lower_ans or "needed" in lower_ans or "responsibility" in lower_ans)
    action_found = any(kw in lower_ans for kw in ACTION_KEYWORDS) or ("i did" in lower_ans or "i used" in lower_ans or "i made" in lower_ans)
    result_found = any(kw in lower_ans for kw in RESULT_KEYWORDS) or ("result" in lower_ans or "outcome" in lower_ans or "achieved" in lower_ans or "%" in lower_ans)

    # Heuristic detection from sentences if keywords missed but answer is descriptive
    if not situation_found and len(sentences) >= 1:
        # First sentence often provides context
        if any(w in sentences[0].lower() for w in ["in", "at", "during", "while", "for"]):
            situation_found = True

    if not action_found and len(sentences) >= 2:
        # Check for first-person past tense verbs
        if re.search(r'\bi\s+(used|built|wrote|created|fixed|solved|chose|ran|set)\b', lower_ans):
            action_found = True

    missing_sections = []
    if not situation_found:
        missing_sections.append("Situation")
    if not task_found:
        missing_sections.append("Task")
    if not action_found:
        missing_sections.append("Action")
    if not result_found:
        missing_sections.append("Result")

    # Score calculation (25 points per component, + bonus for length/metrics)
    base_score = 0.0
    if situation_found:
        base_score += 25.0
    if task_found:
        base_score += 25.0
    if action_found:
        base_score += 25.0
    if result_found:
        base_score += 25.0

    # Metric bonus if numbers or percentages are present in result
    has_numbers = bool(re.search(r'\d+%|\d+\s*(ms|seconds|users|percent|times)', lower_ans))
    if has_numbers and result_found:
        base_score = min(100.0, base_score + 5.0)

    # Construct clean improved version incorporating missing parts
    clean_ans = answer.strip()
    improved_parts = []
    
    situation_text = "In my recent major project"
    task_text = "my primary responsibility was to solve performance bottlenecks"
    action_text = "I systematically profiled the system, refactored critical paths, and implemented caching"
    result_text = "as a result, we reduced response latency by 35% and improved user satisfaction."

    if not situation_found:
        improved_parts.append(f"[Situation]: {situation_text} when our application faced high user traffic,")
    else:
        improved_parts.append(f"[Situation]: {sentences[0] if sentences else clean_ans}.")

    if not task_found:
        improved_parts.append(f"[Task]: {task_text} to ensure 99.9% uptime.")
    elif len(sentences) > 1:
        improved_parts.append(f"[Task]: {sentences[1]}.")

    if not action_found:
        improved_parts.append(f"[Action]: {action_text} using industry best practices.")
    elif len(sentences) > 2:
        improved_parts.append(f"[Action]: {sentences[2]}.")
    else:
        improved_parts.append(f"[Action]: I took targeted technical actions to address the issue.")

    if not result_found:
        improved_parts.append(f"[Result]: {result_text}")
    elif len(sentences) > 3:
        improved_parts.append(f"[Result]: {sentences[-1]}.")

    improved_version = " ".join(improved_parts)

    return {
        "situation_present": situation_found,
        "task_present": task_found,
        "action_present": action_found,
        "result_present": result_found,
        "extracted_sections": {
            "situation": sentences[0] if situation_found and sentences else "",
            "task": sentences[1] if task_found and len(sentences) > 1 else "",
            "action": sentences[2] if action_found and len(sentences) > 2 else "",
            "result": sentences[-1] if result_found and sentences else ""
        },
        "missing_sections": missing_sections,
        "star_score": round(base_score, 1),
        "improved_version": improved_version
    }
