import { useState, useEffect } from 'react'
import { Terminal, Play, CheckCircle2, Clock, Layers } from 'lucide-react'
import api from '../services/api'

interface CodingQuestion {
  id: number
  title: string
  difficulty: string
  category: string
  description: string
  starter_code: Record<string, string>
  test_cases: Array<{ input: string; expected: string }>
}

interface TestResult {
  test_case: number
  input: string
  expected: string
  passed: boolean
}

export default function CodingPractice() {
  const [questions, setQuestions] = useState<CodingQuestion[]>([])
  const [selectedQuestion, setSelectedQuestion] = useState<CodingQuestion | null>(null)
  const [language, setLanguage] = useState<string>('python')
  const [code, setCode] = useState<string>('')
  
  const [running, setRunning] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [loading, setLoading] = useState(true)
  
  const [runOutput, setRunOutput] = useState<{
    stdout: string
    stderr: string
    execution_time_ms: number
    success: boolean
    passed_tests: number
    total_tests: number
    test_results?: TestResult[]
  } | null>(null)
  
  const [submissionResult, setSubmissionResult] = useState<{
    status: string
    passed_tests: number
    total_tests: number
    execution_time_ms: number
    output: string
  } | null>(null)

  useEffect(() => {
    const fetchQuestions = async () => {
      try {
        const response = await api.get('/coding/questions')
        setQuestions(response.data)
        if (response.data.length > 0) {
          const q = response.data[0]
          setSelectedQuestion(q)
          setCode(q.starter_code?.python || '')
        }
      } catch (err) {
        console.error("Failed to load questions:", err)
      } finally {
        setLoading(false)
      }
    }
    fetchQuestions()
  }, [])

  const handleSelectQuestion = (q: CodingQuestion) => {
    setSelectedQuestion(q)
    setCode(q.starter_code?.[language] || '')
    setRunOutput(null)
    setSubmissionResult(null)
  }

  const handleLanguageChange = (lang: string) => {
    setLanguage(lang)
    if (selectedQuestion?.starter_code?.[lang]) {
      setCode(selectedQuestion.starter_code[lang])
    }
  }

  const handleRun = async () => {
    if (!selectedQuestion || running) return
    setRunning(true)
    setSubmissionResult(null)
    try {
      const response = await api.post('/coding/run', {
        question_id: selectedQuestion.id,
        language,
        code
      })
      setRunOutput(response.data)
    } catch (err: any) {
      setRunOutput({
        stdout: '',
        stderr: err.response?.data?.detail || "Execution failed.",
        execution_time_ms: 0,
        success: false,
        passed_tests: 0,
        total_tests: selectedQuestion.test_cases.length
      })
    } finally {
      setRunning(false)
    }
  }

  const handleSubmit = async () => {
    if (!selectedQuestion || submitting) return
    setSubmitting(true)
    try {
      const response = await api.post('/coding/submit', {
        question_id: selectedQuestion.id,
        language,
        code
      })
      setSubmissionResult(response.data)
    } catch (err: any) {
      setSubmissionResult({
        status: "Error",
        passed_tests: 0,
        total_tests: selectedQuestion.test_cases.length,
        execution_time_ms: 0,
        output: err.response?.data?.detail || "Submission failed."
      })
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center">
        <div className="flex flex-col items-center space-y-4">
          <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin"></div>
          <p className="text-sm font-medium text-muted-foreground">Loading Coding Arena...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-7xl mx-auto space-y-6 py-4">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-border pb-4">
        <div className="space-y-1">
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight flex items-center gap-2.5">
            <Terminal className="text-primary" size={28} />
            <span>Coding Interview Arena</span>
          </h1>
          <p className="text-xs text-muted-foreground">
            Solve algorithmic problems in Python, JavaScript, C++, or Java. Tested with real execution runtimes.
          </p>
        </div>

        {/* Problem quick picker */}
        <div className="flex items-center gap-2">
          <span className="text-xs font-bold text-muted-foreground uppercase">Problem:</span>
          <select
            value={selectedQuestion?.id || 1}
            onChange={(e) => {
              const q = questions.find(item => item.id === Number(e.target.value))
              if (q) handleSelectQuestion(q)
            }}
            className="p-2 border border-border bg-card rounded-lg text-xs font-semibold focus:ring-1 focus:ring-primary focus:outline-none"
          >
            {questions.map((q) => (
              <option key={q.id} value={q.id}>
                {q.id}. {q.title} ({q.difficulty})
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Main Grid: Left (Description) & Right (Editor + Runner) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Problem Details (5 Cols) */}
        <div className="lg:col-span-5 bg-card border border-border p-5 rounded-2xl shadow-sm space-y-4">
          {selectedQuestion && (
            <>
              <div className="flex items-center justify-between border-b border-border pb-3">
                <div>
                  <span className="text-[10px] uppercase font-bold text-primary tracking-wider">
                    {selectedQuestion.category}
                  </span>
                  <h2 className="text-lg font-bold mt-0.5">{selectedQuestion.title}</h2>
                </div>
                <span className={`px-2.5 py-0.5 rounded-md text-xs font-bold ${
                  selectedQuestion.difficulty === 'Easy'
                    ? 'bg-emerald-500/10 text-emerald-500 border border-emerald-500/20'
                    : 'bg-amber-500/10 text-amber-500 border border-amber-500/20'
                }`}>
                  {selectedQuestion.difficulty}
                </span>
              </div>

              <div className="text-xs text-muted-foreground leading-relaxed whitespace-pre-wrap space-y-2">
                <p>{selectedQuestion.description}</p>
              </div>

              {/* Sample Test Cases */}
              <div className="space-y-2 pt-2 border-t border-border">
                <span className="text-xs font-bold text-foreground block flex items-center gap-1.5">
                  <Layers size={14} className="text-primary" />
                  <span>Sample Test Cases</span>
                </span>
                <div className="space-y-2">
                  {selectedQuestion.test_cases.map((tc, idx) => (
                    <div key={idx} className="p-2.5 bg-muted/20 border border-border rounded-lg text-[11px] font-mono space-y-1">
                      <div><span className="text-muted-foreground font-sans">Input:</span> {tc.input}</div>
                      <div><span className="text-muted-foreground font-sans">Expected:</span> <span className="text-primary">{tc.expected}</span></div>
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}
        </div>

        {/* Right Column: Code Editor + Controls (7 Cols) */}
        <div className="lg:col-span-7 space-y-4">
          <div className="bg-card border border-border rounded-2xl shadow-sm overflow-hidden flex flex-col">
            {/* Editor Toolbar */}
            <div className="p-3 bg-muted/30 border-b border-border flex items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold text-muted-foreground uppercase">Language:</span>
                <select
                  value={language}
                  onChange={(e) => handleLanguageChange(e.target.value)}
                  className="px-2.5 py-1 bg-card border border-border rounded-md text-xs font-semibold focus:outline-none focus:ring-1 focus:ring-primary"
                >
                  <option value="python">Python 3</option>
                  <option value="javascript">JavaScript (Node.js)</option>
                  <option value="cpp">C++ (g++)</option>
                  <option value="java">Java</option>
                </select>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={handleRun}
                  disabled={running || submitting}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-muted hover:bg-muted/80 text-foreground font-semibold rounded-lg text-xs transition disabled:opacity-50"
                >
                  <Play size={13} className="text-primary fill-primary" />
                  <span>{running ? 'Running...' : 'Run Code'}</span>
                </button>

                <button
                  type="button"
                  onClick={handleSubmit}
                  disabled={running || submitting}
                  className="inline-flex items-center gap-1.5 px-4 py-1.5 bg-primary text-primary-foreground font-bold rounded-lg text-xs hover:bg-opacity-95 transition shadow-sm disabled:opacity-50"
                >
                  <CheckCircle2 size={14} />
                  <span>{submitting ? 'Testing...' : 'Submit'}</span>
                </button>
              </div>
            </div>

            {/* Code Input Area */}
            <textarea
              value={code}
              onChange={(e) => setCode(e.target.value)}
              rows={14}
              spellCheck={false}
              className="w-full p-4 bg-card/60 font-mono text-xs leading-relaxed focus:outline-none resize-none border-none text-foreground scrollbar-thin"
              placeholder="// Write your solution here..."
            />
          </div>

          {/* Test Results / Execution Output Panel */}
          {(runOutput || submissionResult) && (
            <div className="bg-card border border-border p-4 rounded-2xl shadow-sm space-y-3">
              <div className="flex items-center justify-between border-b border-border pb-2 text-xs">
                <span className="font-bold flex items-center gap-1.5">
                  <Terminal size={14} className="text-primary" />
                  <span>Execution Telemetry</span>
                </span>
                
                {runOutput && (
                  <div className="flex items-center gap-3 text-xs">
                    <span className="flex items-center gap-1 text-muted-foreground">
                      <Clock size={13} />
                      <span>{runOutput.execution_time_ms} ms</span>
                    </span>
                    <span className={`font-bold px-2 py-0.5 rounded ${
                      runOutput.success ? 'bg-emerald-500/10 text-emerald-500' : 'bg-rose-500/10 text-rose-500'
                    }`}>
                      {runOutput.passed_tests} / {runOutput.total_tests} Passed
                    </span>
                  </div>
                )}

                {submissionResult && (
                  <span className={`font-bold px-2.5 py-0.5 rounded text-xs ${
                    submissionResult.status === 'Accepted'
                      ? 'bg-emerald-500/10 text-emerald-500 border border-emerald-500/20'
                      : 'bg-rose-500/10 text-rose-500 border border-rose-500/20'
                  }`}>
                    {submissionResult.status} ({submissionResult.passed_tests}/{submissionResult.total_tests})
                  </span>
                )}
              </div>

              {/* Output terminal view */}
              <div className="p-3 bg-muted/20 border border-border rounded-xl font-mono text-xs space-y-2">
                {runOutput?.stdout && (
                  <div>
                    <span className="text-[10px] text-muted-foreground block font-sans uppercase font-bold">Standard Output:</span>
                    <pre className="text-foreground whitespace-pre-wrap">{runOutput.stdout}</pre>
                  </div>
                )}
                {runOutput?.stderr && (
                  <div>
                    <span className="text-[10px] text-rose-500 block font-sans uppercase font-bold">Error Trace:</span>
                    <pre className="text-rose-500 whitespace-pre-wrap">{runOutput.stderr}</pre>
                  </div>
                )}
                {submissionResult && !runOutput && (
                  <div>
                    <span className="text-[10px] text-muted-foreground block font-sans uppercase font-bold">Submission Result:</span>
                    <pre className="text-foreground whitespace-pre-wrap">{submissionResult.output}</pre>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
