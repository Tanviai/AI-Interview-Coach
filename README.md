# AI Interview Coach - Advanced SaaS Preparation Platform

A production-grade, full-stack AI Interview Coach platform built to help candidates prepare for behavioral, HR, technical, and live coding interviews. It utilizes LLMs to evaluate answers using established frameworks like the STAR method and includes custom resume ATS scoring, interactive coding sandboxes, voice/audio transcriptions, and localized study roadmap suggestions.

---

## 🚀 Key Features

- **Mock Interview Engine**: Interactive voice/text practice sessions for HR, Technical, Behavioral (STAR method), and Custom interviews.
- **Interviewer Personas**: Choose from different interviewer modes (Friendly, FAANG-level, Startup Founder, Strict HR).
- **Company-Specific Training**: Tailored interview modes matching formats at Google, Amazon, Microsoft, TCS, Infosys, and Accenture.
- **ATS Resume Scoring & Analyzer**: PDF parsing to grade resumes against standardized jobs, highlight missing sections, and generate resume-based questions.
- **Coding Interview Arena**: Built-in code editor supporting live code execution of Python and JavaScript solutions in a secure subprocess sandbox with hidden test cases.
- **STAR Method Evaluator**: Automatically extracts Situation, Task, Action, and Result from behavioral answers and scores them.
- **AI Career Mentor**: Generates personalized skill roadmaps and weakness heatmaps based on interview performance.
- **Analytics Dashboard**: Interactive trends, strengths/weaknesses charts, daily streaks, and gamification rewards.
- **Mock Interview Reports**: In-depth analytical reviews, public sharing links, and downloadable PDF reports.

---

## 🛠️ Tech Stack

### Frontend
- **React.js** (Vite + TypeScript)
- **Tailwind CSS** (Custom glassmorphic layouts & dark mode support)
- **Framer Motion** (Subtle micro-animations and dashboard transitions)
- **React Query** (Server state management and caching)
- **React Router** (Protected client routes and auth guards)

### Backend
- **FastAPI** (Python 3.10+)
- **SQLAlchemy** (Abstracted database layer connecting to MySQL)
- **PyMySQL** (MySQL Python driver)
- **JWT (python-jose)** (Token-based authentication and secure session state)

### AI & Speech
- **OpenAI API** (Configurable LLM provider structure supporting Ollama, Gemini, and Anthropic)
- **Whisper** (Speech-to-Text translation)
- **FAISS & Sentence Transformers** (RAG-based vector database storing company knowledge bases)

---

## 📂 Folder Structure

```
ai-interview-coach/
├── backend/
│   ├── app/
│   │   ├── api/             # API routes (v1 endpoints for auth, interview, code)
│   │   ├── core/            # App configurations, security helpers
│   │   ├── models/          # Declarative SQLAlchemy database schemas
│   │   ├── schemas/         # Pydantic serialization models
│   │   ├── services/        # AI providers, coding sandbox, STAR evaluator
│   │   ├── db/              # Database connection and table setup
│   │   └── main.py          # FastAPI server entry point
│   ├── requirements.txt     # Server package requirements
│   └── .env                 # Server environmental secrets
├── frontend/
│   ├── src/
│   │   ├── components/      # UI widgets (cards, forms, feedback wrappers)
│   │   ├── context/         # Auth and theme context providers
│   │   ├── hooks/           # API state hooks
│   │   ├── pages/           # Landing, Dashboard, Arena, Analyzer, Reports
│   │   ├── services/        # API request clients (Axios base instance)
│   │   ├── App.tsx          # Client routing configuration
│   │   └── main.tsx         # Client root render
│   ├── vite.config.ts       # Vite config (proxy to port 8000)
│   ├── tailwind.config.js   # Tailwind custom styles
│   └── .env                 # Client URL configurations
└── README.md                # Project configuration instructions
```

---

## ⚙️ Local Development Setup

### Database Configuration (MySQL)
1. Ensure your local MySQL server is running.
2. The backend will automatically create the database `interview_coach` on startup if it does not exist, provided your credentials are correct.

### Backend Setup
1. Navigate to the `backend/` directory:
   ```bash
   cd backend
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   # Windows:
   .\venv\Scripts\activate
   # macOS/Linux:
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env` and fill in your keys:
   ```bash
   cp .env.example .env
   ```
5. Start the FastAPI development server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
   - OpenAPI Docs: `http://localhost:8000/docs`
   - Healthcheck: `http://localhost:8000/api/v1/health`

### Frontend Setup
1. Navigate to the `frontend/` directory:
   ```bash
   cd ../frontend
   ```
2. Install npm packages:
   ```bash
   npm install
   ```
3. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
4. Start the Vite development server:
   ```bash
   npm run dev
   ```
   - App URL: `http://localhost:5173`

---

## 🔒 Security Best Practices
- Passwords are encrypted using bcrypt hashing in the database.
- JWT session tokens expire automatically and are validated on every request.
- The coding interview sandbox executes code in an isolated subprocess shell with a timeout (defaulting to 3 seconds), limited memory, and strict imports scanning to block dangerous modules.

---

## 🗺️ Implementation Roadmap
- **Phase 1**: Project Boilerplate & MySQL Connection (Completed)
- **Phase 2**: Authentication (User registry, logins, JWT protection)
- **Phase 3**: Dashboard Interface & Gamification (Streaks/strengths overview)
- **Phase 4**: Resume Parser (ATS checker, question generation)
- **Phase 5**: AI Interview Engine (Voice integrations, company modes)
- **Phase 6**: STAR Method Evaluator (Behavioral grading)
- **Phase 7**: Coding Interview Arena (Subprocess sandbox executor)
- **Phase 8**: Career Mentor (Roadmap visualizer, PDF report downloads)
- **Phase 9**: Deployment & Polishing
