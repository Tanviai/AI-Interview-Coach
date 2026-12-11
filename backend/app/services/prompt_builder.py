from typing import List, Dict, Any, Optional

class PromptBuilderService:
    @staticmethod
    def get_persona_instructions(persona: str) -> str:
        """Translates selected persona into instructions for the LLM."""
        instructions = {
            "Friendly Mentor": (
                "Your style is encouraging, empathetic, and constructive. You want the candidate to succeed. "
                "You provide positive reinforcement and structure your questions gently. "
                "If the candidate seems to struggle in the transcript, ask helpful, guiding follow-ups."
            ),
            "Standard HR": (
                "Your style is highly professional, structured, objective, and neutral. "
                "You focus on evaluating alignment, standard workplace behaviors, and core competency requirements. "
                "Keep questions straightforward and direct."
            ),
            "FAANG Senior Engineer": (
                "Your style is rigorous, challenging, detail-oriented, and analytical. "
                "You ask deep technical questions, drill into details of state management, concurrency, optimization, "
                "and ask hard follow-up questions probing the candidate's edge cases."
            ),
            "Startup Founder": (
                "Your style is fast-paced, product-focused, pragmatic, and ownership-driven. "
                "You care about building things, speed of execution, resourcefulness, and wear-many-hats capability. "
                "You ask practical questions about launching features, dealing with ambiguity, and hands-on projects."
            )
        }
        return instructions.get(persona, instructions["Standard HR"])

    @classmethod
    def build_question_prompt(
        cls,
        role: str,
        company: str,
        difficulty: str,
        interview_type: str,
        persona: str,
        question_number: int,
        total_questions: int,
        resume_data: Optional[Dict[str, Any]] = None,
        transcript: List[Dict[str, Any]] = []
    ) -> Dict[str, str]:
        """Constructs system and user prompts for generating the next interview question."""
        
        # Inject Resume details if available
        resume_context = "No resume was uploaded."
        if resume_data:
            skills = ", ".join(resume_data.get("technical_skills", []))
            edu = str(resume_data.get("education", []))
            exp = str(resume_data.get("work_experience", []))
            resume_context = f"Skills: {skills}\nEducation: {edu}\nExperience: {exp}"

        # Inject Interview History/Transcript
        history_context = "This is the first question of the interview."
        if transcript:
            lines = []
            for item in transcript:
                q_num = item.get("question_number")
                q_text = item.get("question_text")
                ans = item.get("user_answer", "No answer provided.")
                lines.append(f"Q{q_num}: {q_text}\nA{q_num}: {ans}")
            history_context = "\n".join(lines)

        persona_instructions = cls.get_persona_instructions(persona)

        system_prompt = f"""
        You are an expert interviewer conducting a mock interview.
        Role: {role}
        Company Target: {company}
        Difficulty: {difficulty}
        Interview Type: {interview_type}
        
        Interviewer Persona Instructions:
        {persona_instructions}
        
        Guidelines:
        1. Ask exactly ONE question. Do not provide greetings, feedback on previous answers, or meta-commentary. Just ask the question.
        2. Keep the question highly customized to the candidate's resume context, the target company, and the target role.
        3. Make sure the difficulty matches the '{difficulty}' level (Easy: basic definitions/concepts; Medium: design/implementation; Hard: deep optimization/concurrency/complex scenarios).
        4. If a transcript is provided, review it to ask a logical, context-aware next question or follow-up question. Do not repeat previous questions.
        5. This is Question #{question_number} out of {total_questions} total questions.
        """

        user_prompt = f"""
        Candidate Resume Details:
        {resume_context}

        Previous Interview Q&A Transcript:
        {history_context}

        Please ask Question #{question_number}:
        """

        return {
            "system": system_prompt.strip(),
            "user": user_prompt.strip()
        }

    @staticmethod
    def build_evaluation_prompt(question: str, answer: str) -> Dict[str, str]:
        """Constructs prompts for evaluating a single answer."""
        
        system_prompt = """
        You are an elite interview evaluator. Analyze the candidate's answer to the supplied question and provide a structured assessment.
        You must return strictly valid JSON. Do not include markdown code block formats (like ```json), warnings, or commentary.
        
        JSON schema:
        {
            "score": 7.5,
            "feedback": "Your answer demonstrates good knowledge of React's state hooks. However, you did not mention how rendering performance is affected. Add specific examples of virtual DOM modifications.",
            "category_scores": {
                "communication": 8.0,
                "confidence": 7.0,
                "accuracy": 7.5,
                "problem_solving": 7.0,
                "structure": 7.5,
                "depth": 6.5,
                "relevance": 8.0
            }
        }

        Scoring rules:
        - Score out of 10.0.
        - Be objective and constructive. Highlight specific missing details.
        """

        user_prompt = f"""
        Question:
        {question}

        Candidate's Answer:
        {answer}

        Provide the structured evaluation:
        """

        return {
            "system": system_prompt.strip(),
            "user": user_prompt.strip()
        }

    @classmethod
    def build_report_prompt(
        cls,
        role: str,
        company: str,
        interview_type: str,
        difficulty: str,
        transcript: List[Dict[str, Any]]
    ) -> Dict[str, str]:
        """Constructs prompts for generating the final comprehensive report."""
        
        history_context = ""
        for item in transcript:
            q_num = item.get("question_number")
            q_text = item.get("question_text")
            ans = item.get("user_answer", "No answer provided.")
            score = item.get("score", 0.0)
            feedback = item.get("feedback_text", "")
            history_context += f"Q{q_num}: {q_text}\nA{q_num}: {ans}\nScore: {score}/10\nFeedback: {feedback}\n\n"

        system_prompt = """
        You are a senior recruitment director. Generate a comprehensive mock interview performance report based on the transcript provided.
        You must output strictly valid JSON. Do not write markdown blocks or text wrapper elements.
        
        JSON schema:
        {
            "overall_score": 78.5,
            "communication_score": 80.0,
            "technical_score": 75.0,
            "confidence_score": 82.0,
            "summary": "The candidate has a solid baseline in software architecture and code structure, but showed some gaps in scaling parameters...",
            "strengths": [
                "Excellent articulation of architectural patterns",
                "Strong coding foundations"
            ],
            "weaknesses": [
                "Lacks depth in explaining database transaction isolation levels",
                "Tendency to run on without concise summaries"
            ],
            "recommendations": [
                "Practice mock questions on database concurrency control",
                "Use the STAR framework for behavioral scenarios"
            ]
        }
        """

        user_prompt = f"""
        Role: {role}
        Company: {company}
        Type: {interview_type}
        Difficulty: {difficulty}

        Interview Transcript Details:
        {history_context}

        Provide the comprehensive feedback report:
        """

        return {
            "system": system_prompt.strip(),
            "user": user_prompt.strip()
        }
