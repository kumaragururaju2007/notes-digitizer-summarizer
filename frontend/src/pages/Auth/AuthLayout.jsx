import React from 'react';
import { useAuth } from '../../context/AuthContext';
import { useTheme } from '../../context/ThemeContext';
import { Sparkles, BookOpen, Cpu, BrainCircuit, CheckCircle2, Sun, Moon } from 'lucide-react';
import LoginPage from './LoginPage';
import RegisterPage from './RegisterPage';
import ForgotPasswordPage from './ForgotPasswordPage';
import ResetPasswordPage from './ResetPasswordPage';

export default function AuthLayout() {
  const { authView, setAuthView } = useAuth();
  const { theme, toggleTheme } = useTheme();

  return (
    <div className={`auth-page-container ${theme === 'dark' ? 'dark-theme' : 'light-theme'}`}>
      {/* Background Ambient Glow */}
      <div className="auth-ambient-glow glow-1" />
      <div className="auth-ambient-glow glow-2" />

      {/* Theme Toggle Button */}
      <button 
        className="auth-theme-toggle"
        onClick={toggleTheme}
        title={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} Mode`}
        aria-label="Toggle Theme"
      >
        {theme === 'dark' ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
      </button>

      <div className="auth-split-wrapper">
        {/* LEFT COLUMN: Visual Brand & Feature Showcase */}
        <div className="auth-brand-column">
          <div className="auth-brand-header">
            <div className="auth-logo-badge">
              <Sparkles className="w-6 h-6 logo-sparkle" />
              <span className="auth-brand-name">NoteWise AI</span>
              <span className="auth-brand-tag">v2.4 Pro</span>
            </div>
            <h1 className="auth-hero-title">
              Learn smarter.<br />
              <span className="gradient-text">Remember better.</span>
            </h1>
            <p className="auth-hero-description">
              Turn your multi-page handwritten notes into intelligent digital learning materials with AI summaries, spaced-repetition flashcards, adaptive quizzes, and grounded AI tutoring.
            </p>
          </div>

          {/* Subtitle Learning Pipeline Animation */}
          <div className="auth-pipeline-card">
            <div className="pipeline-title">
              <Cpu className="w-4 h-4 text-accent" />
              <span>Intelligent Learning Pipeline</span>
            </div>

            <div className="pipeline-flow">
              <div className="pipeline-step">
                <div className="step-icon step-notes"><BookOpen className="w-4 h-4" /></div>
                <span className="step-label">Notes</span>
              </div>
              <div className="pipeline-arrow">➔</div>

              <div className="pipeline-step">
                <div className="step-icon step-ocr"><Cpu className="w-4 h-4" /></div>
                <span className="step-label">OCR</span>
              </div>
              <div className="pipeline-arrow">➔</div>

              <div className="pipeline-step">
                <div className="step-icon step-ai"><BrainCircuit className="w-4 h-4" /></div>
                <span className="step-label">AI</span>
              </div>
              <div className="pipeline-arrow">➔</div>

              <div className="pipeline-step">
                <div className="step-icon step-learn"><CheckCircle2 className="w-4 h-4" /></div>
                <span className="step-label">Learning</span>
              </div>
            </div>
          </div>

          {/* Feature Highlights Grid */}
          <div className="auth-features-grid">
            <div className="feature-pill">
              <span className="feature-dot dot-blue" />
              <span>PyTesseract & Vision OCR</span>
            </div>
            <div className="feature-pill">
              <span className="feature-dot dot-purple" />
              <span>SuperMemo SM-2 Flashcards</span>
            </div>
            <div className="feature-pill">
              <span className="feature-dot dot-green" />
              <span>"Ask My Notes" RAG Tutor</span>
            </div>
            <div className="feature-pill">
              <span className="feature-dot dot-amber" />
              <span>Adaptive Quiz Scaling</span>
            </div>
          </div>
        </div>

        {/* RIGHT COLUMN: Authentication Form Card */}
        <div className="auth-form-column">
          <div className="auth-card-container">
            {authView === 'login' && <LoginPage />}
            {authView === 'register' && <RegisterPage />}
            {authView === 'forgot-password' && <ForgotPasswordPage />}
            {authView === 'reset-password' && <ResetPasswordPage />}
          </div>
        </div>
      </div>
    </div>
  );
}
