import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { User as UserIcon, Mail, Lock, Eye, EyeOff, Building, CreditCard, UserPlus, AlertCircle, Check, X } from 'lucide-react';

export default function RegisterPage() {
  const { register, setAuthView, setAuthNotice } = useAuth();

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [college, setCollege] = useState('');
  const [studentId, setStudentId] = useState('');

  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  // Password Requirement Checks
  const reqLength = password.length >= 8;
  const reqUpper = /[A-Z]/.test(password);
  const reqLower = /[a-z]/.test(password);
  const reqNumber = /[0-9]/.test(password);

  // Compute Password Strength (0 to 3)
  const calculateStrength = () => {
    let score = 0;
    if (reqLength) score += 1;
    if (reqUpper && reqLower) score += 1;
    if (reqNumber && password.length >= 10) score += 1;
    return score;
  };

  const strengthScore = calculateStrength();
  const strengthLabel = strengthScore === 3 ? 'Strong' : strengthScore === 2 ? 'Medium' : password ? 'Weak' : '';

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErrorMessage('');

    if (!name.trim()) {
      setErrorMessage('Please enter your full name.');
      return;
    }
    if (!email.trim()) {
      setErrorMessage('Please enter a valid email address.');
      return;
    }
    if (!reqLength || !reqUpper || !reqLower || !reqNumber) {
      setErrorMessage('Please make sure your password meets all requirements.');
      return;
    }
    if (password !== confirmPassword) {
      setErrorMessage('Passwords do not match.');
      return;
    }

    setIsLoading(true);
    try {
      await register({
        name: name.trim(),
        email: email.trim(),
        password,
        confirm_password: confirmPassword,
        college: college.trim() || undefined,
        student_id: studentId.trim() || undefined
      });
    } catch (err) {
      setErrorMessage(err.message || 'Registration failed. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="auth-form-content">
      <div className="auth-header-text">
        <h2 className="auth-title">Create your NoteWise AI account</h2>
        <p className="auth-subtitle">Join thousands of students studying smarter with AI.</p>
      </div>

      {errorMessage && (
        <div className="auth-alert alert-error">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="auth-form-fields" noValidate>
        {/* Full Name */}
        <div className="form-group">
          <label htmlFor="reg-name">Full Name *</label>
          <div className="input-with-icon">
            <UserIcon className="input-icon" />
            <input
              id="reg-name"
              type="text"
              placeholder="Jane Student"
              value={name}
              onChange={(e) => setName(e.target.value)}
              disabled={isLoading}
              required
              autoComplete="name"
            />
          </div>
        </div>

        {/* Email Address */}
        <div className="form-group">
          <label htmlFor="reg-email">Email Address *</label>
          <div className="input-with-icon">
            <Mail className="input-icon" />
            <input
              id="reg-email"
              type="email"
              placeholder="jane@university.edu"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              disabled={isLoading}
              required
              autoComplete="email"
            />
          </div>
        </div>

        {/* Password */}
        <div className="form-group">
          <label htmlFor="reg-password">Password *</label>
          <div className="input-with-icon">
            <Lock className="input-icon" />
            <input
              id="reg-password"
              type={showPassword ? 'text' : 'password'}
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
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

          {/* Password Strength Indicator */}
          {password && (
            <div className="password-strength-box">
              <div className="strength-bar-track">
                <div className={`strength-bar-fill score-${strengthScore}`} />
              </div>
              <span className={`strength-text score-${strengthScore}`}>
                Strength: {strengthLabel}
              </span>
            </div>
          )}

          {/* Dynamic Requirements Checklist */}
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

        {/* Confirm Password */}
        <div className="form-group">
          <label htmlFor="reg-confirm">Confirm Password *</label>
          <div className="input-with-icon">
            <Lock className="input-icon" />
            <input
              id="reg-confirm"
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

        {/* Optional College & Student ID */}
        <div className="form-row-2col">
          <div className="form-group">
            <label htmlFor="reg-college">College / Institution (Optional)</label>
            <div className="input-with-icon">
              <Building className="input-icon" />
              <input
                id="reg-college"
                type="text"
                placeholder="e.g. Stanford University"
                value={college}
                onChange={(e) => setCollege(e.target.value)}
                disabled={isLoading}
              />
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="reg-student-id">Student ID (Optional)</label>
            <div className="input-with-icon">
              <CreditCard className="input-icon" />
              <input
                id="reg-student-id"
                type="text"
                placeholder="e.g. STU-98765"
                value={studentId}
                onChange={(e) => setStudentId(e.target.value)}
                disabled={isLoading}
              />
            </div>
          </div>
        </div>

        {/* Submit Button */}
        <button
          type="submit"
          className="auth-primary-btn mt-2"
          disabled={isLoading}
        >
          {isLoading ? (
            <span className="btn-loading-spinner">
              <span className="spinner-dot" />
              Creating account...
            </span>
          ) : (
            <>
              <UserPlus className="w-4 h-4 mr-2" />
              Create Account
            </>
          )}
        </button>
      </form>

      {/* Footer Switch */}
      <div className="auth-footer-text">
        <span>Already have an account? </span>
        <button
          type="button"
          className="text-link-primary"
          onClick={() => {
            setAuthNotice(null);
            setAuthView('login');
          }}
        >
          Sign in
        </button>
      </div>
    </div>
  );
}
