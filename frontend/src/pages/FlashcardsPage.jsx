import React, { useState, useEffect } from 'react';
import {
  Layers, RotateCw, CheckCircle2, AlertCircle, Plus, Sparkles, Filter,
  ChevronLeft, ChevronRight, Bookmark, Trash2, Edit3, Cpu, RefreshCw, BookOpen
} from 'lucide-react';
import { api } from '../services/api';
import confetti from 'canvas-confetti';

export default function FlashcardsPage({ selectedNote }) {
  const [flashcards, setFlashcards] = useState([]);
  const [subjectsList, setSubjectsList] = useState([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [isFlipped, setIsFlipped] = useState(false);
  const [filterTopic, setFilterTopic] = useState('');
  const [dueOnly, setDueOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [ollamaStatus, setOllamaStatus] = useState({ available: false, model: 'llama3', message: 'Checking Ollama status...' });

  // User controls for Ollama generation
  const [selectedCount, setSelectedCount] = useState(10);
  const [selectedDifficulty, setSelectedDifficulty] = useState('mixed');

  // Study tracking state
  const [knownCards, setKnownCards] = useState(new Set());
  const [difficultCards, setDifficultCards] = useState(new Set());
  const [bookmarkedCards, setBookmarkedCards] = useState(new Set());

  // Edit Card state
  const [editingCard, setEditingCard] = useState(null);
  const [editQuestion, setEditQuestion] = useState('');
  const [editAnswer, setEditAnswer] = useState('');

  useEffect(() => {
    async function loadInitialData() {
      try {
        const subjs = await api.getSubjects();
        setSubjectsList(subjs);
      } catch (err) {
        console.error(err);
      }

      try {
        const status = await api.getOllamaStatus();
        setOllamaStatus(status);
      } catch (err) {
        setOllamaStatus({ available: false, model: 'llama3', message: 'Ollama daemon is not running on localhost:11434' });
      }
    }
    loadInitialData();
  }, []);

  useEffect(() => {
    loadCards();
  }, [filterTopic, dueOnly, selectedNote]);

  async function loadCards() {
    setLoading(true);
    setErrorMsg('');
    try {
      const res = await api.getFlashcards(filterTopic, dueOnly, selectedNote?.id);
      setFlashcards(res);
      setCurrentIndex(0);
      setIsFlipped(false);
    } catch (err) {
      console.error(err);
      setErrorMsg(err.message || 'Failed to load flashcards.');
    } finally {
      setLoading(false);
    }
  }

  const handleGenerateOllama = async (force = true) => {
    if (!selectedNote || generating) return;
    setGenerating(true);
    setErrorMsg('');
    try {
      const payload = {
        note_id: selectedNote.id,
        count: selectedCount,
        difficulty: selectedDifficulty,
        topic: filterTopic || undefined,
        force_regenerate: force
      };
      const res = await api.generateFlashcards(payload);
      if (res.success) {
        await loadCards();
        confetti({ particleCount: 40, spread: 70, origin: { y: 0.7 } });
      } else {
        setErrorMsg(res.error || 'Failed to generate flashcards via Local Ollama.');
      }
    } catch (err) {
      setErrorMsg(err.message || 'Failed to generate flashcards via Local Ollama.');
    } finally {
      setGenerating(false);
    }
  };

  const handleReview = async (rating) => {
    if (!currentCard) return;
    try {
      await api.reviewFlashcard(currentCard.id, rating);
      
      if (rating === 'easy' || rating === 'good') {
        setKnownCards(prev => new Set(prev).add(currentCard.id));
        setDifficultCards(prev => { const s = new Set(prev); s.delete(currentCard.id); return s; });
        confetti({ particleCount: 25, spread: 50, origin: { y: 0.8 } });
      } else if (rating === 'hard' || rating === 'again') {
        setDifficultCards(prev => new Set(prev).add(currentCard.id));
      }

      setIsFlipped(false);
      if (currentIndex < flashcards.length - 1) {
        setCurrentIndex(prev => prev + 1);
      } else {
        alert('🎉 Revision session completed!');
        loadCards();
      }
    } catch (err) {
      alert(err.message);
    }
  };

  const currentCard = flashcards[currentIndex];

  const toggleBookmark = (cardId) => {
    setBookmarkedCards(prev => {
      const copy = new Set(prev);
      if (copy.has(cardId)) copy.delete(cardId);
      else copy.add(cardId);
      return copy;
    });
  };

  const handleDeleteCard = async (cardId) => {
    if (!window.confirm("Are you sure you want to delete this flashcard permanently?")) return;
    try {
      await api.deleteFlashcard(cardId);
      setFlashcards(prev => prev.filter(c => c.id !== cardId));
      if (currentIndex >= flashcards.length - 1 && currentIndex > 0) {
        setCurrentIndex(prev => prev - 1);
      }
      setIsFlipped(false);
    } catch (err) {
      alert("Failed to delete flashcard: " + err.message);
    }
  };

  const handleSaveEdit = async () => {
    if (!editingCard) return;
    try {
      const updated = await api.editFlashcard(editingCard.id, {
        question: editQuestion,
        answer: editAnswer
      });
      setFlashcards(prev => prev.map(c => c.id === updated.id ? updated : c));
      setEditingCard(null);
    } catch (err) {
      alert("Failed to update flashcard: " + err.message);
    }
  };

  const getDifficultyBadge = (difficulty) => {
    const diff = (difficulty || 'medium').toLowerCase();
    if (diff === 'easy') return <span className="badge badge-emerald">Easy</span>;
    if (diff === 'hard') return <span className="badge badge-rose">Hard</span>;
    return <span className="badge badge-amber">Medium</span>;
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px', maxWidth: '840px', margin: '0 auto' }}>
      
      {/* Local Ollama Health & Model Status Banner */}
      <div className="card" style={{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '14px 20px', borderLeft: ollamaStatus.available ? '4px solid var(--accent-emerald)' : '4px solid var(--accent-amber)',
        backgroundColor: 'var(--bg-secondary)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <Cpu size={22} color={ollamaStatus.available ? "var(--accent-emerald)" : "var(--accent-amber)"} />
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontWeight: 700, fontSize: '14px' }}>AI Flashcard Engine</span>
              <span className={`badge ${ollamaStatus.available ? 'badge-emerald' : 'badge-amber'}`}>
                {ollamaStatus.available ? 'Connected' : 'Offline'}
              </span>
            </div>
            <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
              Model: <code>{ollamaStatus.model}</code> • {ollamaStatus.message}
            </span>
          </div>
        </div>

        {!ollamaStatus.available && (
          <button
            onClick={async () => {
              try {
                const s = await api.getOllamaStatus();
                setOllamaStatus(s);
              } catch (e) {
                alert("Ollama is still unreachable on http://localhost:11434");
              }
            }}
            className="btn btn-outline"
            style={{ fontSize: '12px', padding: '6px 12px' }}
          >
            Retry Connection
          </button>
        )}
      </div>

      {/* Header Controls */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div>
          <span className="badge badge-secondary" style={{ marginBottom: '4px' }}>Privacy-First Local AI</span>
          <h2 style={{ fontSize: '24px', fontWeight: 800 }}>Flashcard Mastery</h2>
        </div>

        {selectedNote && (
          <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
            <button
              onClick={() => handleGenerateOllama(true)}
              disabled={generating || !ollamaStatus.available}
              className="btn btn-primary"
              style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
            >
              <Sparkles size={16} className={generating ? "animate-spin" : ""} />
              {generating ? 'Ollama generating...' : 'Regenerate Flashcards'}
            </button>
          </div>
        )}
      </div>

      {errorMsg && (
        <div style={{ backgroundColor: 'rgba(239, 68, 68, 0.1)', border: '1px solid var(--accent-rose)', color: 'var(--accent-rose)', padding: '14px 18px', borderRadius: '8px', fontSize: '14px' }}>
          ⚠️ {errorMsg}
        </div>
      )}

      {/* Ollama Generation Configuration Bar */}
      {selectedNote && (
        <div className="card" style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: '16px', padding: '16px 20px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
            <div>
              <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>
                Cards Count
              </span>
              <div style={{ display: 'flex', gap: '6px' }}>
                {[5, 10, 15, 20, 30].map(cnt => (
                  <button
                    key={cnt}
                    onClick={() => setSelectedCount(cnt)}
                    className={`btn ${selectedCount === cnt ? 'btn-primary' : 'btn-outline'}`}
                    style={{ padding: '4px 10px', fontSize: '12px' }}
                  >
                    {cnt}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <span style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>
                Difficulty
              </span>
              <div style={{ display: 'flex', gap: '6px' }}>
                {['easy', 'medium', 'hard', 'mixed'].map(diff => (
                  <button
                    key={diff}
                    onClick={() => setSelectedDifficulty(diff)}
                    className={`btn ${selectedDifficulty === diff ? 'btn-primary' : 'btn-outline'}`}
                    style={{ padding: '4px 10px', fontSize: '12px', textTransform: 'capitalize' }}
                  >
                    {diff}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div style={{ fontSize: '12px', color: 'var(--text-muted)', textAlign: 'right' }}>
            Source: <strong>Clean Digital Notes</strong>
          </div>
        </div>
      )}

      {/* Filter & Index Row */}
      <div className="card" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '12px 20px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <Filter size={16} color="var(--text-muted)" />
          <span style={{ fontSize: '13px', fontWeight: 600 }}>Topic Filter:</span>
          <select
            value={filterTopic}
            onChange={(e) => setFilterTopic(e.target.value)}
            style={{ padding: '6px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', backgroundColor: 'var(--bg-secondary)', color: 'var(--text-main)', fontSize: '13px' }}
          >
            <option value="">All Topics / Subjects ({subjectsList.length})</option>
            {subjectsList.map(s => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
        </div>

        <span style={{ fontSize: '13px', color: 'var(--text-muted)', fontWeight: 600 }}>
          FLASHCARD {flashcards.length > 0 ? currentIndex + 1 : 0} / {flashcards.length}
        </span>
      </div>

      {/* Main Flashcard Interactive Area */}
      {loading || generating ? (
        <div className="card" style={{ textAlign: 'center', padding: '60px' }}>
          <div className="animate-spin" style={{
            width: '44px', height: '44px', border: '4px solid var(--primary-light)',
            borderTopColor: 'var(--primary)', borderRadius: '50%', margin: '0 auto 16px'
          }} />
          <h4 style={{ fontWeight: 700 }}>Generating flashcards with Local Ollama...</h4>
          <p style={{ color: 'var(--text-muted)', fontSize: '14px', marginTop: '6px' }}>
            Analyzing Clean Digital Notes & preserving formulas strictly locally...
          </p>
        </div>
      ) : currentCard ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          
          {/* Card Container */}
          <div className="flashcard-container" style={{ position: 'relative' }}>
            <div
              className={`flashcard-inner ${isFlipped ? 'flipped' : ''}`}
              onClick={() => setIsFlipped(!isFlipped)}
            >
              {/* Front Side */}
              <div className="flashcard-front">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span className="badge badge-primary">{currentCard.topic}</span>
                  <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                    {getDifficultyBadge(currentCard.difficulty)}
                    <button
                      onClick={(e) => { e.stopPropagation(); toggleBookmark(currentCard.id); }}
                      style={{ background: 'none', border: 'none', cursor: 'pointer' }}
                      title="Bookmark card"
                    >
                      <Bookmark size={18} fill={bookmarkedCards.has(currentCard.id) ? "var(--primary)" : "none"} color="var(--primary)" />
                    </button>
                  </div>
                </div>
                <div style={{ textAlign: 'center', padding: '30px 10px' }}>
                  <h3 style={{ fontSize: '20px', fontWeight: 700, color: 'var(--text-main)', lineHeight: 1.5 }}>
                    {currentCard.question}
                  </h3>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '12px', color: 'var(--text-muted)' }}>
                  <span>[ Front — Click card to flip 🔄 ]</span>
                  <span>Source: {selectedNote?.title || 'Clean Notes'}</span>
                </div>
              </div>

              {/* Back Side */}
              <div className="flashcard-back">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span className="badge badge-secondary">Answer</span>
                  <span className="badge badge-emerald">Status: {currentCard.status || 'new'}</span>
                </div>
                <div style={{ textAlign: 'center', padding: '30px 10px' }}>
                  <p style={{ fontSize: '17px', lineHeight: 1.6, color: 'var(--text-main)', fontWeight: 500 }}>
                    {currentCard.answer}
                  </p>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '12px', color: 'var(--text-muted)' }}>
                  <span>[ Back — Explanation ]</span>
                  <span>{currentCard.topic}</span>
                </div>
              </div>
            </div>
          </div>

          {/* Controls Bar: Prev, Flip, Next, Edit, Delete */}
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '12px' }}>
            <button
              disabled={currentIndex === 0}
              onClick={() => { setIsFlipped(false); setCurrentIndex(p => Math.max(0, p - 1)); }}
              className="btn btn-outline"
              style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
            >
              <ChevronLeft size={16} /> Previous
            </button>

            <button
              onClick={() => setIsFlipped(!isFlipped)}
              className="btn btn-primary"
              style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
            >
              <RotateCw size={16} /> Flip Card
            </button>

            <button
              disabled={currentIndex === flashcards.length - 1}
              onClick={() => { setIsFlipped(false); setCurrentIndex(p => Math.min(flashcards.length - 1, p + 1)); }}
              className="btn btn-outline"
              style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
            >
              Next <ChevronRight size={16} />
            </button>
          </div>

          {/* Rating & SRS Action Buttons */}
          <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '12px', textAlign: 'center' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontSize: '13px', color: 'var(--text-muted)', fontWeight: 600 }}>
                Spaced Repetition Rating:
              </span>
              <div style={{ display: 'flex', gap: '8px' }}>
                <button
                  onClick={() => { setEditQuestion(currentCard.question); setEditAnswer(currentCard.answer); setEditingCard(currentCard); }}
                  className="btn btn-outline"
                  style={{ padding: '4px 8px', fontSize: '12px', display: 'flex', alignItems: 'center', gap: '4px' }}
                >
                  <Edit3 size={12} /> Edit Card
                </button>
                <button
                  onClick={() => handleDeleteCard(currentCard.id)}
                  className="btn btn-outline"
                  style={{ padding: '4px 8px', fontSize: '12px', color: 'var(--accent-rose)', display: 'flex', alignItems: 'center', gap: '4px' }}
                >
                  <Trash2 size={12} /> Delete
                </button>
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px' }}>
              <button
                onClick={() => handleReview('again')}
                className="btn btn-outline"
                style={{ borderLeft: '4px solid var(--accent-rose)', flexDirection: 'column', padding: '10px' }}
              >
                <span style={{ fontWeight: 700, color: 'var(--accent-rose)' }}>Again</span>
                <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Review Today</span>
              </button>

              <button
                onClick={() => handleReview('hard')}
                className="btn btn-outline"
                style={{ borderLeft: '4px solid var(--accent-amber)', flexDirection: 'column', padding: '10px' }}
              >
                <span style={{ fontWeight: 700, color: 'var(--accent-amber)' }}>Hard</span>
                <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>1-2 Days</span>
              </button>

              <button
                onClick={() => handleReview('good')}
                className="btn btn-outline"
                style={{ borderLeft: '4px solid var(--primary)', flexDirection: 'column', padding: '10px' }}
              >
                <span style={{ fontWeight: 700, color: 'var(--primary)' }}>Good</span>
                <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>3-4 Days</span>
              </button>

              <button
                onClick={() => handleReview('easy')}
                className="btn btn-outline"
                style={{ borderLeft: '4px solid var(--secondary)', flexDirection: 'column', padding: '10px' }}
              >
                <span style={{ fontWeight: 700, color: 'var(--secondary)' }}>Easy</span>
                <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>7+ Days</span>
              </button>
            </div>
          </div>

          {/* Learning Progress Summary */}
          <div className="card" style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', padding: '16px', textAlign: 'center' }}>
            <div>
              <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Cards Seen</span>
              <div style={{ fontSize: '20px', fontWeight: 800 }}>{currentIndex + 1} / {flashcards.length}</div>
            </div>
            <div>
              <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Marked Known</span>
              <div style={{ fontSize: '20px', fontWeight: 800, color: 'var(--accent-emerald)' }}>{knownCards.size}</div>
            </div>
            <div>
              <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Needs Review</span>
              <div style={{ fontSize: '20px', fontWeight: 800, color: 'var(--accent-amber)' }}>{difficultCards.size}</div>
            </div>
            <div>
              <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Bookmarked</span>
              <div style={{ fontSize: '20px', fontWeight: 800, color: 'var(--primary)' }}>{bookmarkedCards.size}</div>
            </div>
          </div>

        </div>
      ) : (
        <div className="card" style={{ textAlign: 'center', padding: '60px' }}>
          <Layers size={48} color="var(--primary)" style={{ margin: '0 auto 16px' }} />
          <h3>No flashcards found</h3>
          <p style={{ color: 'var(--text-muted)', marginBottom: '20px' }}>
            Generate flashcards from your Clean Digital Notes using Local Ollama to start SRS revision.
          </p>
          {selectedNote && (
            <button
              onClick={() => handleGenerateOllama(false)}
              disabled={generating || !ollamaStatus.available}
              className="btn btn-primary"
            >
              Generate Flashcards with Local Ollama
            </button>
          )}
        </div>
      )}

      {/* Edit Card Modal */}
      {editingCard && (
        <div className="modal-overlay">
          <div className="modal-content card" style={{ maxWidth: '500px' }}>
            <h3 style={{ marginBottom: '16px' }}>Edit Flashcard</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', marginBottom: '20px' }}>
              <label style={{ fontSize: '13px', fontWeight: 600 }}>Question:</label>
              <textarea
                value={editQuestion}
                onChange={(e) => setEditQuestion(e.target.value)}
                rows={3}
                style={{ width: '100%', padding: '10px', borderRadius: '6px', border: '1px solid var(--border-color)', backgroundColor: 'var(--bg-secondary)', color: 'var(--text-main)' }}
              />

              <label style={{ fontSize: '13px', fontWeight: 600 }}>Answer:</label>
              <textarea
                value={editAnswer}
                onChange={(e) => setEditAnswer(e.target.value)}
                rows={4}
                style={{ width: '100%', padding: '10px', borderRadius: '6px', border: '1px solid var(--border-color)', backgroundColor: 'var(--bg-secondary)', color: 'var(--text-main)' }}
              />
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
              <button onClick={() => setEditingCard(null)} className="btn btn-outline">Cancel</button>
              <button onClick={handleSaveEdit} className="btn btn-primary">Save Changes</button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}
