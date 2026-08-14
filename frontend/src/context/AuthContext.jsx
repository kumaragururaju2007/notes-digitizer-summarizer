import React, { createContext, useContext, useState, useEffect } from 'react';
import { api } from '../services/api';

const AuthContext = createContext();

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(() => localStorage.getItem('notewise_token') || null);
  const [loading, setLoading] = useState(true);
  const [authView, setAuthView] = useState('login'); // 'login' | 'register' | 'forgot-password' | 'reset-password'
  const [authNotice, setAuthNotice] = useState(null);
  const [resetToken, setResetToken] = useState(null);

  // Sync token changes to localStorage
  useEffect(() => {
    if (token) {
      localStorage.setItem('notewise_token', token);
    } else {
      localStorage.removeItem('notewise_token');
    }
  }, [token]);

  // Initial user session verification
  useEffect(() => {
    async function initAuth() {
      try {
        const res = await api.getMe();
        if (res && res.authenticated && res.user) {
          setUser(res.user);
        } else {
          setUser(null);
        }
      } catch (err) {
        setUser(null);
        setToken(null);
      } finally {
        setLoading(false);
      }
    }
    initAuth();
  }, []);

  // Listen for unauthorized 401 session expiration
  useEffect(() => {
    function handleUnauthorized() {
      setUser(null);
      setToken(null);
      setAuthNotice('Your session has expired. Please sign in again.');
      setAuthView('login');
    }
    window.addEventListener('notewise_unauthorized', handleUnauthorized);
    return () => window.removeEventListener('notewise_unauthorized', handleUnauthorized);
  }, []);

  const login = async (email, password, rememberMe = false) => {
    setAuthNotice(null);
    const res = await api.login(email, password, rememberMe);
    if (res && res.authenticated) {
      setUser(res.user);
      if (res.token) {
        setToken(res.token);
      }
      return res;
    }
    throw new Error(res.message || 'Login failed.');
  };

  const register = async (formData) => {
    setAuthNotice(null);
    const res = await api.register(formData);
    if (res && res.authenticated) {
      setUser(res.user);
      if (res.token) {
        setToken(res.token);
      }
      return res;
    }
    throw new Error(res.message || 'Registration failed.');
  };

  const logout = async () => {
    try {
      await api.logout();
    } catch (e) {
      console.warn('Logout API failed or offline:', e);
    } finally {
      setUser(null);
      setToken(null);
      setAuthNotice(null);
      setAuthView('login');
    }
  };

  const forgotPassword = async (email) => {
    setAuthNotice(null);
    const res = await api.forgotPassword(email);
    if (res && res.reset_token) {
      setResetToken(res.reset_token);
    }
    return res;
  };

  const resetPassword = async (tokenVal, newPassword, confirmPassword) => {
    setAuthNotice(null);
    const res = await api.resetPassword({
      token: tokenVal || resetToken,
      new_password: newPassword,
      confirm_password: confirmPassword
    });
    setAuthNotice('Your password has been successfully updated. Please sign in with your new password.');
    setAuthView('login');
    return res;
  };

  const refreshUser = async () => {
    try {
      const res = await api.getMe();
      if (res && res.user) {
        setUser(res.user);
      }
    } catch (e) {
      console.error('Failed to refresh user profile:', e);
    }
  };

  const value = {
    user,
    token,
    isAuthenticated: !!user,
    loading,
    authView,
    setAuthView,
    authNotice,
    setAuthNotice,
    resetToken,
    setResetToken,
    login,
    register,
    logout,
    forgotPassword,
    resetPassword,
    refreshUser
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
