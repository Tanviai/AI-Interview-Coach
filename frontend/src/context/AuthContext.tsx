import React, { createContext, useState, useEffect, useContext } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../services/api'

interface Profile {
  id: number
  user_id: number
  first_name: string | null
  last_name: string | null
  avatar_url: string | null
  role_preference: string | null
  experience_level: string | null
  target_company: string | null
  resume_score: number | null
  streak_count: number
}

interface User {
  id: number
  email: string
  is_active: boolean
  is_admin: boolean
  created_at: string
  profile: Profile | null
}

interface AuthContextType {
  user: User | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (email: string, password: string) => Promise<void>
  logout: () => void
  updateProfile: (data: Partial<Profile>) => Promise<void>
  refreshUser: () => Promise<void>
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const navigate = useNavigate()

  // Fetch current user details if a token exists in local storage
  const refreshUser = async () => {
    const token = localStorage.getItem('token')
    if (!token) {
      setUser(null)
      setLoading(false)
      return
    }
    
    try {
      const response = await api.get<User>('/auth/me')
      setUser(response.data)
    } catch (err) {
      console.error('Error validating token:', err)
      // Token is likely invalid or expired
      localStorage.removeItem('token')
      setUser(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    refreshUser()
  }, [])

  // Action: User Login
  const login = async (email: string, password: string) => {
    setLoading(true)
    try {
      const response = await api.post<{ access_token: string; token_type: string }>('/auth/login', {
        email,
        password,
      })
      localStorage.setItem('token', response.data.access_token)
      // Retrieve profile details
      const userResponse = await api.get<User>('/auth/me')
      setUser(userResponse.data)
      navigate('/')
    } catch (err: any) {
      localStorage.removeItem('token')
      setUser(null)
      throw new Error(err.response?.data?.detail || 'Login failed. Please check your credentials.')
    } finally {
      setLoading(false)
    }
  }

  // Action: User Registration
  const register = async (email: string, password: string) => {
    setLoading(true)
    try {
      // Create user account
      await api.post('/auth/register', { email, password })
      // Auto login user after successful signup
      await login(email, password)
    } catch (err: any) {
      throw new Error(err.response?.data?.detail || 'Registration failed. Try again.')
    } finally {
      setLoading(false)
    }
  }

  // Action: Logout
  const logout = () => {
    localStorage.removeItem('token')
    setUser(null)
    navigate('/login')
  }

  // Action: Update Profile Details
  const updateProfile = async (data: Partial<Profile>) => {
    try {
      const response = await api.put<User>('/auth/profile', data)
      setUser(response.data)
    } catch (err: any) {
      throw new Error(err.response?.data?.detail || 'Failed to update profile.')
    }
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        login,
        register,
        logout,
        updateProfile,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => {
  const context = useContext(AuthContext)
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
