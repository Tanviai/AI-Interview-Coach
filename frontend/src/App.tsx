import React from 'react'
import { Routes, Route, Link } from 'react-router-dom'
import { LayoutDashboard, Award, Sparkles, Terminal, FileText, Settings, ShieldAlert, LogOut, Moon, Sun, User as UserIcon } from 'lucide-react'
import { useAuth } from './context/AuthContext'
import { ProtectedRoute, GuestRoute } from './components/RouteGuards'
import Login from './pages/Login'
import Register from './pages/Register'

// --- Component Placeholders for Routing ---
const DashboardPage = () => {
  const { user } = useAuth()
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight">
            Hello, {user?.profile?.first_name || user?.email.split('@')[0]} 👋
          </h1>
          <p className="text-muted-foreground mt-1">Ready to ace your next job interview?</p>
        </div>
        <div className="flex items-center space-x-2 bg-primary/10 border border-primary/20 text-primary px-4 py-2 rounded-lg text-sm font-semibold">
          <Sparkles size={16} />
          <span>Daily Streak: {user?.profile?.streak_count || 0} Days</span>
        </div>
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="p-6 bg-card rounded-xl border border-border shadow-sm flex flex-col justify-between h-48 hover:shadow-md transition">
          <div>
            <h2 className="text-lg font-semibold">Mock Interview Coach</h2>
            <p className="text-sm text-muted-foreground mt-1">Practice HR, Technical, and Behavioral questions in a simulated environment.</p>
          </div>
          <Link to="/interview" className="mt-4 px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm text-center font-medium hover:bg-opacity-90 transition">
            Start Interview
          </Link>
        </div>
        <div className="p-6 bg-card rounded-xl border border-border shadow-sm flex flex-col justify-between h-48 hover:shadow-md transition">
          <div>
            <h2 className="text-lg font-semibold">Coding Arena</h2>
            <p className="text-sm text-muted-foreground mt-1">Hone your algorithms, test complexity, and submit solutions with our editor.</p>
          </div>
          <Link to="/coding" className="mt-4 px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm text-center font-medium hover:bg-opacity-90 transition">
            Enter Arena
          </Link>
        </div>
        <div className="p-6 bg-card rounded-xl border border-border shadow-sm flex flex-col justify-between h-48 hover:shadow-md transition">
          <div>
            <h2 className="text-lg font-semibold">Resume Analyzer</h2>
            <p className="text-sm text-muted-foreground mt-1">Upload your resume for custom ATS grading and AI-generated interview prep.</p>
          </div>
          <Link to="/resume" className="mt-4 px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm text-center font-medium hover:bg-opacity-90 transition">
            Analyze Resume
          </Link>
        </div>
      </div>
    </div>
  )
}

const PagePlaceholder = ({ name }: { name: string }) => (
  <div className="space-y-4">
    <h1 className="text-3xl font-extrabold tracking-tight">{name}</h1>
    <p className="text-muted-foreground">This feature is coming soon in the next development phase.</p>
  </div>
)

