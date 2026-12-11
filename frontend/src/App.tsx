import React from 'react'
import { Routes, Route, Link, useLocation } from 'react-router-dom'
import { LayoutDashboard, Award, Sparkles, Terminal, FileText, ShieldAlert, LogOut, Moon, Sun, User as UserIcon, History } from 'lucide-react'
import { useAuth } from './context/AuthContext'
import { useTheme } from './context/ThemeContext'
import { ProtectedRoute, GuestRoute } from './components/RouteGuards'
import Login from './pages/Login'
import Register from './pages/Register'
import Dashboard from './pages/Dashboard'
import Resume from './pages/Resume'
import InterviewSetup from './pages/InterviewSetup'
import InterviewRoom from './pages/InterviewRoom'
import InterviewReport from './pages/InterviewReport'
import InterviewHistory from './pages/InterviewHistory'
import CodingPractice from './pages/CodingPractice'
import CareerMentor from './pages/CareerMentor'
import Profile from './pages/Profile'

// --- Main Navigation Layout ---
const MainLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth()
  const location = useLocation()
  const { isDarkMode, toggleTheme } = useTheme()

  const userInitial = user?.email.charAt(0).toUpperCase() || 'U'
  const displayName = user?.profile?.first_name 
    ? `${user.profile.first_name} ${user.profile.last_name || ''}`.trim()
    : user?.email.split('@')[0]

  const isActive = (path: string) => {
    if (path === '/') return location.pathname === '/'
    if (path === '/interview') {
      return (
        location.pathname === '/interview' ||
        location.pathname.startsWith('/interview/room') ||
        location.pathname.startsWith('/interview/report')
      )
    }
    return location.pathname.startsWith(path)
  }

  const navClass = (path: string) => `flex items-center space-x-3 px-3 py-2.5 rounded-lg text-sm font-medium transition ${
    isActive(path) 
      ? 'bg-primary text-primary-foreground font-semibold shadow-xs' 
      : 'text-muted-foreground hover:bg-muted hover:text-foreground'
  }`

  return (
    <div className="min-h-screen bg-background text-foreground flex">
      {/* Sidebar Navigation */}
      <aside className="w-64 border-r border-border bg-card flex flex-col justify-between sticky top-0 h-screen hidden md:flex">
        <div className="p-6 space-y-6">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-primary rounded-lg text-primary-foreground">
              <Sparkles size={20} />
            </div>
            <span className="font-extrabold text-xl tracking-tight">InterviewCoach</span>
          </div>
          
          <nav className="space-y-1">
            <Link to="/" className={navClass('/')}>
              <LayoutDashboard size={18} />
              <span>Dashboard</span>
            </Link>
            <Link to="/interview" className={navClass('/interview')}>
              <Award size={18} />
              <span>Interview Coach</span>
            </Link>
            <Link to="/interview/history" className={navClass('/interview/history')}>
              <History size={18} />
              <span>Interview History</span>
            </Link>
            <Link to="/coding" className={navClass('/coding')}>
              <Terminal size={18} />
              <span>Coding Arena</span>
            </Link>
            <Link to="/resume" className={navClass('/resume')}>
              <FileText size={18} />
              <span>Resume Parser</span>
            </Link>
            <Link to="/mentor" className={navClass('/mentor')}>
              <Sparkles size={18} />
              <span>AI Career Mentor</span>
            </Link>
            <Link to="/profile" className={navClass('/profile')}>
              <UserIcon size={18} />
              <span>Profile</span>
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
          <Link to="/profile" className="flex items-center space-x-3 px-2 py-1.5 rounded-lg hover:bg-muted transition group">
            <div className="h-9 w-9 rounded-full bg-primary/20 text-primary flex items-center justify-center font-bold text-sm">
              {userInitial}
            </div>
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold truncate leading-none mb-1 group-hover:text-primary transition">{displayName}</p>
              <p className="text-xs text-muted-foreground truncate">{user?.email}</p>
            </div>
          </Link>

          <button 
            onClick={toggleTheme}
            className="w-full flex items-center justify-between px-3 py-2 rounded-lg hover:bg-muted text-xs font-medium transition text-foreground"
          >
            <span className="flex items-center space-x-3">
              {isDarkMode ? <Sun size={16} className="text-amber-500" /> : <Moon size={16} className="text-indigo-600" />}
              <span>{isDarkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}</span>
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
            <span className="text-foreground font-medium capitalize">
              {location.pathname === '/' ? 'Dashboard' : location.pathname.split('/')[1]}
            </span>
          </div>
          
          <div className="flex items-center space-x-4">
            <button
              onClick={toggleTheme}
              title={isDarkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
              className="p-2 rounded-lg border border-border bg-card hover:bg-muted text-foreground transition"
            >
              {isDarkMode ? <Sun size={16} className="text-amber-500" /> : <Moon size={16} className="text-indigo-600" />}
            </button>
            <Link to="/profile" className="text-sm font-semibold text-muted-foreground flex items-center space-x-2 hover:text-foreground transition">
              <UserIcon size={16} />
              <span className="hidden sm:inline">{user?.email}</span>
            </Link>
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
              <Route path="/" element={<Dashboard />} />
              <Route path="/interview" element={<InterviewSetup />} />
              <Route path="/interview/room/:id" element={<InterviewRoom />} />
              <Route path="/interview/report/:id" element={<InterviewReport />} />
              <Route path="/interview/history" element={<InterviewHistory />} />
              <Route path="/coding" element={<CodingPractice />} />
              <Route path="/resume" element={<Resume />} />
              <Route path="/mentor" element={<CareerMentor />} />
              <Route path="/profile" element={<Profile />} />
              <Route path="/settings" element={<Profile />} />
            </Routes>
          </MainLayout>
        </ProtectedRoute>
      } />
    </Routes>
  )
}
