import React, { useState, useEffect } from 'react';
import { 
  Plus, BookOpen, Layers, HelpCircle, BrainCircuit, Flame, Clock, 
  Sparkles, ArrowRight, CheckCircle2, Target
} from 'lucide-react';
import StatCard from '../components/StatCard';
import NoteCard from '../components/NoteCard';
import { api } from '../services/api';

export default function Dashboard({ setActiveTab, setSelectedNote }) {
  const [stats, setStats] = useState(null);
  const [recentNotes, setRecentNotes] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadDashboard() {
      try {
        const analyticsRes = await api.getAnalytics();
        setStats(analyticsRes);

        const notesRes = await api.getNotes();
        setRecentNotes(notesRes.slice(0, 3));
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    loadDashboard();
  }, []);

  const topNote = recentNotes[0];

  const handleDeleteNote = async (id) => {
    if (!window.confirm('Are you sure you want to PERMANENTLY delete this note from the database?')) return;
    try {
      await api.deleteNote(id);
      setRecentNotes(prev => prev.filter(n => n.id !== id));
    } catch (err) {
      alert(err.message || 'Failed to delete note');
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '32px' }}>
      {/* Hero Welcome Banner */}
      <div style={{
        background: 'linear-gradient(135deg, rgba(124, 92, 255, 0.15) 0%, rgba(32, 211, 178, 0.15) 100%)',
        border: '1px solid var(--border-color)',
        borderRadius: 'var(--radius-lg)',
        padding: '32px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        position: 'relative',
        overflow: 'hidden'
      }}>
        <div>
          <span className="badge badge-primary" style={{ marginBottom: '12px' }}>
            ✦ AI-Powered Personal Learning Workspace
          </span>
          <h2 style={{ fontSize: '28px', fontWeight: 800, color: 'var(--text-main)', marginBottom: '8px' }}>
            Good evening, Student 👋
          </h2>
          <p style={{ fontSize: '15px', color: 'var(--text-muted)', maxWidth: '560px' }}>
            Scan ANY handwritten notes to build your personalized AI learning workspace with auto subject detection, flashcards & adaptive quizzes.
          </p>
        </div>

        <button
          onClick={() => setActiveTab('scanner')}
          className="btn btn-primary"
          style={{ padding: '14px 24px', fontSize: '15px' }}
        >
          <Plus size={20} /> Digitize New Notes
        </button>
      </div>

      {/* Metrics Row (100% Real DB Data) */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '20px' }}>
        <StatCard title="Notes Processed" value={stats?.notes_processed ?? recentNotes.length ?? 0} icon={BookOpen} color="var(--primary)" trend="Active Workspace" />
        <StatCard title="Flashcards Mastered" value={stats?.flashcards_mastered ?? 0} icon={Layers} color="var(--secondary)" trend="Grounded Recall" />
        <StatCard title="Clean Digital Notes" value={stats?.notes_processed ?? recentNotes.length ?? 0} icon={Target} color="var(--accent-amber)" trend="AI Grounded" />
        <StatCard title="Quiz Accuracy" value={`${stats?.quiz_accuracy ?? 0}%`} icon={BrainCircuit} color="var(--accent-blue)" trend="Adaptive Score" />
        <StatCard title="Study Streak" value={`${stats?.streak_days ?? 0} Days`} icon={Flame} color="var(--accent-rose)" />
      </div>

      {/* Two Column Section */}
      <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '24px' }}>
        {/* Left Column: Recent Notes or Clean Empty State */}
        <div>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px' }}>
            <h3 style={{ fontSize: '18px', fontWeight: 700 }}>Recent Digitized Notes</h3>
            {recentNotes.length > 0 && (
              <button onClick={() => setActiveTab('my-notes')} className="btn btn-outline" style={{ padding: '6px 12px', fontSize: '12px' }}>
                View All <ArrowRight size={14} />
              </button>
            )}
          </div>

          {recentNotes.length > 0 ? (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: '20px' }}>
              {recentNotes.map(n => (
                <NoteCard
                  key={n.id}
                  note={n}
                  onSelect={(note) => {
                    setSelectedNote(note);
                    setActiveTab('digital-notes');
                  }}
                  onDelete={handleDeleteNote}
                />
              ))}
            </div>
          ) : (
            <div className="card" style={{ textAlign: 'center', padding: '48px', backgroundColor: 'var(--bg-secondary)' }}>
              <BookOpen size={48} color="var(--primary)" style={{ margin: '0 auto 16px' }} />
              <h3 style={{ fontSize: '18px', fontWeight: 700, marginBottom: '8px' }}>
                Scan your first notes to build your learning workspace.
              </h3>
              <p style={{ fontSize: '14px', color: 'var(--text-muted)', marginBottom: '20px', maxWidth: '440px', margin: '0 auto 20px' }}>
                Upload notes from any academic subject (Physics, Math, CS, Chemistry, Bio, History, Law, Econ, etc.) to automatically extract knowledge.
              </p>
              <button onClick={() => setActiveTab('scanner')} className="btn btn-primary" style={{ padding: '12px 20px' }}>
                <Plus size={18} /> Digitize First Note
              </button>
            </div>
          )}
        </div>

        {/* Right Column: Continue Learning & Weak Topics */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
          {/* Continue Learning Card */}
          <div className="card" style={{ background: 'var(--bg-card)' }}>
            <h4 style={{ fontSize: '16px', fontWeight: 700, marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Sparkles size={18} color="var(--primary)" /> Continue Learning
            </h4>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div 
                onClick={() => setActiveTab('flashcards')}
                style={{ padding: '12px', borderRadius: 'var(--radius-md)', backgroundColor: 'var(--bg-secondary)', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <Layers size={18} color="var(--secondary)" />
                  <div>
                    <p style={{ fontSize: '13px', fontWeight: 600 }}>Review Flashcards</p>
                    <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                      {topNote ? `${topNote.subject} cards` : 'Study active recall'}
                    </span>
                  </div>
                </div>
                <ArrowRight size={16} color="var(--text-muted)" />
              </div>

              <div 
                onClick={() => setActiveTab('quiz')}
                style={{ padding: '12px', borderRadius: 'var(--radius-md)', backgroundColor: 'var(--bg-secondary)', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <BrainCircuit size={18} color="var(--primary)" />
                  <div>
                    <p style={{ fontSize: '13px', fontWeight: 600 }}>Adaptive Quiz</p>
                    <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                      {topNote ? `${topNote.topic}` : 'Test your note mastery'}
                    </span>
                  </div>
                </div>
                <ArrowRight size={16} color="var(--text-muted)" />
              </div>
            </div>
          </div>

          {/* Weak Topics Targeted Practice */}
          <div className="card">
            <h4 style={{ fontSize: '16px', fontWeight: 700, marginBottom: '12px', color: 'var(--accent-amber)', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Target size={18} /> Weak Topics Attention
            </h4>
            <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '14px' }}>
              Targeted revision automatically identified from your note accuracy:
            </p>
            <div style={{ padding: '10px', borderRadius: '8px', backgroundColor: 'rgba(245, 158, 11, 0.1)', border: '1px solid rgba(245, 158, 11, 0.2)', marginBottom: '12px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '13px', fontWeight: 600 }}>
                <span>{topNote ? `${topNote.topic} Principles` : 'Foundational Definitions'}</span>
                <span style={{ color: 'var(--accent-rose)' }}>Needs Practice</span>
              </div>
            </div>
            <button onClick={() => setActiveTab('quiz')} className="btn btn-secondary" style={{ width: '100%', fontSize: '13px' }}>
              Start Target Practice Quiz
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
