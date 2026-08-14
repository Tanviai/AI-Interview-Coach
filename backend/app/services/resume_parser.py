import re
import json
import pypdf
from typing import Dict, Any, List
from openai import OpenAI
from app.core.config import settings

class ResumeParserService:
    @staticmethod
    def extract_text_from_pdf(file_path: str) -> str:
        """Extracts all text content from a local PDF file."""
        text = ""
        try:
            reader = pypdf.PdfReader(file_path)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        except Exception as e:
            print(f"Error extracting text from PDF: {e}")
            raise ValueError(f"Could not parse PDF text: {str(e)}")
        
        return text.strip()

    @classmethod
    def parse_resume(cls, resume_text: str) -> Dict[str, Any]:
        """
        Parses resume text into a structured dictionary matching ParsedResumeData.
        Uses OpenAI if API key is present, otherwise falls back to a rule-based regex parser.
        """
        # Check if OpenAI key is valid (not None, empty, or default placeholder)
        use_openai = (
            settings.OPENAI_API_KEY 
            and "your-openai-api-key" not in settings.OPENAI_API_KEY 
            and len(settings.OPENAI_API_KEY) > 20
        )

        if use_openai:
            try:
                return cls._parse_with_llm(resume_text)
            except Exception as e:
                print(f"LLM parsing failed, falling back to rule-based parser: {e}")
                return cls._parse_with_rules(resume_text)
        else:
            print("No valid OpenAI API key found. Using fallback rule-based parser.")
            return cls._parse_with_rules(resume_text)

    @classmethod
    def _parse_with_llm(cls, resume_text: str) -> Dict[str, Any]:
        """Invokes OpenAI LLM to convert resume text to structured JSON."""
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        
        prompt = f"""
        You are an expert ATS parser. Parse the following resume text into a structured JSON object.
        Strictly output ONLY valid JSON. Do not include markdown code block formatting (like ```json), notes, or preamble.
        
        The JSON object must match this schema:
        {{
            "name": "Full Name",
            "email": "email@example.com",
            "phone": "Phone number or null",
            "location": "City, State or null",
            "professional_summary": "Brief summary or null",
            "education": [
                {{"institution": "Uni Name", "degree": "B.S.", "major": "Computer Science", "graduation_year": "2024"}}
            ],
            "work_experience": [
                {{"company": "Comp Name", "role": "Software Engineer", "duration": "2021 - 2023", "description": "Developed features..."}}
            ],
            "projects": [
                {{"title": "Project Title", "description": "Built web app using..."}}
            ],
            "technical_skills": ["Python", "React", "SQL"],
            "certifications": ["AWS Certified Cloud Practitioner"],
            "achievements": ["First place in Hackathon"],
            "links": ["https://github.com/example", "https://linkedin.com/in/example"]
        }}

        Do NOT invent or hallucinate any details. Only extract what is present in the text.
        If a field is missing, set it to null or an empty list.

        Resume Text:
        {resume_text}
        """
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful data extraction assistant that outputs strictly valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.0,
            max_tokens=2000
        )
        
        content = response.choices[0].message.content.strip()
        
        # Strip code blocks if LLM accidentally added them
        if content.startswith("```"):
            # strip leading/trailing block syntax
            content = re.sub(r"^```(?:json)?\n", "", content)
            content = re.sub(r"\n```$", "", content)
            content = content.strip()

        parsed_json = json.loads(content)
        return parsed_json

    @classmethod
    def _parse_with_rules(cls, resume_text: str) -> Dict[str, Any]:
        """Fallback rule-based parser using regex and dictionary matching."""
        parsed = {
            "name": None,
            "email": None,
            "phone": None,
            "location": None,
            "professional_summary": None,
            "education": [],
            "work_experience": [],
            "projects": [],
            "technical_skills": [],
            "certifications": [],
            "achievements": [],
            "links": []
        }

        # 1. Extract Email
        email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', resume_text)
        if email_match:
            parsed["email"] = email_match.group(0)

        # 2. Extract Phone (simplistic match)
        phone_match = re.search(r'(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', resume_text)
        if phone_match:
            parsed["phone"] = phone_match.group(0)

        # 3. Extract Links
        links = re.findall(r'https?://[^\s,]+', resume_text)
        parsed["links"] = [link.rstrip('.') for link in links]

        # 4. Extract Name (often first line of text)
        lines = [line.strip() for line in resume_text.split('\n') if line.strip()]
        if lines:
            # Pick first line if it looks like a name (short, not containing emails/links)
            first_line = lines[0]
            if len(first_line) < 50 and not '@' in first_line and not '/' in first_line:
                parsed["name"] = first_line

        # 5. Extract Technical Skills (Keyword Matching)
        skill_db = [
            "Python", "JavaScript", "TypeScript", "Java", "C++", "C#", "Ruby", "Go", "Rust", "Swift", "PHP",
            "HTML", "CSS", "SQL", "NoSQL", "React", "Angular", "Vue", "Next.js", "Vite", "FastAPI", "Flask",
            "Django", "Node.js", "Express", "Spring Boot", "Git", "Docker", "Kubernetes", "AWS", "Azure",
            "GCP", "Linux", "MySQL", "PostgreSQL", "MongoDB", "Redis", "Elasticsearch", "SQLite", "GraphQL",
            "REST API", "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch", "scikit-learn",
            "Data Science", "Pandas", "NumPy", "Tailwind CSS", "Framer Motion", "Redux", "Bootstrap"
        ]
        
        detected_skills = []
        for skill in skill_db:
            # Match word boundary to avoid partial matching (e.g., "Go" in "Google")
            pattern = r'\b' + re.escape(skill) + r'\b'
            if re.search(pattern, resume_text, re.IGNORECASE):
                # Use standard database casing instead of match casing
                detected_skills.append(skill)
        parsed["technical_skills"] = detected_skills

        # 6. Extract Education (Rule based scanning)
        edu_keywords = ["university", "college", "institute", "school", "academy"]
        for line in lines:
            if any(kw in line.lower() for kw in edu_keywords):
                # Try to extract year from the line or nearby text
                year_match = re.search(r'\b(19|20)\d{2}\b', line)
                year = year_match.group(0) if year_match else None
                degree = "Degree"
                if any(d in line.lower() for d in ["bachelor", "b.s.", "b.tech", "b.a.", "bs"]):
                    degree = "Bachelor's"
                elif any(d in line.lower() for d in ["master", "m.s.", "m.tech", "m.a.", "ms", "mba"]):
                    degree = "Master's"
                elif "ph.d" in line.lower() or "phd" in line.lower():
                    degree = "Ph.D."
                
                parsed["education"].append({
                    "institution": line,
                    "degree": degree,
                    "major": "Computer Science" if "computer" in line.lower() else "Engineering",
                    "graduation_year": year
                })

        return parsed
