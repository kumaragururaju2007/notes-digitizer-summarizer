import React, { useState, useEffect } from 'react';
import { 
  BookMarked, Search, Filter, Layers, BrainCircuit, Volume2, Globe, 
  Trash2, Bot, Sparkles, CheckCircle2, RotateCw, Lightbulb, Zap, ArrowRight, Play
} from 'lucide-react';
import { api } from '../services/api';

export default function MyVocabulary({ setActiveTab }) {
  const [vocabList, setVocabList] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedSubject, setSelectedSubject] = useState('All Subjects');
  const [subjectsList, setSubjectsList] = useState([]);
  const [viewMode, setViewMode] = useState('bank'); // bank, flashcards, quiz
  
  // Revision mode states
  const [quizData, setQuizData] = useState({ flashcards: [], questions: [] });
  const [quizLoading, setQuizLoading] = useState(false);
  const [cardIndex, setCardIndex] = useState(0);
  const [isFlipped, setIsFlipped] = useState(false);
  
  // Quiz state
  const [qIndex, setQIndex] = useState(0);
  const [selectedOption, setSelectedOption] = useState(null);
  const [score, setScore] = useState(0);
  const [quizFinished, setQuizFinished] = useState(false);

  useEffect(() => {
    fetchVocabulary();
  }, [selectedSubject, searchQuery]);

  const fetchVocabulary = async () => {
    setLoading(true);
    try {
      const data = await api.getVocabulary(
        selectedSubject === 'All Subjects' ? '' : selectedSubject,
        '',
        searchQuery
      );
      setVocabList(data || []);

      // Extract unique subjects
      const subjs = Array.from(new Set((data || []).map(item => item.subject))).filter(Boolean);
      setSubjectsList(['All Subjects', ...subjs]);
    } catch (err) {
      console.error('Failed to load vocabulary:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.deleteVocabulary(id);
      setVocabList(prev => prev.filter(item => item.id !== id));
    } catch (err) {
      console.error('Failed to delete vocabulary item:', err);
    }
  };

  const handleSpeech = (text) => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = 0.9;
      window.speechSynthesis.speak(utterance);
    }
  };

  const startRevision = async (mode) => {
    setViewMode(mode);
    setQuizLoading(true);
    setCardIndex(0);
    setIsFlipped(false);
    setQIndex(0);
    setScore(0);
    setQuizFinished(false);
    setSelectedOption(null);

    try {
      const data = await api.getVocabularyQuiz(
        selectedSubject === 'All Subjects' ? '' : selectedSubject
      );
      setQuizData(data);
    } catch (err) {
      console.error('Failed to load vocabulary quiz:', err);
    } finally {
      setQuizLoading(false);
    }
  };

  const handleQuizAnswer = (opt) => {
    if (selectedOption !== null) return;
    setSelectedOption(opt);
    const q = quizData.questions[qIndex];
    if (opt === q.correct_answer) {
      setScore(prev => prev + 1);
    }
  };

  const nextQuestion = () => {
    if (qIndex < quizData.questions.length - 1) {
      setQIndex(prev => prev + 1);
      setSelectedOption(null);
    } else {
      setQuizFinished(true);
    }
  };

  return (
    <div style={{ padding: '24px', maxWidth: '1200px', margin: '0 auto' }} className="animate-fade-in">
      {/* Header Banner */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        gap: '16px',
        marginBottom: '24px'
      }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{
              width: '40px',
              height: '40px',
              borderRadius: '12px',
              background: 'linear-gradient(135deg, var(--primary) 0%, #6366F1 100%)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: '#FFF'
            }}>
              <BookMarked size={22} />
            </div>
            <div>
              <h1 style={{ fontSize: '24px', fontWeight: 800, color: 'var(--text-main)' }}>My Personal Vocabulary</h1>
              <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>
                {vocabList.length} saved academic terms & subject-aware definitions
              </p>
            </div>
          </div>
        </div>

        {/* View mode toggle buttons */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <button
            onClick={() => setViewMode('bank')}
            className={`btn ${viewMode === 'bank' ? 'btn-primary' : 'btn-secondary'}`}
            style={{ fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}
          >
            <BookMarked size={16} /> Saved Terms ({vocabList.length})
          </button>
          <button
            onClick={() => startRevision('flashcards')}
            className={`btn ${viewMode === 'flashcards' ? 'btn-primary' : 'btn-secondary'}`}
            style={{ fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}
          >
            <Layers size={16} /> Vocab Flashcards
          </button>
          <button
            onClick={() => startRevision('quiz')}
            className={`btn ${viewMode === 'quiz' ? 'btn-primary' : 'btn-secondary'}`}
            style={{ fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}
          >
            <BrainCircuit size={16} /> Meaning Quiz
          </button>
        </div>
      </div>

      {/* Mode: Saved Vocabulary List */}
      {viewMode === 'bank' && (
        <>
          {/* Filters Bar */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '12px',
            marginBottom: '20px',
            flexWrap: 'wrap'
          }}>
            <div style={{
              flex: 1,
              minWidth: '240px',
              position: 'relative'
            }}>
              <Search size={16} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
              <input
                type="text"
                placeholder="Search saved vocabulary, meanings, or sentences..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="input-field"
                style={{ paddingLeft: '36px' }}
              />
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Filter size={16} color="var(--text-muted)" />
              <select
                value={selectedSubject}
                onChange={(e) => setSelectedSubject(e.target.value)}
                className="select-input"
              >
                {subjectsList.map(subj => (
                  <option key={subj} value={subj}>{subj}</option>
                ))}
              </select>
            </div>
          </div>

          {/* List Content */}
          {loading ? (
            <div style={{ padding: '60px', textAlign: 'center' }}>
              <div className="animate-spin" style={{
                width: '36px', height: '36px', border: '3px solid var(--primary-light)',
                borderTopColor: 'var(--primary)', borderRadius: '50%', margin: '0 auto 16px'
              }} />
              <p style={{ color: 'var(--text-muted)', fontSize: '14px' }}>Loading saved vocabulary items...</p>
            </div>
          ) : vocabList.length === 0 ? (
            <div className="card" style={{ padding: '48px', textAlign: 'center' }}>
              <BookMarked size={48} color="var(--text-muted)" style={{ margin: '0 auto 16px', opacity: 0.4 }} />
              <h3 style={{ fontSize: '18px', fontWeight: 700, color: 'var(--text-main)', marginBottom: '8px' }}>
                No Saved Vocabulary Yet
              </h3>
              <p style={{ fontSize: '14px', color: 'var(--text-muted)', maxWidth: '440px', margin: '0 auto 20px' }}>
                Highlight or double-click any word inside your Digital Notes, OCR, Summary, Flashcards, or AI Tutor to inspect its meaning and click <strong>"Add to My Vocabulary"</strong>!
              </p>
              <button 
                onClick={() => setActiveTab && setActiveTab('digital-notes')}
                className="btn btn-primary"
              >
                Browse Digital Notes
              </button>
            </div>
          ) : (
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fill, minmax(340px, 1fr))',
              gap: '16px'
            }}>
              {vocabList.map(item => (
                <div key={item.id} className="card" style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <h3 style={{ fontSize: '18px', fontWeight: 800, color: 'var(--primary)' }}>
                        {item.word}
                      </h3>
                      <button
                        onClick={() => handleSpeech(item.word)}
                        style={{
                          background: 'var(--primary-light)',
                          border: 'none',
                          color: 'var(--primary)',
                          borderRadius: '50%',
                          width: '28px',
                          height: '28px',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          cursor: 'pointer'
                        }}
                        title="Pronounce Word"
                      >
                        <Volume2 size={14} />
                      </button>
                    </div>

                    <button
                      onClick={() => handleDelete(item.id)}
                      style={{
                        background: 'transparent',
                        border: 'none',
                        color: 'var(--text-muted)',
                        padding: '6px',
                        borderRadius: '6px',
                        cursor: 'pointer'
                      }}
                      title="Remove from Vocabulary"
                    >
                      <Trash2 size={16} />
                    </button>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                    <span className="badge badge-primary" style={{ fontSize: '10px' }}>{item.subject}</span>
                    <span className="badge badge-secondary" style={{ fontSize: '10px' }}>{item.topic}</span>
                    {item.source_note_title && (
                      <span className="badge badge-success" style={{ fontSize: '10px' }}>Note: {item.source_note_title}</span>
                    )}
                  </div>

                  {/* Definition */}
                  <div style={{ fontSize: '14px', lineHeight: 1.5, color: 'var(--text-main)', fontWeight: 500 }}>
                    {item.meaning}
                  </div>

                  {/* Simple Explanation */}
                  {item.simple_explanation && (
                    <div style={{
                      backgroundColor: 'var(--bg-secondary)',
                      borderRadius: 'var(--radius-md)',
                      padding: '10px 12px',
                      fontSize: '13px',
                      color: 'var(--text-main)'
                    }}>
                      <strong style={{ color: 'var(--accent-amber)', display: 'block', marginBottom: '2px', fontSize: '11px' }}>
                        💡 Simple Breakdown:
                      </strong>
                      {item.simple_explanation}
                    </div>
                  )}

                  {/* Example */}
                  {item.example && (
                    <div style={{ fontSize: '12px', color: 'var(--text-muted)', fontStyle: 'italic' }}>
                      ⚡ <strong>Example:</strong> {item.example}
                    </div>
                  )}

                  {/* Action Bar */}
                  <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    marginTop: 'auto',
                    paddingTop: '12px',
                    borderTop: '1px solid var(--border-color)'
                  }}>
                    <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                      Added {new Date(item.created_at).toLocaleDateString()}
                    </span>

                    <button
                      onClick={() => setActiveTab && setActiveTab('tutor')}
                      style={{
                        background: 'transparent',
                        border: 'none',
                        color: 'var(--primary)',
                        fontSize: '12px',
                        fontWeight: 600,
                        display: 'flex',
                        alignItems: 'center',
                        gap: '4px',
                        cursor: 'pointer'
                      }}
                    >
                      <Bot size={14} /> Ask Tutor
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </>
      )}

      {/* Mode: Vocabulary Flashcards */}
      {viewMode === 'flashcards' && (
        <div style={{ maxWidth: '640px', margin: '0 auto' }}>
          {quizLoading ? (
            <div style={{ padding: '60px', textAlign: 'center' }}>
              <div className="animate-spin" style={{
                width: '36px', height: '36px', border: '3px solid var(--primary-light)',
                borderTopColor: 'var(--primary)', borderRadius: '50%', margin: '0 auto 16px'
              }} />
              <p style={{ color: 'var(--text-muted)' }}>Building Vocabulary Flashcards...</p>
            </div>
          ) : quizData.flashcards.length === 0 ? (
            <div className="card" style={{ padding: '40px', textAlign: 'center' }}>
              <p style={{ color: 'var(--text-muted)' }}>No saved vocabulary terms available for flashcards.</p>
            </div>
          ) : (
            <div>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px' }}>
                <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-muted)' }}>
                  Card {cardIndex + 1} of {quizData.flashcards.length}
                </span>
                <span className="badge badge-primary">{quizData.flashcards[cardIndex].subject}</span>
              </div>

              {/* Flashcard Component */}
              <div 
                onClick={() => setIsFlipped(!isFlipped)}
                className="card animate-fade-in"
                style={{
                  minHeight: '260px',
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  justifyContent: 'center',
                  padding: '32px',
                  cursor: 'pointer',
                  textAlign: 'center',
                  border: isFlipped ? '2px solid var(--primary)' : '1px solid var(--border-color)',
                  boxShadow: 'var(--shadow-md)',
                  transition: 'all 0.3s ease'
                }}
              >
                {!isFlipped ? (
                  <div>
                    <span className="badge badge-secondary" style={{ marginBottom: '16px', display: 'inline-block' }}>Front (Word)</span>
                    <h2 style={{ fontSize: '32px', fontWeight: 800, color: 'var(--primary)', marginBottom: '12px' }}>
                      {quizData.flashcards[cardIndex].word}
                    </h2>
                    <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>Click card to flip & reveal meaning</p>
                  </div>
                ) : (
                  <div>
                    <span className="badge badge-success" style={{ marginBottom: '16px', display: 'inline-block' }}>Back (Contextual Meaning)</span>
                    <p style={{ fontSize: '16px', fontWeight: 600, color: 'var(--text-main)', lineHeight: 1.6, marginBottom: '16px' }}>
                      {quizData.flashcards[cardIndex].meaning}
                    </p>
                    {quizData.flashcards[cardIndex].simple_explanation && (
                      <div style={{ backgroundColor: 'var(--bg-secondary)', padding: '12px', borderRadius: '8px', fontSize: '13px', color: 'var(--text-main)' }}>
                        <strong>Analogy:</strong> {quizData.flashcards[cardIndex].simple_explanation}
                      </div>
                    )}
                  </div>
                )}
              </div>

              {/* Controls */}
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: '20px' }}>
                <button
                  onClick={() => {
                    setIsFlipped(false);
                    setCardIndex(prev => Math.max(0, prev - 1));
                  }}
                  disabled={cardIndex === 0}
                  className="btn btn-secondary"
                >
                  Previous Card
                </button>

                <button
                  onClick={() => handleSpeech(quizData.flashcards[cardIndex].word)}
                  className="btn btn-secondary"
                >
                  <Volume2 size={16} /> Listen
                </button>

                <button
                  onClick={() => {
                    setIsFlipped(false);
                    setCardIndex(prev => Math.min(quizData.flashcards.length - 1, prev + 1));
                  }}
                  disabled={cardIndex === quizData.flashcards.length - 1}
                  className="btn btn-primary"
                >
                  Next Card
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Mode: Vocabulary Quiz */}
      {viewMode === 'quiz' && (
        <div style={{ maxWidth: '640px', margin: '0 auto' }}>
          {quizLoading ? (
            <div style={{ padding: '60px', textAlign: 'center' }}>
              <div className="animate-spin" style={{
                width: '36px', height: '36px', border: '3px solid var(--primary-light)',
                borderTopColor: 'var(--primary)', borderRadius: '50%', margin: '0 auto 16px'
              }} />
              <p style={{ color: 'var(--text-muted)' }}>Generating Vocabulary Quiz...</p>
            </div>
          ) : quizFinished ? (
            <div className="card" style={{ padding: '40px', textAlign: 'center' }}>
              <CheckCircle2 size={48} color="var(--accent-emerald)" style={{ margin: '0 auto 16px' }} />
              <h2 style={{ fontSize: '24px', fontWeight: 800, color: 'var(--text-main)', marginBottom: '8px' }}>
                Vocabulary Quiz Complete!
              </h2>
              <p style={{ fontSize: '18px', color: 'var(--primary)', fontWeight: 700, marginBottom: '20px' }}>
                Score: {score} / {quizData.questions.length} ({Math.round((score / (quizData.questions.length || 1)) * 100)}%)
              </p>
              <button
                onClick={() => startRevision('quiz')}
                className="btn btn-primary"
              >
                Retake Quiz
              </button>
            </div>
          ) : quizData.questions.length > 0 ? (
            <div>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px' }}>
                <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--text-muted)' }}>
                  Question {qIndex + 1} of {quizData.questions.length}
                </span>
                <span className="badge badge-primary">{quizData.questions[qIndex].subject}</span>
              </div>

              <div className="card">
                <h3 style={{ fontSize: '18px', fontWeight: 700, color: 'var(--text-main)', marginBottom: '20px' }}>
                  {quizData.questions[qIndex].question_text}
                </h3>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  {quizData.questions[qIndex].options_json.map((opt, i) => {
                    const isSelected = selectedOption === opt;
                    const isCorrect = opt === quizData.questions[qIndex].correct_answer;
                    let styleClass = 'btn btn-secondary';
                    if (selectedOption !== null) {
                      if (isCorrect) styleClass = 'btn btn-success';
                      else if (isSelected) styleClass = 'btn btn-danger';
                    }

                    return (
                      <button
                        key={i}
                        onClick={() => handleQuizAnswer(opt)}
                        style={{
                          textAlign: 'left',
                          padding: '12px 16px',
                          borderRadius: '8px',
                          width: '100%',
                          border: isSelected ? '2px solid var(--primary)' : '1px solid var(--border-color)',
                          backgroundColor: isSelected ? 'var(--primary-light)' : 'var(--bg-secondary)',
                          color: 'var(--text-main)',
                          fontWeight: 500,
                          cursor: selectedOption !== null ? 'default' : 'pointer'
                        }}
                      >
                        {opt}
                      </button>
                    );
                  })}
                </div>

                {selectedOption !== null && (
                  <div style={{ marginTop: '20px', paddingTop: '16px', borderTop: '1px solid var(--border-color)' }}>
                    <p style={{ fontSize: '13px', color: 'var(--text-muted)', marginBottom: '12px' }}>
                      <strong>Explanation:</strong> {quizData.questions[qIndex].explanation}
                    </p>
                    <button
                      onClick={nextQuestion}
                      className="btn btn-primary"
                      style={{ display: 'flex', alignItems: 'center', gap: '6px', marginLeft: 'auto' }}
                    >
                      Next <ArrowRight size={16} />
                    </button>
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="card" style={{ padding: '40px', textAlign: 'center' }}>
              <p style={{ color: 'var(--text-muted)' }}>No vocabulary questions available.</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
