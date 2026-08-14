import React, { useState, useEffect } from 'react';
import { BarChart3, Award, Flame, Layers, HelpCircle, BrainCircuit, Target, CheckCircle2, BookOpen } from 'lucide-react';
import StatCard from '../components/StatCard';
import { api } from '../services/api';

export default function Analytics() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadAnalytics() {
      try {
        const res = await api.getAnalytics();
        setData(res);
      } catch (err) {
        console.error('Failed to load analytics:', err);
      } finally {
        setLoading(false);
      }
    }
    loadAnalytics();
  }, []);

  const streakDays = data?.streak_days ?? 0;
  const quizAccuracy = data?.quiz_accuracy ?? 0;
  const flashcardsMastered = data?.flashcards_mastered ?? 0;
  const questionsAttempted = data?.questions_attempted ?? 0;
  const subjects = data?.subjects || [];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '32px' }}>
      <div>
        <span className="badge badge-primary" style={{ marginBottom: '4px' }}>Performance & Progress</span>
        <h2 style={{ fontSize: '24px', fontWeight: 800 }}>Learning Analytics</h2>
      </div>

      {/* Metrics Row (100% Real DB Data, Zero Fake Defaults) */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '20px' }}>
        <StatCard title="Study Streak" value={`${streakDays} Days`} icon={Flame} color="var(--accent-rose)" />
        <StatCard title="Quiz Accuracy" value={`${quizAccuracy}%`} icon={BrainCircuit} color="var(--accent-blue)" />
        <StatCard title="Flashcards Mastered" value={flashcardsMastered} icon={Layers} color="var(--secondary)" />
        <StatCard title="Questions Attempted" value={questionsAttempted} icon={HelpCircle} color="var(--accent-amber)" />
      </div>

      {/* Subject Mastery Progress Bars */}
      <div className="card">
        <h3 style={{ fontSize: '18px', fontWeight: 700, marginBottom: '20px' }}>Subject Mastery Breakdown</h3>
        {subjects.length > 0 ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {subjects.map((sub, idx) => (
              <div key={idx} style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '14px', fontWeight: 600 }}>
                  <span>{sub.subject}</span>
                  <span style={{ color: 'var(--primary)' }}>{sub.mastery_percentage}% Mastery</span>
                </div>
                <div style={{ width: '100%', height: '10px', backgroundColor: 'var(--bg-secondary)', borderRadius: 'var(--radius-full)', overflow: 'hidden' }}>
                  <div
                    style={{
                      width: `${sub.mastery_percentage}%`,
                      height: '100%',
                      backgroundColor: idx % 2 === 0 ? 'var(--primary)' : 'var(--secondary)',
                      borderRadius: 'var(--radius-full)'
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div style={{ textAlign: 'center', padding: '36px 20px', backgroundColor: 'var(--bg-secondary)', borderRadius: 'var(--radius-md)' }}>
            <BarChart3 size={36} color="var(--primary)" style={{ margin: '0 auto 12px' }} />
            <h4 style={{ fontSize: '15px', fontWeight: 700, marginBottom: '6px' }}>No learning activity yet.</h4>
            <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>
              Start by scanning your first note to begin tracking your progress.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
