import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { Lock, Eye, EyeOff, KeyRound, CheckCircle2, AlertCircle, Check, X } from 'lucide-react';

export default function ResetPasswordPage() {
  const { resetPassword, resetToken, setAuthView } = useAuth();

  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [tokenInput, setTokenInput] = useState(resetToken || '');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  // Requirement checks
  const reqLength = newPassword.length >= 8;
  const reqUpper = /[A-Z]/.test(newPassword);
  const reqLower = /[a-z]/.test(newPassword);
  const reqNumber = /[0-9]/.test(newPassword);

  const calculateStrength = () => {
    let score = 0;
    if (reqLength) score += 1;
    if (reqUpper && reqLower) score += 1;
    if (reqNumber && newPassword.length >= 10) score += 1;
    return score;
  };

  const strengthScore = calculateStrength();
  const strengthLabel = strengthScore === 3 ? 'Strong' : strengthScore === 2 ? 'Medium' : newPassword ? 'Weak' : '';

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErrorMessage('');

    if (!tokenInput.trim()) {
      setErrorMessage('Reset token is required. Please request a new password reset link.');
      return;
    }
    if (!reqLength || !reqUpper || !reqLower || !reqNumber) {
      setErrorMessage('Please make sure your new password meets all requirements.');
      return;
    }
    if (newPassword !== confirmPassword) {
      setErrorMessage('New password and confirm password do not match.');
      return;
    }

    setIsLoading(true);
    try {
      await resetPassword(tokenInput.trim(), newPassword, confirmPassword);
      setIsSuccess(true);
    } catch (err) {
      setErrorMessage(err.message || 'Failed to reset password. Token may have expired.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="auth-form-content">
      <div className="auth-header-text">
        <h2 className="auth-title">Reset your password</h2>
        <p className="auth-subtitle">Create a new secure password for your NoteWise AI account.</p>
      </div>

      {errorMessage && (
        <div className="auth-alert alert-error">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      {isSuccess ? (
        <div className="reset-success-box">
          <div className="success-icon-badge">
            <CheckCircle2 className="w-10 h-10 text-emerald" />
          </div>
          <h3 className="success-title">Password updated</h3>
          <p className="success-desc">
            Your password has been successfully updated. You can now sign in with your new password.
          </p>

          <button
            type="button"
            className="auth-primary-btn w-full mt-4"
            onClick={() => setAuthView('login')}
          >
            Continue to Login
          </button>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="auth-form-fields" noValidate>
          {/* Token input (auto-populated if generated) */}
          {!resetToken && (
            <div className="form-group">
              <label htmlFor="reset-token">Reset Token *</label>
              <div className="input-with-icon">
                <KeyRound className="input-icon" />
                <input
                  id="reset-token"
                  type="text"
                  placeholder="Paste reset token here"
                  value={tokenInput}
                  onChange={(e) => setTokenInput(e.target.value)}
                  disabled={isLoading}
                  required
                />
              </div>
            </div>
          )}

          {/* New Password */}
          <div className="form-group">
            <label htmlFor="reset-new-password">New Password *</label>
            <div className="input-with-icon">
              <Lock className="input-icon" />
              <input
                id="reset-new-password"
                type={showPassword ? 'text' : 'password'}
                placeholder="••••••••"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                disabled={isLoading}
                required
                autoComplete="new-password"
              />
              <button
                type="button"
                className="toggle-password-btn"
                onClick={() => setShowPassword(!showPassword)}
                aria-label={showPassword ? "Hide password" : "Show password"}
              >
                {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>

            {/* Strength bar */}
            {newPassword && (
              <div className="password-strength-box">
                <div className="strength-bar-track">
                  <div className={`strength-bar-fill score-${strengthScore}`} />
                </div>
                <span className={`strength-text score-${strengthScore}`}>
                  Strength: {strengthLabel}
                </span>
              </div>
            )}

            {/* Requirements list */}
            <div className="password-requirements-grid">
              <div className={`req-item ${reqLength ? 'valid' : ''}`}>
                {reqLength ? <Check className="req-icon" /> : <X className="req-icon" />}
                <span>At least 8 characters</span>
              </div>
              <div className={`req-item ${reqUpper ? 'valid' : ''}`}>
                {reqUpper ? <Check className="req-icon" /> : <X className="req-icon" />}
                <span>One uppercase letter</span>
              </div>
              <div className={`req-item ${reqLower ? 'valid' : ''}`}>
                {reqLower ? <Check className="req-icon" /> : <X className="req-icon" />}
                <span>One lowercase letter</span>
              </div>
              <div className={`req-item ${reqNumber ? 'valid' : ''}`}>
                {reqNumber ? <Check className="req-icon" /> : <X className="req-icon" />}
                <span>One number</span>
              </div>
            </div>
          </div>

          {/* Confirm New Password */}
          <div className="form-group">
            <label htmlFor="reset-confirm-password">Confirm New Password *</label>
            <div className="input-with-icon">
              <Lock className="input-icon" />
              <input
                id="reset-confirm-password"
                type={showConfirmPassword ? 'text' : 'password'}
                placeholder="••••••••"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                disabled={isLoading}
                required
                autoComplete="new-password"
              />
              <button
                type="button"
                className="toggle-password-btn"
                onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                aria-label={showConfirmPassword ? "Hide password" : "Show password"}
              >
                {showConfirmPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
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
                Resetting password...
              </span>
            ) : (
              <>
                <KeyRound className="w-4 h-4 mr-2" />
                Reset Password
              </>
            )}
          </button>
        </form>
      )}
    </div>
  );
}
