import React, { useState, useEffect } from 'react';
import { BrainCircuit, Clock, Award, CheckCircle2, XCircle, ArrowRight, Target, RotateCcw, Sparkles } from 'lucide-react';
import { api } from '../services/api';
import confetti from 'canvas-confetti';

export default function AdaptiveQuiz({ selectedNote, setActiveTab }) {
  const [quizState, setQuizState] = useState('config'); // config, testing, completed
  const [questionCount, setQuestionCount] = useState(5);
  
  const [session, setSession] = useState(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selectedOption, setSelectedOption] = useState('');
  const [feedback, setFeedback] = useState(null);
  const [timer, setTimer] = useState(0);
  const [summaryData, setSummaryData] = useState(null);
  
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  // 13. FRONTEND RESET: Reset all quiz state whenever a new scan is selected/completed
  useEffect(() => {
    setQuizState('config');
    setSession(null);
    setCurrentIndex(0);
    setSelectedOption('');
    setFeedback(null);
    setTimer(0);
    setSummaryData(null);
    setErrorMsg('');
  }, [selectedNote?.id]);

  useEffect(() => {
    let interval;
    if (quizState === 'testing') {
      interval = setInterval(() => setTimer(prev => prev + 1), 1000);
    }
    return () => clearInterval(interval);
  }, [quizState]);

  const startQuiz = async () => {
    if (loading) return;
    
    // 8. SOURCE VALIDATION: Must have active scan_id
    if (!selectedNote || !selectedNote.id) {
      setErrorMsg("Current scan is unavailable. Please scan the document again.");
      return;
    }

    setLoading(true);
    setErrorMsg('');
    try {
      // 7. PASS CURRENT SCAN ID
      const res = await api.startQuiz({
        scan_id: selectedNote.id,
        note_id: selectedNote.id,
        question_count: questionCount
      });

      // 19. FINAL VALIDATION: Ensure all questions belong to current_scan_id
      if (res.questions && res.questions.length > 0) {
        const mismatch = res.questions.find(q => q.scan_id && q.scan_id !== selectedNote.id);
        if (mismatch) {
          throw new Error("Source document mismatch detected. Please scan the page again.");
        }
      }

      setSession(res);
      setCurrentIndex(0);
      setTimer(0);
      setFeedback(null);
      setQuizState('testing');
    } catch (err) {
      console.error(err);
      setErrorMsg(err.message || 'Current scan is unavailable. Please scan the document again.');
    } finally {
      setLoading(false);
    }
  };

  const handleAnswer = async () => {
    if (!selectedOption || !session || submitting) return;
    const currentQ = session.questions[currentIndex];
    setSubmitting(true);
    setErrorMsg('');

    try {
      const res = await api.submitQuizAnswer({
        quiz_session_id: session.quiz_session_id || session.session_id,
        question_id: currentQ.id,
        user_answer: selectedOption,
        time_taken_seconds: 10
      });

      setFeedback(res);

      if (res.is_correct) {
        confetti({ particleCount: 25, spread: 50 });
      }
    } catch (err) {
      setErrorMsg(err.message || 'Failed to submit answer.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleNext = async () => {
    setSelectedOption('');
    setFeedback(null);

    if (currentIndex < session.questions.length - 1) {
      setCurrentIndex(prev => prev + 1);
    } else {
      try {
        const finalRes = await api.completeQuiz(session.quiz_session_id || session.session_id);
        setSummaryData(finalRes);
        setQuizState('completed');
        confetti({ particleCount: 80, spread: 80 });
      } catch (err) {
        alert(err.message);
      }
    }
  };

  const currentQ = session?.questions[currentIndex];

  return (
    <div style={{ maxWidth: '800px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Quiz Config State */}
      {quizState === 'config' && (
        <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '20px', padding: '32px' }}>
          <div>
            <span className="badge badge-primary" style={{ marginBottom: '8px' }}>AI Adaptive Engine</span>
            <h2 style={{ fontSize: '26px', fontWeight: 800 }}>Adaptive Knowledge Quiz</h2>
            <p style={{ fontSize: '14px', color: 'var(--text-muted)' }}>
              {selectedNote ? (
                <>Source Document: <strong>{selectedNote.title}</strong> (Current Scan ID: <code style={{ fontSize: '12px' }}>{selectedNote.id.slice(0, 8)}...</code>)</>
              ) : (
                <>Questions are generated exclusively from your <strong>CURRENT SCAN</strong>. Previous scans and old documents are completely ignored.</>
              )}
            </p>
          </div>

          {errorMsg && (
            <div style={{ backgroundColor: 'rgba(239, 68, 68, 0.1)', border: '1px solid var(--accent-rose)', color: 'var(--accent-rose)', padding: '12px 16px', borderRadius: '8px', fontSize: '14px' }}>
              ⚠️ {errorMsg}
            </div>
          )}

          {!selectedNote && (
            <div style={{ backgroundColor: 'rgba(245, 158, 11, 0.1)', border: '1px solid rgba(245, 158, 11, 0.3)', padding: '16px', borderRadius: 'var(--radius-md)', color: 'var(--text-main)', fontSize: '14px' }}>
              ℹ️ <strong>No document scanned yet.</strong> Please scan or upload a document/photo/PDF first to start an Adaptive Quiz.
            </div>
          )}

          {selectedNote && (
            <div style={{ maxWidth: '280px' }}>
              <label style={{ fontSize: '13px', fontWeight: 600, display: 'block', marginBottom: '6px' }}>Number of Questions</label>
              <select
                value={questionCount}
                onChange={(e) => setQuestionCount(Number(e.target.value))}
                style={{ width: '100%', padding: '10px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)', backgroundColor: 'var(--bg-secondary)', color: 'var(--text-main)' }}
              >
                <option value={5}>5 Questions</option>
                <option value={10}>10 Questions</option>
              </select>
            </div>
          )}

          <button onClick={startQuiz} disabled={loading || !selectedNote} className="btn btn-primary" style={{ padding: '14px', fontSize: '16px', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px' }}>
            {loading ? (
              <>
                <div className="animate-spin" style={{ width: '18px', height: '18px', border: '2px solid white', borderTopColor: 'transparent', borderRadius: '50%' }} />
                Generating questions for current scan...
              </>
            ) : (
              <>
                <Sparkles size={18} /> Start Adaptive Quiz
              </>
            )}
          </button>
        </div>
      )}

      {/* Quiz Testing State */}
      {quizState === 'testing' && currentQ && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Progress Header */}
          <div className="card" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '16px 24px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
              <span className="badge badge-primary">{currentQ.topic}</span>
              <span className="badge badge-secondary">Difficulty: {currentQ.difficulty}</span>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '16px', fontSize: '14px', fontWeight: 600 }}>
              <span style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--text-muted)' }}>
                <Clock size={16} /> {timer}s
              </span>
              <span>Question {currentIndex + 1} of {session.questions.length}</span>
            </div>
          </div>

          {/* Question Card */}
          <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '20px', padding: '32px' }}>
            <h3 style={{ fontSize: '20px', fontWeight: 700 }}>{currentQ.question_text}</h3>

            {/* Options */}
            {currentQ.options && currentQ.options.length > 0 && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {currentQ.options.map((opt, idx) => (
                  <button
                    key={idx}
                    onClick={() => !feedback && setSelectedOption(opt)}
                    style={{
                      width: '100%',
                      padding: '14px 18px',
                      borderRadius: 'var(--radius-md)',
                      backgroundColor: selectedOption === opt ? 'var(--primary-light)' : 'var(--bg-secondary)',
                      border: selectedOption === opt ? '2px solid var(--primary)' : '1px solid var(--border-color)',
                      color: selectedOption === opt ? 'var(--primary)' : 'var(--text-main)',
                      fontWeight: selectedOption === opt ? 600 : 400,
                      textAlign: 'left',
                      fontSize: '15px'
                    }}
                  >
                    {opt}
                  </button>
                ))}
              </div>
            )}

            {/* Feedback Reveal */}
            {feedback && (
              <div style={{
                padding: '16px',
                borderRadius: 'var(--radius-md)',
                backgroundColor: feedback.is_correct ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.1)',
                border: feedback.is_correct ? '1px solid var(--accent-emerald)' : '1px solid var(--accent-rose)'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontWeight: 700, marginBottom: '6px', color: feedback.is_correct ? 'var(--accent-emerald)' : 'var(--accent-rose)' }}>
                  {feedback.is_correct ? <CheckCircle2 size={20} /> : <XCircle size={20} />}
                  {feedback.is_correct ? 'Correct Answer!' : 'Incorrect'}
                </div>
                <p style={{ fontSize: '13px', color: 'var(--text-main)' }}>
                  <strong>Correct:</strong> {feedback.correct_answer}
                </p>
                {feedback.explanation && (
                  <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '4px' }}>
                    {feedback.explanation}
                  </p>
                )}
              </div>
            )}

            {/* Controls */}
            {!feedback ? (
              <button
                onClick={handleAnswer}
                disabled={!selectedOption || submitting}
                className="btn btn-primary"
                style={{ width: '100%', padding: '12px' }}
              >
                {submitting ? 'Verifying answer...' : 'Submit Answer'}
              </button>
            ) : (
              <button onClick={handleNext} className="btn btn-secondary" style={{ width: '100%', padding: '12px' }}>
                Next Question <ArrowRight size={16} />
              </button>
            )}
          </div>
        </div>
      )}

      {/* Quiz Completed Summary Breakdown */}
      {quizState === 'completed' && summaryData && (
        <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '24px', padding: '32px', textAlign: 'center' }}>
          <div>
            <Award size={56} color="var(--primary)" style={{ margin: '0 auto 16px' }} />
            <h2 style={{ fontSize: '28px', fontWeight: 800 }}>Quiz Completed!</h2>
            <p style={{ fontSize: '14px', color: 'var(--text-muted)' }}>Here is your performance breakdown</p>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px' }}>
            <div className="card" style={{ background: 'var(--bg-secondary)' }}>
              <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Score</p>
              <h3 style={{ fontSize: '24px', fontWeight: 800, color: 'var(--primary)' }}>
                {summaryData.score} / {summaryData.total_questions}
              </h3>
            </div>

            <div className="card" style={{ background: 'var(--bg-secondary)' }}>
              <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Accuracy</p>
              <h3 style={{ fontSize: '24px', fontWeight: 800, color: 'var(--secondary)' }}>
                {summaryData.accuracy}%
              </h3>
            </div>

            <div className="card" style={{ background: 'var(--bg-secondary)' }}>
              <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Total Time</p>
              <h3 style={{ fontSize: '24px', fontWeight: 800, color: 'var(--accent-amber)' }}>
                {summaryData.time_taken_seconds}s
              </h3>
            </div>
          </div>

          {summaryData.weak_topics && summaryData.weak_topics.length > 0 && (
            <div style={{ padding: '16px', borderRadius: 'var(--radius-md)', backgroundColor: 'rgba(245, 158, 11, 0.1)', border: '1px solid rgba(245, 158, 11, 0.2)', textAlign: 'left' }}>
              <h4 style={{ fontSize: '15px', fontWeight: 700, color: 'var(--accent-amber)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Target size={18} /> Recommended Weak Area Revision
              </h4>
              <p style={{ fontSize: '13px', color: 'var(--text-main)' }}>
                You struggled with: <strong>{summaryData.weak_topics.map(t => t.topic).join(', ')}</strong>.
              </p>
            </div>
          )}

          <div style={{ display: 'flex', gap: '12px', justifyContent: 'center' }}>
            <button onClick={() => setQuizState('config')} className="btn btn-outline">
              <RotateCcw size={16} /> Retake Quiz
            </button>
            <button onClick={() => setActiveTab('dashboard')} className="btn btn-primary">
              Back to Dashboard
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
