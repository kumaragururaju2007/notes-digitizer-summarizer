import React, { useState, useEffect } from 'react';
import { ThemeProvider } from './context/ThemeContext';
import { AuthProvider, useAuth } from './context/AuthContext';
import AuthLayout from './pages/Auth/AuthLayout';

import Sidebar from './components/Sidebar';
import TopHeader from './components/TopHeader';

import Dashboard from './pages/Dashboard';
import MultiPageScanner from './pages/MultiPageScanner';
import AudioRecorderPage from './pages/AudioRecorderPage';
import OcrWorkspace from './pages/OcrWorkspace';
import SummaryWorkspace from './pages/SummaryWorkspace';
import FlashcardsPage from './pages/FlashcardsPage';
import AdaptiveQuiz from './pages/AdaptiveQuiz';
import AiTutor from './pages/AiTutor';
import VoiceReader from './pages/VoiceReader';
import DigitalNotes from './pages/DigitalNotes';
import MyNotes from './pages/MyNotes';
import MyVocabulary from './pages/MyVocabulary';
import Analytics from './pages/Analytics';
import RevisionEngine from './pages/RevisionEngine';
import HistoryPage from './pages/HistoryPage';
import SettingsPage from './pages/SettingsPage';
import OnboardingModal from './pages/OnboardingModal';
import WordMeaningPopover from './components/WordMeaningPopover';

import { api } from './services/api';
import './styles/index.css';

function MainAppContent() {
  const { isAuthenticated, loading } = useAuth();
  const [activeTab, setActiveTab] = useState('dashboard');
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
  const [selectedNote, setSelectedNote] = useState(null);
  const [showOnboarding, setShowOnboarding] = useState(false);

  useEffect(() => {
    if (isAuthenticated) {
      // Check first time onboarding
      const seen = localStorage.getItem('notewise_onboarding');
      if (!seen) {
        setShowOnboarding(true);
      }

      // Load initial note
      async function loadInitialNote() {
        try {
          const notes = await api.getNotes();
          if (notes && notes.length > 0) {
            setSelectedNote(notes[0]);
          }
        } catch (err) {
          console.error('Failed to load initial note', err);
        }
      }
      loadInitialNote();
    }
  }, [isAuthenticated]);

  if (loading) {
    return (
      <div style={{
        height: '100vh',
        width: '100vw',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: '#080B14',
        color: '#FFFFFF',
        gap: '1rem',
        fontFamily: 'system-ui, -apple-system, sans-serif'
      }}>
        <div className="spinner-dot" style={{ width: '28px', height: '28px', borderWidth: '3px', borderColor: 'rgba(99,102,241,0.3)', borderTopColor: '#6366F1' }} />
        <p style={{ fontSize: '0.95rem', fontWeight: 600, letterSpacing: '0.02em', opacity: 0.85 }}>
          Initializing NoteWise AI Portal...
        </p>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <AuthLayout />;
  }

  const getPageTitle = () => {
    switch (activeTab) {
      case 'dashboard': return 'Personal Dashboard';
      case 'scanner': return 'Multi-Page Note Scanner';
      case 'audio-recorder': return 'Voice Studio & Speech Transcriber';
      case 'ocr-workspace': return 'OCR Review & Clean Notes Workspace';
      case 'summary': return 'AI Summary & Key Takeaways';
      case 'flashcards': return 'Spaced Repetition Flashcards';
      case 'quiz': return 'Adaptive Knowledge Quiz Engine';
      case 'tutor': return 'Ask My Notes AI Tutor';
      case 'voice': return 'Smart Voice Reader';
      case 'digital-notes': return 'Digital Notes Workspace';
      case 'my-notes': return 'My Digital Knowledge Library';
      case 'my-vocabulary': return 'My Personal Vocabulary';
      case 'analytics': return 'Learning Analytics';
      case 'revision': return 'Today\'s Revision Queue';
      case 'history': return 'Processing History';
      case 'settings': return 'Platform Settings';
      default: return 'Dashboard';
    }
  };

  const renderContent = () => {
    switch (activeTab) {
      case 'dashboard':
        return <Dashboard setActiveTab={setActiveTab} setSelectedNote={setSelectedNote} />;
      case 'scanner':
        return <MultiPageScanner setActiveTab={setActiveTab} setSelectedNote={setSelectedNote} />;
      case 'audio-recorder':
        return <AudioRecorderPage setActiveTab={setActiveTab} setSelectedNote={setSelectedNote} />;
      case 'ocr-workspace':
        return <OcrWorkspace selectedNote={selectedNote} setActiveTab={setActiveTab} />;
      case 'summary':
        return <SummaryWorkspace selectedNote={selectedNote} setActiveTab={setActiveTab} />;
      case 'flashcards':
        return <FlashcardsPage selectedNote={selectedNote} />;
      case 'quiz':
        return <AdaptiveQuiz selectedNote={selectedNote} setActiveTab={setActiveTab} />;
      case 'tutor':
        return <AiTutor selectedNote={selectedNote} setActiveTab={setActiveTab} />;
      case 'voice':
        return <VoiceReader selectedNote={selectedNote} />;
      case 'digital-notes':
        return <DigitalNotes selectedNote={selectedNote} setActiveTab={setActiveTab} />;
      case 'my-notes':
        return <MyNotes setActiveTab={setActiveTab} setSelectedNote={setSelectedNote} />;
      case 'my-vocabulary':
        return <MyVocabulary setActiveTab={setActiveTab} />;
      case 'analytics':
        return <Analytics />;
      case 'revision':
        return <RevisionEngine setActiveTab={setActiveTab} />;
      case 'history':
        return <HistoryPage setActiveTab={setActiveTab} />;
      case 'settings':
        return <SettingsPage />;
      default:
        return <Dashboard setActiveTab={setActiveTab} setSelectedNote={setSelectedNote} />;
    }
  };

  return (
    <WordMeaningPopover activeNote={selectedNote} setActiveTab={setActiveTab}>
      <div className="app-layout">
        <Sidebar
          activeTab={activeTab}
          setActiveTab={setActiveTab}
          isCollapsed={isSidebarCollapsed}
          setIsCollapsed={setIsSidebarCollapsed}
        />

        <div className="main-content">
          <TopHeader
            activeTab={activeTab}
            setActiveTab={setActiveTab}
            pageTitle={getPageTitle()}
          />

          <main className="page-container">
            {renderContent()}
          </main>
        </div>

        <OnboardingModal
          isOpen={showOnboarding}
          onClose={() => setShowOnboarding(false)}
          onComplete={() => localStorage.setItem('notewise_onboarding', 'true')}
        />
      </div>
    </WordMeaningPopover>
  );
}

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <MainAppContent />
      </AuthProvider>
    </ThemeProvider>
  );
}
