import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { Mail, Lock, Eye, EyeOff, LogIn, AlertCircle, CheckCircle } from 'lucide-react';

export default function LoginPage() {
  const { login, setAuthView, authNotice, setAuthNotice } = useAuth();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [rememberMe, setRememberMe] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErrorMessage('');
    setAuthNotice(null);

    if (!email.trim()) {
      setErrorMessage('Please enter a valid email address.');
      return;
    }
    if (!password) {
      setErrorMessage('Please enter your password.');
      return;
    }

    setIsLoading(true);
    try {
      await login(email, password, rememberMe);
    } catch (err) {
      setErrorMessage(err.message || 'Invalid email or password.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="auth-form-content">
      <div className="auth-header-text">
        <h2 className="auth-title">Welcome back</h2>
        <p className="auth-subtitle">Continue your learning journey.</p>
      </div>

      {/* Global Notice (e.g. Session Expired or Password Reset Success) */}
      {authNotice && (
        <div className="auth-alert alert-info">
          <CheckCircle className="w-5 h-5 flex-shrink-0" />
          <span>{authNotice}</span>
        </div>
      )}

      {/* Error Banner */}
      {errorMessage && (
        <div className="auth-alert alert-error">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="auth-form-fields" noValidate>
        {/* Email Field */}
        <div className="form-group">
          <label htmlFor="login-email">Email Address</label>
          <div className="input-with-icon">
            <Mail className="input-icon" />
            <input
              id="login-email"
              type="email"
              placeholder="student@notewise.ai"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              disabled={isLoading}
              required
              autoComplete="email"
            />
          </div>
        </div>

        {/* Password Field */}
        <div className="form-group">
          <div className="label-row">
            <label htmlFor="login-password">Password</label>
            <button
              type="button"
              className="text-link"
              onClick={() => setAuthView('forgot-password')}
              tabIndex={0}
            >
              Forgot password?
            </button>
          </div>
          <div className="input-with-icon">
            <Lock className="input-icon" />
            <input
              id="login-password"
              type={showPassword ? 'text' : 'password'}
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={isLoading}
              required
              autoComplete="current-password"
            />
            <button
              type="button"
              className="toggle-password-btn"
              onClick={() => setShowPassword(!showPassword)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              title={showPassword ? "Hide password" : "Show password"}
            >
              {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
            </button>
          </div>
        </div>

        {/* Remember Me */}
        <div className="form-row-remember">
          <label className="checkbox-container">
            <input
              type="checkbox"
              checked={rememberMe}
              onChange={(e) => setRememberMe(e.target.checked)}
              disabled={isLoading}
            />
            <span className="checkbox-custom" />
            <span className="checkbox-label">Remember me for 30 days</span>
          </label>
        </div>

        {/* Submit Button */}
        <button
          type="submit"
          className="auth-primary-btn"
          disabled={isLoading}
        >
          {isLoading ? (
            <span className="btn-loading-spinner">
              <span className="spinner-dot" />
              Signing in...
            </span>
          ) : (
            <>
              <LogIn className="w-4 h-4 mr-2" />
              Sign In
            </>
          )}
        </button>
      </form>

      {/* Divider */}
      <div className="auth-divider">
        <span>OR</span>
      </div>

      {/* Google OAuth Button */}
      <button
        type="button"
        className="auth-google-btn"
        onClick={() => setErrorMessage('Google Sign-In is unavailable in development mode. Please sign in with email.')}
        title="Google OAuth Integration (Dev Mode)"
      >
        <svg className="google-icon" viewBox="0 0 24 24" width="18" height="18">
          <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
          <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
          <path fill="#FBBC05" d="M5.84 14.1c-.22-.66-.35-1.36-.35-2.1s.13-1.44.35-2.1V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.62z"/>
          <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"/>
        </svg>
        <span>Continue with Google (Dev Mode)</span>
      </button>

      {/* Footer Switch */}
      <div className="auth-footer-text">
        <span>Don't have an account? </span>
        <button
          type="button"
          className="text-link-primary"
          onClick={() => {
            setAuthNotice(null);
            setAuthView('register');
          }}
        >
          Create account
        </button>
      </div>
    </div>
  );
}
