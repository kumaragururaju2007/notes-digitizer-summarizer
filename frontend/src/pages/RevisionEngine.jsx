import React, { useState } from 'react';
import { Calendar, CheckCircle2, Circle, ArrowRight, Layers, HelpCircle, Volume2, Sparkles } from 'lucide-react';

export default function RevisionEngine({ setActiveTab }) {
  const [tasks, setTasks] = useState([
    { id: 1, text: 'Revise DBMS Normalization & BCNF', actionTab: 'summary', completed: false, badge: 'High Priority' },
    { id: 2, text: 'Review 5 flashcards due for SRS revision', actionTab: 'flashcards', completed: false, badge: 'Flashcards' },
    { id: 3, text: 'Attempt 5 Adaptive Quiz questions on Functional Dependencies', actionTab: 'quiz', completed: false, badge: 'Quiz' },
    { id: 4, text: 'Listen to DBMS Summary using Smart Voice Reader', actionTab: 'voice', completed: false, badge: 'Audio' }
  ]);

  const toggleTask = (id) => {
    setTasks(prev => prev.map(t => t.id === id ? { ...t, completed: !t.completed } : t));
  };

  const completedCount = tasks.filter(t => t.completed).length;
  const progressPercent = Math.round((completedCount / tasks.length) * 100);

  return (
    <div style={{ maxWidth: '800px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div>
        <span className="badge badge-primary" style={{ marginBottom: '4px' }}>Personalized Revision Queue</span>
        <h2 style={{ fontSize: '26px', fontWeight: 800 }}>Today's Target Revision</h2>
        <p style={{ fontSize: '14px', color: 'var(--text-muted)' }}>
          AI generated daily revision schedule based on your quiz accuracy and SRS flashcard intervals.
        </p>
      </div>

      {/* Progress Card */}
      <div className="card" style={{ background: 'linear-gradient(135deg, var(--bg-card) 0%, var(--primary-light) 100%)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
          <h4 style={{ fontSize: '16px', fontWeight: 700 }}>Today's Progress</h4>
          <span style={{ fontSize: '14px', fontWeight: 700, color: 'var(--primary)' }}>{progressPercent}% Complete</span>
        </div>
        <div style={{ width: '100%', height: '10px', backgroundColor: 'var(--bg-secondary)', borderRadius: 'var(--radius-full)', overflow: 'hidden' }}>
          <div style={{ width: `${progressPercent}%`, height: '100%', backgroundColor: 'var(--primary)', borderRadius: 'var(--radius-full)', transition: 'width 0.3s' }} />
        </div>
      </div>

      {/* Task List */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
        {tasks.map(t => (
          <div
            key={t.id}
            className="card"
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              padding: '16px 20px',
              borderLeft: t.completed ? '4px solid var(--accent-emerald)' : '4px solid var(--primary)',
              opacity: t.completed ? 0.7 : 1
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
              <button
                onClick={() => toggleTask(t.id)}
                style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: t.completed ? 'var(--accent-emerald)' : 'var(--text-muted)' }}
              >
                {t.completed ? <CheckCircle2 size={22} /> : <Circle size={22} />}
              </button>
              <div>
                <span className="badge badge-primary" style={{ fontSize: '10px', marginBottom: '2px' }}>{t.badge}</span>
                <p style={{ fontSize: '15px', fontWeight: 600, textDecoration: t.completed ? 'line-through' : 'none' }}>
                  {t.text}
                </p>
              </div>
            </div>

            <button onClick={() => setActiveTab(t.actionTab)} className="btn btn-outline" style={{ fontSize: '13px', padding: '6px 12px' }}>
              Start <ArrowRight size={14} />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