// --- Main Navigation Layout ---
const MainLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth()
  const [isDarkMode, setIsDarkMode] = React.useState(true)

  React.useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add('dark')
    } else {
      document.documentElement.classList.remove('dark')
    }
  }, [isDarkMode])

  const userInitial = user?.email.charAt(0).toUpperCase() || 'U'
  const displayName = user?.profile?.first_name 
    ? `${user.profile.first_name} ${user.profile.last_name || ''}`.trim()
    : user?.email.split('@')[0]

  return (
    <div className="min-h-screen bg-background text-foreground flex">
      {/* Sidebar Navigation */}
      <aside className="w-64 border-r border-border bg-card flex flex-col justify-between sticky top-0 h-screen hidden md:flex">
        <div className="p-6 space-y-8">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-primary rounded-lg text-primary-foreground">
              <Sparkles size={20} />
            </div>
            <span className="font-extrabold text-xl tracking-tight">InterviewCoach</span>
          </div>
          
          <nav className="space-y-1">
            <Link to="/" className="flex items-center space-x-3 px-3 py-2.5 rounded-lg hover:bg-muted text-sm font-medium transition">
              <LayoutDashboard size={18} />
              <span>Dashboard</span>
            </Link>
            <Link to="/interview" className="flex items-center space-x-3 px-3 py-2.5 rounded-lg hover:bg-muted text-sm font-medium transition">
              <Award size={18} />
              <span>Interview Coach</span>
            </Link>
            <Link to="/coding" className="flex items-center space-x-3 px-3 py-2.5 rounded-lg hover:bg-muted text-sm font-medium transition">
              <Terminal size={18} />
              <span>Coding Arena</span>
            </Link>
            <Link to="/resume" className="flex items-center space-x-3 px-3 py-2.5 rounded-lg hover:bg-muted text-sm font-medium transition">
              <FileText size={18} />
              <span>Resume Parser</span>
            </Link>
            <Link to="/mentor" className="flex items-center space-x-3 px-3 py-2.5 rounded-lg hover:bg-muted text-sm font-medium transition">
              <Sparkles size={18} />
              <span>AI Career Mentor</span>
            </Link>
            <Link to="/settings" className="flex items-center space-x-3 px-3 py-2.5 rounded-lg hover:bg-muted text-sm font-medium transition">
              <Settings size={18} />
              <span>Settings</span>
            </Link>
            {user?.is_admin && (
              <Link to="/admin" className="flex items-center space-x-3 px-3 py-2.5 rounded-lg hover:bg-muted text-sm font-medium transition text-amber-500">
                <ShieldAlert size={18} />
                <span>Admin Panel</span>
              </Link>
            )}
          </nav>
        </div>

        <div className="p-6 border-t border-border space-y-4">
          {/* User profile widget */}
          <div className="flex items-center space-x-3 px-2">
            <div className="h-9 w-9 rounded-full bg-primary/20 text-primary flex items-center justify-center font-bold text-sm">
              {userInitial}
            </div>
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold truncate leading-none mb-1">{displayName}</p>
              <p className="text-xs text-muted-foreground truncate">{user?.email}</p>
            </div>
          </div>

          <button 
            onClick={() => setIsDarkMode(!isDarkMode)}
            className="w-full flex items-center justify-between px-3 py-2 rounded-lg hover:bg-muted text-xs font-medium transition text-muted-foreground"
          >
            <span className="flex items-center space-x-3">
              {isDarkMode ? <Sun size={16} /> : <Moon size={16} />}
              <span>{isDarkMode ? 'Light Mode' : 'Dark Mode'}</span>
            </span>
          </button>
          
          <button 
            onClick={logout}
            className="w-full flex items-center space-x-3 px-3 py-2 rounded-lg text-destructive hover:bg-destructive/10 text-sm font-medium transition"
          >
            <LogOut size={18} />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 border-b border-border bg-card/50 backdrop-blur flex items-center justify-between px-6 md:px-8 sticky top-0 z-40">
          <div className="flex items-center space-x-3 md:hidden">
            <div className="p-2 bg-primary rounded-lg text-primary-foreground">
              <Sparkles size={18} />
            </div>
            <span className="font-extrabold text-lg tracking-tight">InterviewCoach</span>
          </div>
          <div className="hidden md:flex items-center space-x-2 text-sm text-muted-foreground">
            <span>Workspace</span>
            <span>/</span>
            <span className="text-foreground font-medium">Dashboard</span>
          </div>
          
          <div className="flex items-center space-x-4">
            <div className="text-sm font-semibold text-muted-foreground flex items-center space-x-2">
              <UserIcon size={16} />
              <span className="hidden sm:inline">{user?.email}</span>
            </div>
          </div>
        </header>

        <main className="flex-1 p-6 md:p-8 max-w-7xl w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <Routes>
      {/* Guest Authentication Pages */}
      <Route path="/login" element={<GuestRoute><Login /></GuestRoute>} />
      <Route path="/register" element={<GuestRoute><Register /></GuestRoute>} />

      {/* Protected Main SaaS Pages */}
      <Route path="/*" element={
        <ProtectedRoute>
          <MainLayout>
            <Routes>
              <Route path="/" element={<DashboardPage />} />
              <Route path="/interview" element={<PagePlaceholder name="AI Mock Interview Coach" />} />
              <Route path="/coding" element={<PagePlaceholder name="Coding Interview Arena" />} />
              <Route path="/resume" element={<PagePlaceholder name="Resume Analyzer & ATS Scoring" />} />
              <Route path="/mentor" element={<PagePlaceholder name="AI Career Mentor" />} />
              <Route path="/settings" element={<PagePlaceholder name="Settings" />} />
              <Route path="/admin" element={<PagePlaceholder name="Admin Control Panel" />} />
            </Routes>
          </MainLayout>
        </ProtectedRoute>
      } />
    </Routes>
  )
}
