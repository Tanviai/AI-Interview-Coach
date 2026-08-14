import re
import json
from typing import Dict, Any, List
from openai import OpenAI
from app.core.config import settings

class ATSAnalyzerService:
    @classmethod
    def analyze_resume(cls, parsed_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Runs an ATS analysis on the parsed resume data.
        Enriches results via OpenAI if active, otherwise computes programmatically.
        """
        use_openai = (
            settings.OPENAI_API_KEY 
            and "your-openai-api-key" not in settings.OPENAI_API_KEY 
            and len(settings.OPENAI_API_KEY) > 20
        )

        if use_openai:
            try:
                return cls._analyze_with_llm(parsed_data)
            except Exception as e:
                print(f"LLM ATS analysis failed, falling back to programmatic evaluator: {e}")
                return cls._analyze_programmatically(parsed_data)
        else:
            return cls._analyze_programmatically(parsed_data)

    @classmethod
    def analyze_job_description(cls, parsed_data: Dict[str, Any], job_description: str) -> Dict[str, Any]:
        """
        Compares the parsed resume against a job description.
        Enriches results via OpenAI if active, otherwise computes programmatically.
        """
        use_openai = (
            settings.OPENAI_API_KEY 
            and "your-openai-api-key" not in settings.OPENAI_API_KEY 
            and len(settings.OPENAI_API_KEY) > 20
        )

        if use_openai:
            try:
                return cls._match_job_with_llm(parsed_data, job_description)
            except Exception as e:
                print(f"LLM Job matching failed, falling back to programmatic evaluator: {e}")
                return cls._match_job_programmatically(parsed_data, job_description)
        else:
            return cls._match_job_programmatically(parsed_data, job_description)

    @classmethod
    def _analyze_programmatically(cls, parsed_data: Dict[str, Any]) -> Dict[str, Any]:
        """Programmatic ATS-style scoring based on sections completeness and content depth."""
        strengths = []
        weaknesses = []
        missing_sections = []
        keyword_suggestions = []
        formatting_suggestions = []
        skill_matches = []

        score = 0

        # 1. Contact Info check (15 pts)
        contact_pts = 0
        if parsed_data.get("name"):
            contact_pts += 5
        else:
            formatting_suggestions.append("Ensure your full name is prominently listed at the top of your resume.")
            
        if parsed_data.get("email"):
            contact_pts += 5
            skill_matches.append("Email")
        else:
            weaknesses.append("Missing email address.")
            formatting_suggestions.append("Add a professional email address to ensure recruiters can reach you.")
            
        if parsed_data.get("phone"):
            contact_pts += 5
            skill_matches.append("Phone")
        else:
            weaknesses.append("Missing phone number.")
            formatting_suggestions.append("Add a phone number to your contact details.")
        score += contact_pts

        # 2. Professional Summary (10 pts)
        if parsed_data.get("professional_summary") and len(parsed_data.get("professional_summary")) > 20:
            score += 10
            strengths.append("Contains a professional profile/summary section.")
        else:
            formatting_suggestions.append("Add a brief 3-4 sentence professional summary highlighting your career goals and key achievements.")

        # 3. Technical Skills (25 pts)
        skills = parsed_data.get("technical_skills", [])
        if len(skills) >= 10:
            score += 25
            strengths.append(f"Strong technical skills section listing {len(skills)} relevant technologies.")
        elif len(skills) > 0:
            score += 10 + (len(skills) * 1)
            weaknesses.append("The skills section could be expanded with more technologies.")
            keyword_suggestions.extend(["Git", "CI/CD", "Docker", "RESTful APIs"])
        else:
            missing_sections.append("Technical Skills")
            weaknesses.append("No technical skills were detected.")
            keyword_suggestions.extend(["React", "Python", "SQL", "Git", "Docker", "AWS"])

        # 4. Work Experience (30 pts)
        experience = parsed_data.get("work_experience", [])
        if len(experience) >= 2:
            score += 30
            strengths.append("Demonstrates substantial work experience history.")
        elif len(experience) == 1:
            score += 15
            weaknesses.append("Limited work history (only 1 experience entry found). Elaborate on internship or project roles.")
        else:
            missing_sections.append("Work Experience")
            weaknesses.append("No work experience details detected. Add internships or freelance projects.")

        # 5. Education & Projects (20 pts)
        education = parsed_data.get("education", [])
        if education:
            score += 10
            strengths.append("Education history is clearly specified.")
        else:
            missing_sections.append("Education")
            weaknesses.append("Missing academic/education history.")

        projects = parsed_data.get("projects", [])
        if projects:
            score += 10
            strengths.append("Includes project showcase highlighting practical implementation.")
        else:
            formatting_suggestions.append("Add a 'Projects' section to demonstrate practical application of your skills.")

        # Cap score at 100
        score = min(max(score, 10), 98)  # Programmatic maxes at 98, giving space for real improvement

        return {
            "ats_score": int(score),
            "strengths": strengths,
            "weaknesses": weaknesses,
            "missing_sections": missing_sections,
            "keyword_suggestions": keyword_suggestions,
            "formatting_suggestions": formatting_suggestions,
            "skill_matches": skill_matches
        }

    @classmethod
    def _match_job_programmatically(cls, parsed_data: Dict[str, Any], job_description: str) -> Dict[str, Any]:
        """Programmatic Job description matching using keyword overlap."""
        # 1. Standard technical skill list to look for in Job Description
        keywords_db = [
            "Python", "JavaScript", "TypeScript", "Java", "C++", "C#", "Ruby", "Go", "Rust", "Swift", "PHP",
            "SQL", "NoSQL", "React", "Angular", "Vue", "Next.js", "Vite", "FastAPI", "Flask", "Django",
            "Node.js", "Express", "Spring Boot", "Git", "Docker", "Kubernetes", "AWS", "Azure", "GCP",
            "Linux", "MySQL", "PostgreSQL", "MongoDB", "Redis", "Elasticsearch", "GraphQL", "REST API",
            "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch", "scikit-learn", "Pandas",
            "NumPy", "Tailwind CSS", "Redux", "Microservices", "CI/CD", "Agile", "Scrum", "Docker", "Testing"
        ]

        # Extract keywords present in Job Description
        job_keywords = []
        for kw in keywords_db:
            pattern = r'\b' + re.escape(kw) + r'\b'
            if re.search(pattern, job_description, re.IGNORECASE):
                job_keywords.append(kw)

        if not job_keywords:
            # Fallback if no specific tech keywords match
            job_keywords = ["Communication", "Problem Solving", "Collaboration", "Testing", "Deployment"]

        # Check overlap with user's skills
        user_skills = [s.lower() for s in parsed_data.get("technical_skills", [])]
        
        matched_skills = []
        missing_skills = []

        for kw in job_keywords:
            if kw.lower() in user_skills:
                matched_skills.append(kw)
            else:
                missing_skills.append(kw)

        # Compute match score
        total_job_skills = len(job_keywords)
        if total_job_skills > 0:
            match_pct = (len(matched_skills) / total_job_skills) * 100
        else:
            match_pct = 50

        # recommendations
        recommendations = []
        for skill in missing_skills[:4]:
            recommendations.append(f"Consider acquiring or highlighting '{skill}' in your resume, as it is requested by the job description.")
            
        if len(missing_skills) == 0:
            recommendations.append("Your skills closely match the job requirements! Ensure your experience descriptions highlight these achievements.")

        # extract potentially relevant experience
        relevant_experience = []
        for exp in parsed_data.get("work_experience", []):
            desc = exp.get("description", "")
            # if description shares any matched keywords, add it
            if any(s.lower() in desc.lower() for s in matched_skills):
                company = exp.get("company", "Company")
                role = exp.get("role", "Developer")
                relevant_experience.append(f"Your role as {role} at {company} directly utilizes matching skills.")

        return {
            "match_score": min(max(int(match_pct), 0), 100),
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "important_keywords": job_keywords,
            "recommendations": recommendations,
            "relevant_experience": relevant_experience
        }

    @classmethod
    def _analyze_with_llm(cls, parsed_data: Dict[str, Any]) -> Dict[str, Any]:
        """LLM-based ATS analysis offering highly personalized feedback."""
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        
        prompt = f"""
        You are a hiring manager and ATS optimization specialist. Analyze the following parsed resume data and generate an ATS feedback report.
        Strictly output ONLY valid JSON matching this schema. Do not include markdown wraps or notes.
        
        JSON schema:
        {{
            "ats_score": 85,
            "strengths": ["Strong listing of modern frontend frameworks", "Clearly formatted education credentials"],
            "weaknesses": ["Lack of cloud service exposure", "Summary section is too short"],
            "missing_sections": ["Certifications"],
            "keyword_suggestions": ["CI/CD", "AWS Lambda", "Docker"],
            "formatting_suggestions": ["Include dates for all personal projects", "Format job bullet points using Action verbs"],
            "skill_matches": ["React", "TypeScript", "Node.js"]
        }}

        Parsed Resume Data:
        {json.dumps(parsed_data)}
        """
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a professional recruiting assistant that outputs strictly valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2,
            max_tokens=1000
        )
        
        content = response.choices[0].message.content.strip()
        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\n", "", content)
            content = re.sub(r"\n```$", "", content)
            content = content.strip()

        return json.loads(content)

    @classmethod
    def _match_job_with_llm(cls, parsed_data: Dict[str, Any], job_description: str) -> Dict[str, Any]:
        """LLM-based job description mapping."""
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        
        prompt = f"""
        You are a recruiting matching system. Compare the parsed resume data against the job description below.
        Strictly output ONLY valid JSON matching this schema. Do not include markdown wraps or notes.
        
        JSON schema:
        {{
            "match_score": 75,
            "matched_skills": ["Python", "FastAPI"],
            "missing_skills": ["Kubernetes", "GraphQL"],
            "important_keywords": ["Docker", "Microservices", "REST API"],
            "recommendations": ["Add a bullet point under your last job showing REST API integration", "List Kubernetes under skills if you have basic familiarity"],
            "relevant_experience": ["Software Engineer at XYZ Company (worked with FastAPI backend)"]
        }}

        Parsed Resume Data:
        {json.dumps(parsed_data)}

        Job Description:
        {job_description}
        """
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a professional recruiting matcher that outputs strictly valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2,
            max_tokens=1000
        )
        
        content = response.choices[0].message.content.strip()
        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\n", "", content)
            content = re.sub(r"\n```$", "", content)
            content = content.strip()

        return json.loads(content)
