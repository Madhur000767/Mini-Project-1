import React, { createContext, useContext, useState, useEffect } from 'react';
import { api } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const savedUser = localStorage.getItem('retainiq_user');
      return savedUser ? JSON.parse(savedUser) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState(() => localStorage.getItem('retainiq_token'));
  const [loading, setLoading] = useState(true);

  // Check and validate existing session on mount
  useEffect(() => {
    async function initAuth() {
      const storedToken = localStorage.getItem('retainiq_token');
      if (storedToken) {
        try {
          const res = await api.getMe();
          if (res && res.user) {
            setUser(res.user);
            localStorage.setItem('retainiq_user', JSON.stringify(res.user));
          } else {
            logout();
          }
        } catch {
          logout();
        }
      } else {
        setUser(null);
      }
      setLoading(false);
    }

    initAuth();

    // Listen for unauthorized events emitted by api.js
    const handleUnauthorized = () => {
      logout();
    };
    window.addEventListener('retainiq_auth_unauthorized', handleUnauthorized);
    return () => window.removeEventListener('retainiq_auth_unauthorized', handleUnauthorized);
  }, []);

  const login = async (email, password) => {
    const data = await api.login({ email, password });
    if (data && data.access_token && data.user) {
      localStorage.setItem('retainiq_token', data.access_token);
      localStorage.setItem('retainiq_user', JSON.stringify(data.user));
      localStorage.setItem('retainiq_active_page', 'batch');
      setToken(data.access_token);
      setUser(data.user);
      return data.user;
    }
    throw new Error('Invalid response from login server.');
  };

  const signup = async ({ full_name, email, password, confirm_password }) => {
    const data = await api.signup({ full_name, email, password, confirm_password });
    if (data && data.access_token && data.user) {
      localStorage.setItem('retainiq_token', data.access_token);
      localStorage.setItem('retainiq_user', JSON.stringify(data.user));
      localStorage.setItem('retainiq_active_page', 'batch');
      setToken(data.access_token);
      setUser(data.user);
      return data.user;
    }
    throw new Error('Invalid response from signup server.');
  };

  const logout = async () => {
    await api.logout();
    localStorage.removeItem('retainiq_active_page');
    setUser(null);
    setToken(null);
  };

  const value = {
    user,
    token,
    isAuthenticated: !!token && !!user,
    loading,
    login,
    signup,
    logout,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
