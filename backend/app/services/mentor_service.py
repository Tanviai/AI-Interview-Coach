"""
AI Career Mentor Service with rich offline fallback guidance for placements,
resume building, interview techniques, and career progression.
"""
from typing import Dict, Any, List, Optional
import re
from app.services.ai_provider import AIProviderService

PREDEFINED_MENTOR_RESPONSES = {
    "resume": (
        "💡 **Resume Engineering Tips for Top Tech Companies:**\n\n"
        "1. **Action + Context + Metric Formula:** Format each bullet as: *Accomplished [X], as measured by [Y], by doing [Z].* For example: 'Reduced API response latency by 42% by introducing Redis caching.'\n"
        "2. **ATS Optimization:** Stick to clean single-column layouts. Avoid complex graphical tables, multi-column boxes, or icons that confuse ATS parsers.\n"
        "3. **Skills Section:** Group skills into Languages, Frameworks, Databases, and Developer Tools. Keep keywords aligned with target job postings.\n"
        "4. **Projects:** Highlight 2-3 production-grade, deployed full-stack or AI projects with GitHub repo links and live URLs."
    ),
    "interview tips": (
        "🎯 **Mock Interview & Preparation Strategy:**\n\n"
        "1. **Think Out Loud:** Interviewers care more about your problem-solving process than immediate perfection. Communicate assumptions early.\n"
        "2. **Use the STAR Method for Behavioral:** Always structure situational answers into Situation, Task, Action, and Result.\n"
        "3. **System Design Fundamentals:** Master scaling basics: Horizontal vs Vertical scaling, Caching strategies, Database Sharding, Load Balancers, and Rate Limiting.\n"
        "4. **Ask Clarifying Questions:** Never write code or propose a design without first clarifying input constraints, throughput expectations, and edge cases."
    ),
    "projects": (
        "🚀 **High-Impact Project Ideas for Placements:**\n\n"
        "1. **Real-time Collaborative System:** Build a collaborative whiteboarding tool or Google Docs clone using WebSockets/WebRTC and operational transformation/CRDTs.\n"
        "2. **AI-Powered SaaS Application:** Create an automated workflow tool using LLMs, vector search (RAG with Pinecone/Chroma), and authenticated subscription billing.\n"
        "3. **Distributed Job Queue or Cache:** Build a mini Redis in Go/C++ or an asynchronous task queue engine in Python/Node with worker processes and retry queues."
    ),
    "placements": (
        "💼 **Placement & Job Hunt Roadmap:**\n\n"
        "1. **Foundation (Months 1-2):** Master Data Structures and Algorithms (focus on Arrays, HashMaps, Two Pointers, Trees, and Dynamic Programming).\n"
        "2. **Core CS Subjects (Month 3):** Solidify Operating Systems (threads, paging, locks), DBMS (normalization, indexing, transactions), and Computer Networks (TCP/IP, HTTP/HTTPS).\n"
        "3. **Referrals & Networking (Month 4):** Connect with engineers and alumni on LinkedIn. Send personalized notes detailing how your skills match their open roles."
    ),
    "hr questions": (
        "🤝 **Mastering Common HR & Culture Questions:**\n\n"
        "1. **'Tell me about yourself':** Structure it in 90 seconds: Past (academic background) -> Present (current projects and core tech stack) -> Future (why this role excites you).\n"
        "2. **'Greatest weakness':** Pick a genuine technical or soft-skill area you are actively addressing (e.g., 'I used to take on too much alone, but I’ve learned to delegate and communicate blockers proactively').\n"
        "3. **'Why our company':** Mention a recent feature, technology, or blog post from their engineering team."
    ),
    "salary": (
        "💰 **Salary Discussion & Compensation Strategy:**\n\n"
        "1. **Research Market Rates:** Use Levels.fyi and AmbitionBox to understand the typical compensation bands for your role and city.\n"
        "2. **Focus on Total CTC:** Understand Base Salary, Performance Bonus, Signing Bonus, and Stocks/ESOPs.\n"
        "3. **Polite Negotiation:** 'Based on my technical experience with React/FastAPI and current market standards for this role, I am targeting a base of X-Y. Is that within your budget for this position?'"
    )
}

class CareerMentorService:
    @classmethod
    def get_mentor_reply(cls, user_message: str, history: List[Dict[str, str]] = []) -> str:
        """
        Generates mentor guidance. Uses OpenAI when configured, else falls back
        to context-matched smart advice.
        """
        if AIProviderService.is_ai_active():
            system_prompt = (
                "You are an empathetic, encouraging, and experienced tech career mentor and placement coach. "
                "Help college students and engineers prepare for tech interviews, refine resumes, master coding rounds, "
                "and navigate job offers. Give structured, actionable advice with bullet points."
            )
            try:
                # Include short history
                history_text = "\n".join([f"{h.get('sender', 'user')}: {h.get('message', '')}" for h in history[-4:]])
                prompt = f"Conversation History:\n{history_text}\n\nStudent Query: {user_message}\n\nMentor Advice:"
                return AIProviderService.get_llm_response(system_prompt, prompt, temperature=0.5)
            except Exception as e:
                print(f"OpenAI error in mentor: {e}")

        # Rule-based contextual fallback
        msg_lower = user_message.lower()
        if any(w in msg_lower for w in ["resume", "cv", "ats", "format", "bullet"]):
            return PREDEFINED_MENTOR_RESPONSES["resume"]
        elif any(w in msg_lower for w in ["interview", "prep", "mock", "tips", "behavioral", "star"]):
            return PREDEFINED_MENTOR_RESPONSES["interview tips"]
        elif any(w in msg_lower for w in ["project", "idea", "build", "portfolio", "full stack"]):
            return PREDEFINED_MENTOR_RESPONSES["projects"]
        elif any(w in msg_lower for w in ["placement", "campus", "off campus", "apply", "job", "referral"]):
            return PREDEFINED_MENTOR_RESPONSES["placements"]
        elif any(w in msg_lower for w in ["hr", "weakness", "strength", "tell me about yourself"]):
            return PREDEFINED_MENTOR_RESPONSES["hr questions"]
        elif any(w in msg_lower for w in ["salary", "ctc", "package", "offer", "negotiat"]):
            return PREDEFINED_MENTOR_RESPONSES["salary"]
        else:
            return (
                "🎓 **Career Mentor Quick Advice:**\n\n"
                "Consistent preparation is the key to landing top engineering offers. "
                "Here are 3 core pillars to focus on this week:\n"
                "• **DSA Practice:** Solve 2 medium LeetCode/GFG problems daily.\n"
                "• **Mock Interviews:** Run at least one mock interview on this platform to practice articulating answers under time pressure.\n"
                "• **Project Polish:** Ensure your top project has clean documentation, a public demo, and unit tests.\n\n"
                "*Feel free to ask me specifically about your Resume, Placement roadmap, Project ideas, HR questions, or Salary negotiation!*"
            )
