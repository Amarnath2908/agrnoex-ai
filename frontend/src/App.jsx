import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import { useAuthStore } from './store'
import AppLayout from './components/layout/AppLayout'
import Onboarding from './pages/Onboarding'
import Dashboard from './pages/Dashboard'
import Landing from './pages/Landing'
import Scan from './pages/Scan'
import Results from './pages/Results'
import History from './pages/History'
import Insights from './pages/Insights'
import Profile from './pages/Profile'
import AgriBotWidget from './components/chat/AgriBotWidget'

function PrivateRoute({ children }) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated)
  return isAuthenticated ? children : <Navigate to="/welcome" replace />
}

export default function App() {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated)

  return (
    <BrowserRouter>
      <Toaster
        position="top-right"
        toastOptions={{
          style: {
            background: '#111f14',
            color: '#f0fdf4',
            border: '1px solid rgba(56,161,78,0.2)',
            borderRadius: '12px',
            fontSize: '0.875rem',
          },
          success: { iconTheme: { primary: '#4ade80', secondary: '#0d1a0f' } },
          error: { iconTheme: { primary: '#ef4444', secondary: '#0d1a0f' } },
        }}
      />
      <Routes>
        {/* Public Landing & Welcome Pages */}
        <Route path="/welcome" element={<Landing />} />
        <Route path="/login" element={<Onboarding mode="login" />} />
        <Route path="/register" element={<Onboarding mode="register" />} />

        {/* Root Path: Show Welcome page if not authenticated, else Dashboard */}
        <Route
          path="/"
          element={isAuthenticated ? <Navigate to="/dashboard" replace /> : <Landing />}
        />

        {/* Protected Application Routes */}
        <Route
          path="/*"
          element={
            <PrivateRoute>
              <AppLayout>
                <Routes>
                  <Route path="/dashboard" element={<Dashboard />} />
                  <Route path="/scan" element={<Scan />} />
                  <Route path="/results/:scanId?" element={<Results />} />
                  <Route path="/history" element={<History />} />
                  <Route path="/insights" element={<Insights />} />
                  <Route path="/profile" element={<Profile />} />
                  <Route path="*" element={<Navigate to="/dashboard" replace />} />
                </Routes>
                <AgriBotWidget />
              </AppLayout>
            </PrivateRoute>
          }
        />
      </Routes>
    </BrowserRouter>
  )
}
