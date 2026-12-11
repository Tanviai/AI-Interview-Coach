from typing import Dict, Any, List
import json
import re
from openai import OpenAI
from app.core.config import settings

class AIProviderService:
    @classmethod
    def get_client(cls) -> OpenAI:
        """Returns the configured OpenAI client."""
        return OpenAI(api_key=settings.OPENAI_API_KEY)

    @classmethod
    def is_ai_active(cls) -> bool:
        """Checks if there is a valid OpenAI key configured in .env."""
        return (
            settings.OPENAI_API_KEY is not None 
            and "your-openai-api-key" not in settings.OPENAI_API_KEY 
            and len(settings.OPENAI_API_KEY) > 20
        )

    @classmethod
    def get_llm_response(cls, system_prompt: str, user_prompt: str, temperature: float = 0.3) -> str:
        """Standardized wrapper to call OpenAI ChatCompletion API."""
        if not cls.is_ai_active():
            raise ValueError("OpenAI API Key is not configured or invalid.")
        
        client = cls.get_client()
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=temperature,
            max_tokens=1500
        )
        return response.choices[0].message.content.strip()

    @classmethod
    def get_mock_question(cls, role: str, company: str, type: str, question_number: int) -> str:
        """Generates appropriate programmatic mock questions based on parameters."""
        mock_questions = {
            "Technical": [
                f"For a {role} role at {company}, can you explain the lifecycle hooks in your favorite framework or how you handle asynchronous state management?",
                f"How would you optimize database queries or slow rendering cycles in a production setup at {company}?",
                "What is your approach to automated testing? Walk me through how you write unit and integration tests.",
                "Can you discuss a complex architectural problem you solved recently and how you decided on the final design patterns?"
            ],
            "Behavioral": [
                f"Tell me about a time at your previous role where you faced a major conflict with a team member. How did you resolve it, keeping the {company} culture in mind?",
                "Describe a situation where you had to meet a tight deadline but realized your project was behind schedule. What actions did you take?",
                "Give me an example of a time when you went above and beyond your direct responsibilities to deliver a product.",
                "How do you handle constructive criticism from seniors or code reviewers? Tell me about a specific instance."
            ],
            "HR": [
                f"Why do you want to join {company} specifically as a {role}, and what makes you a unique fit for our culture?",
                "What are your greatest professional strengths, and what is one area you are currently trying to improve?",
                "Where do you see yourself in five years, and how does this role at {company} fit into your career roadmap?",
                "How do you prioritize multiple tasks and handle work pressure? Tell me about your workflow."
            ]
        }

        # Fallback to Technical if type not matched
        q_list = mock_questions.get(type, mock_questions["Technical"])
        idx = (question_number - 1) % len(q_list)
        return q_list[idx]

    @classmethod
    def get_mock_evaluation(cls, question: str, answer: str) -> Dict[str, Any]:
        """Creates realistic programmatic mock evaluation scores based on answer length."""
        word_count = len(answer.split())
        
        # Give higher scores for longer answers
        base_score = 6.0
        if word_count > 30:
            base_score = 8.5
        elif word_count > 15:
            base_score = 7.5
        elif word_count > 5:
            base_score = 6.5
        else:
            base_score = 4.5

        return {
            "score": base_score,
            "feedback": f"Your response covers the basics of the question. You demonstrated good structure but could add more specific examples from your projects.",
            "category_scores": {
                "communication": min(base_score + 0.5, 10.0),
                "confidence": min(base_score - 0.5, 10.0),
                "accuracy": base_score,
                "problem_solving": base_score,
                "structure": min(base_score + 1.0, 10.0),
                "depth": base_score,
                "relevance": min(base_score + 1.5, 10.0)
            }
        }
