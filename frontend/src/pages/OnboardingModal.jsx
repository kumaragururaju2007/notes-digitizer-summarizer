import React, { useState } from 'react';
import { Sparkles, ScanLine, BrainCircuit, ArrowRight, Check, X } from 'lucide-react';

export default function OnboardingModal({ isOpen, onClose, onComplete }) {
  const [step, setStep] = useState(1);
  const [selectedSubjects, setSelectedSubjects] = useState(['DBMS', 'Python']);

  if (!isOpen) return null;

  const toggleSubject = (sub) => {
    setSelectedSubjects(prev =>
      prev.includes(sub) ? prev.filter(s => s !== sub) : [...prev, sub]
    );
  };

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      backgroundColor: 'rgba(0,0,0,0.7)',
      backdropFilter: 'blur(4px)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 1000
    }}>
      <div className="card" style={{ width: '540px', padding: '32px', position: 'relative', background: 'var(--bg-card)' }}>
        <button onClick={onClose} style={{ position: 'absolute', top: '16px', right: '16px', background: 'transparent', border: 'none', color: 'var(--text-muted)' }}>
          <X size={20} />
        </button>

        {/* Step 1: Choose Subjects */}
        {step === 1 && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
            <span className="badge badge-primary">Step 1 of 3</span>
            <h2 style={{ fontSize: '22px', fontWeight: 800 }}>Welcome to NoteWise AI 👋</h2>
            <p style={{ fontSize: '14px', color: 'var(--text-muted)' }}>
              Select your academic subjects of interest to customize your personalized AI revision system:
            </p>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
              {['DBMS', 'Python', 'Computer Networks', 'Mathematics', 'Physics', 'Operating Systems'].map(sub => {
                const isSel = selectedSubjects.includes(sub);
                return (
                  <button
                    key={sub}
                    onClick={() => toggleSubject(sub)}
                    style={{
                      padding: '12px',
                      borderRadius: 'var(--radius-md)',
                      backgroundColor: isSel ? 'var(--primary-light)' : 'var(--bg-secondary)',
                      border: isSel ? '2px solid var(--primary)' : '1px solid var(--border-color)',
                      color: isSel ? 'var(--primary)' : 'var(--text-main)',
                      fontWeight: isSel ? 600 : 400,
                      textAlign: 'left',
                      fontSize: '14px',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between'
                    }}
                  >
                    <span>{sub}</span>
                    {isSel && <Check size={16} />}
                  </button>
                );
              })}
            </div>

            <button onClick={() => setStep(2)} className="btn btn-primary" style={{ padding: '12px' }}>
              Next Step <ArrowRight size={16} />
            </button>
          </div>
        )}

        {/* Step 2: Workflow Tour */}
        {step === 2 && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
            <span className="badge badge-primary">Step 2 of 3</span>
            <h2 style={{ fontSize: '22px', fontWeight: 800 }}>How NoteWise AI Works 🚀</h2>
            
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div style={{ display: 'flex', gap: '12px', padding: '12px', borderRadius: '8px', backgroundColor: 'var(--bg-secondary)' }}>
                <ScanLine size={24} color="var(--primary)" />
                <div>
                  <h4 style={{ fontSize: '14px', fontWeight: 700 }}>1. Multi-Page Scanning & OpenCV</h4>
                  <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Auto-enhance contrast, noise reduction, deskewing & OCR.</p>
                </div>
              </div>

              <div style={{ display: 'flex', gap: '12px', padding: '12px', borderRadius: '8px', backgroundColor: 'var(--bg-secondary)' }}>
                <Sparkles size={24} color="var(--secondary)" />
                <div>
                  <h4 style={{ fontSize: '14px', fontWeight: 700 }}>2. AI Summaries & Flashcards</h4>
                  <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Generates key points, SRS flashcards & question banks.</p>
                </div>
              </div>

              <div style={{ display: 'flex', gap: '12px', padding: '12px', borderRadius: '8px', backgroundColor: 'var(--bg-secondary)' }}>
                <BrainCircuit size={24} color="var(--accent-amber)" />
                <div>
                  <h4 style={{ fontSize: '14px', fontWeight: 700 }}>3. Adaptive Quiz & AI Tutor</h4>
                  <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Adaptive testing and grounded context chat tutor.</p>
                </div>
              </div>
            </div>

            <button onClick={() => setStep(3)} className="btn btn-primary" style={{ padding: '12px' }}>
              Next Step <ArrowRight size={16} />
            </button>
          </div>
        )}

        {/* Step 3: Get Started */}
        {step === 3 && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '20px', textAlign: 'center' }}>
            <Sparkles size={48} color="var(--primary)" style={{ margin: '0 auto' }} />
            <h2 style={{ fontSize: '24px', fontWeight: 800 }}>You are all set! 🎉</h2>
            <p style={{ fontSize: '14px', color: 'var(--text-muted)' }}>
              Explore the demo academic notes or upload your own handwritten notes to experience the full AI learning workspace.
            </p>
            <button
              onClick={() => {
                onComplete();
                onClose();
              }}
              className="btn btn-primary"
              style={{ padding: '14px', fontSize: '15px' }}
            >
              Start Digitize Your Notes
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
