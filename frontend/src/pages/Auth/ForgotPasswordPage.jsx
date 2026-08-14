import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { Mail, Send, ArrowLeft, CheckCircle2, AlertCircle } from 'lucide-react';

export default function ForgotPasswordPage() {
  const { forgotPassword, setAuthView, resetToken } = useAuth();

  const [email, setEmail] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isSent, setIsSent] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErrorMessage('');

    if (!email.trim()) {
      setErrorMessage('Please enter a valid email address.');
      return;
    }

    setIsLoading(true);
    try {
      await forgotPassword(email.trim());
      setIsSent(true);
    } catch (err) {
      setErrorMessage(err.message || 'Failed to request password reset. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="auth-form-content">
      <div className="auth-header-text">
        <h2 className="auth-title">Forgot your password?</h2>
        <p className="auth-subtitle">
          Enter your registered email address and we'll send you instructions to reset your password.
        </p>
      </div>

      {errorMessage && (
        <div className="auth-alert alert-error">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      {isSent ? (
        <div className="reset-success-box">
          <div className="success-icon-badge">
            <CheckCircle2 className="w-10 h-10 text-emerald" />
          </div>
          <h3 className="success-title">Check your email</h3>
          <p className="success-desc">
            If an account with <strong>{email}</strong> exists, password reset instructions have been dispatched.
          </p>

          {/* Dev helper for smooth demo workflow */}
          {resetToken && (
            <div className="dev-token-notice">
              <span className="dev-tag">Demo / Testing Mode</span>
              <p>Reset Token generated successfully. Click below to reset password directly:</p>
              <button
                type="button"
                className="auth-secondary-btn mt-2"
                onClick={() => setAuthView('reset-password')}
              >
                Proceed to Reset Password Form ➔
              </button>
            </div>
          )}

          <button
            type="button"
            className="auth-secondary-btn w-full mt-4"
            onClick={() => setAuthView('login')}
          >
            <ArrowLeft className="w-4 h-4 mr-2" />
            Return to Login
          </button>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="auth-form-fields" noValidate>
          <div className="form-group">
            <label htmlFor="forgot-email">Registered Email Address</label>
            <div className="input-with-icon">
              <Mail className="input-icon" />
              <input
                id="forgot-email"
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

          <button
            type="submit"
            className="auth-primary-btn"
            disabled={isLoading}
          >
            {isLoading ? (
              <span className="btn-loading-spinner">
                <span className="spinner-dot" />
                Sending reset link...
              </span>
            ) : (
              <>
                <Send className="w-4 h-4 mr-2" />
                Send Reset Link
              </>
            )}
          </button>

          <div className="auth-footer-text mt-4">
            <button
              type="button"
              className="text-link-primary flex items-center justify-center"
              onClick={() => setAuthView('login')}
            >
              <ArrowLeft className="w-4 h-4 mr-1 inline" />
              Back to Login
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
