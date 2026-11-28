import React, { useState, useEffect, useRef } from 'react';
import { ThemeProvider } from './context/ThemeContext';
import { AuthProvider, useAuth } from './context/AuthContext';
import Sidebar from './components/Sidebar';
import Header from './components/Header';
import Dashboard from './pages/Dashboard';
import CustomerLookup from './pages/CustomerLookup';
import CustomerSimulation from './pages/CustomerSimulation';
import BatchScoring from './pages/BatchScoring';
import PredictionHistory from './pages/PredictionHistory';
import Login from './pages/Login';
import Signup from './pages/Signup';
import { api } from './services/api';
import { Target } from 'lucide-react';

const DEFAULT_PAGE = 'batch';
const VALID_PAGES = ['batch', 'dashboard', 'lookup', 'simulation', 'history'];

const PAGE_META = {
  batch: {
    title: 'Analyze Multiple Customers',
    subtitle: 'Upload a spreadsheet of customers to predict revenue and assign retention plans all at once'
  },
  dashboard: {
    title: 'Customer Overview',
    subtitle: 'See customer numbers, expected revenue, and retention risk in one place'
  },
  lookup: {
    title: 'Customer Filter & Segment Explorer',
    subtitle: 'Filter and explore customer accounts by segment, risk of leaving, expected revenue, recency, and purchase frequency'
  },
  simulation: {
    title: 'Try Different Scenarios',
    subtitle: 'Test how changes in customer activity affect future revenue and retention'
  },
  history: {
    title: 'Previous Predictions',
    subtitle: 'View and filter past prediction records stored in your database'
  }
};

/**
 * Restore current page on browser refresh for already-authenticated users,
 * defaulting to 'batch' (Analyze Multiple Customers) for fresh sessions.
 */
function getInitialPage() {
  try {
    const saved = localStorage.getItem('retainiq_active_page');
    if (saved && VALID_PAGES.includes(saved)) {
      return saved;
    }
  } catch {
    // fallback
  }
  return DEFAULT_PAGE;
}

function AppContent() {
  const { isAuthenticated, loading } = useAuth();
  const [authView, setAuthView] = useState('login'); // 'login' | 'signup'
  const [activePage, setActivePage] = useState(getInitialPage);
  const [health, setHealth] = useState(null);

  // Track authentication status transitions
  const prevAuthRef = useRef(isAuthenticated);

  useEffect(() => {
    // When a user successfully logs in or signs up from an unauthenticated state,
    // always land them directly on the Analyze Multiple Customers (batch) page.
    if (!prevAuthRef.current && isAuthenticated) {
      setActivePage(DEFAULT_PAGE);
      localStorage.setItem('retainiq_active_page', DEFAULT_PAGE);
    }
    prevAuthRef.current = isAuthenticated;
  }, [isAuthenticated]);

  useEffect(() => {
    async function checkHealth() {
      if (isAuthenticated) {
        try {
          const res = await api.getHealth();
          setHealth(res);
        } catch (err) {
          console.error('FastAPI health check failed:', err);
        }
      }
    }
    checkHealth();
  }, [isAuthenticated]);

  const handlePageChange = (newPage) => {
    if (VALID_PAGES.includes(newPage)) {
      setActivePage(newPage);
      localStorage.setItem('retainiq_active_page', newPage);
    }
  };

  // Loading indicator during initial session verification
  if (loading) {
    return (
      <div className="h-screen w-screen flex flex-col items-center justify-center bg-slate-50 dark:bg-[#0B0F19] text-slate-900 dark:text-white transition-colors duration-200">
        <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-sky-500 to-indigo-600 flex items-center justify-center shadow-lg shadow-sky-500/25 mb-4 animate-bounce">
          <Target className="w-6 h-6 text-white" />
        </div>
        <div className="w-6 h-6 border-2 border-sky-500/30 border-t-sky-500 rounded-full animate-spin mb-3" />
        <p className="text-xs font-semibold text-slate-500 dark:text-slate-400">
          Loading RetainIQ...
        </p>
      </div>
    );
  }

  // If unauthenticated, display Login or Signup pages
  if (!isAuthenticated) {
    if (authView === 'signup') {
      return <Signup onNavigateToLogin={() => setAuthView('login')} />;
    }
    return <Login onNavigateToSignup={() => setAuthView('signup')} />;
  }

  const meta = PAGE_META[activePage] || PAGE_META[DEFAULT_PAGE];

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-50 dark:bg-[#0B0F19] text-slate-900 dark:text-[#F8FAFC] transition-colors duration-200">
      {/* Sidebar Navigation */}
      <Sidebar activePage={activePage} setActivePage={handlePageChange} />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col h-full overflow-hidden">
        {/* Top Header with User Profile and Logout */}
        <Header
          title={meta.title}
          subtitle={meta.subtitle}
          health={health}
        />

        {/* Dynamic Protected Page Container */}
        <main className="flex-1 overflow-y-auto">
          {activePage === 'batch' && <BatchScoring />}
          {activePage === 'dashboard' && <Dashboard />}
          {activePage === 'lookup' && <CustomerLookup />}
          {activePage === 'simulation' && <CustomerSimulation />}
          {activePage === 'history' && <PredictionHistory />}
        </main>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <AppContent />
      </AuthProvider>
    </ThemeProvider>
  );
}
