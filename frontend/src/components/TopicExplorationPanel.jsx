import React, { useState, useEffect } from 'react';
import { 
  Sparkles, BookOpen, Lightbulb, Zap, AlertTriangle, ArrowRight, 
  Compass, Layers, BrainCircuit, Volume2, Star, X, Check, FileText
} from 'lucide-react';
import { api } from '../services/api';

export default function TopicExplorationPanel({ 
  isOpen, 
  onClose, 
  topic, 
  subject, 
  noteId, 
  setActiveTab 
}) {
  const [currentTopic, setCurrentTopic] = useState(topic || 'Core Principles');
  const [depth, setDepth] = useState('intermediate'); // beginner, intermediate, advanced, exam
  const [activeTab, setExplorationTab] = useState('overview'); // overview, deep_dive, next_steps
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [speechActive, setSpeechActive] = useState(false);

  useEffect(() => {
    if (topic) {
      setCurrentTopic(topic);
    }
  }, [topic]);

  useEffect(() => {
    if (isOpen && currentTopic) {
      loadTopicData(currentTopic, depth);
    }
  }, [isOpen, currentTopic, depth]);

  const loadTopicData = async (targetTopic, targetDepth) => {
    setLoading(true);
    try {
      const res = await api.exploreTopic({
        topic: targetTopic,
        subject: subject || 'General',
        depth: targetDepth,
        note_id: noteId
      });
      setData(res);
    } catch (err) {
      console.error('Failed to load topic exploration:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSpeech = (text) => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      if (speechActive) {
        setSpeechActive(false);
        return;
      }
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = 0.95;
      utterance.onend = () => setSpeechActive(false);
      window.speechSynthesis.speak(utterance);
      setSpeechActive(true);
    }
  };

  if (!isOpen) return null;

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      backgroundColor: 'rgba(15, 23, 42, 0.7)',
      backdropFilter: 'blur(6px)',
      zIndex: 9999,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '20px'
    }} className="animate-fade-in">
      <div style={{
        backgroundColor: 'var(--bg-card)',
        border: '1px solid var(--border-color)',
        borderRadius: 'var(--radius-xl)',
        boxShadow: 'var(--shadow-xl)',
        width: '100%',
        maxWidth: '820px',
        maxHeight: '90vh',
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden'
      }}>
        {/* Header */}
        <div style={{
          padding: '20px 24px',
          borderBottom: '1px solid var(--border-color)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: 'var(--bg-secondary)'
        }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <h2 style={{ fontSize: '22px', fontWeight: 800, color: 'var(--primary)' }}>
                🔍 Explore: {currentTopic}
              </h2>
              <span className="badge badge-primary">{data?.subject || subject || 'General'}</span>
            </div>
            <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '4px' }}>
              Personalized Topic Exploration — "Learn More & Learn Beyond Notes"
            </p>
          </div>

          <button
            onClick={onClose}
            style={{
              background: 'transparent',
              border: 'none',
              color: 'var(--text-muted)',
              padding: '8px',
              borderRadius: '50%',
              cursor: 'pointer'
            }}
          >
            <X size={20} />
          </button>
        </div>

        {/* Sub-Header Controls: Depth Filter & View Mode */}
        <div style={{
          padding: '12px 24px',
          borderBottom: '1px solid var(--border-color)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '12px',
          backgroundColor: 'var(--bg-card)'
        }}>
          {/* Depth Control */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ fontSize: '12px', fontWeight: 700, color: 'var(--text-muted)' }}>Depth Level:</span>
            {[
              { id: 'beginner', label: '🌱 Beginner' },
              { id: 'intermediate', label: '📘 Intermediate' },
              { id: 'advanced', label: '🎓 Advanced' },
              { id: 'exam', label: '📝 Exam-Focused' }
            ].map(d => (
              <button
                key={d.id}
                onClick={() => setDepth(d.id)}
                className={`btn ${depth === d.id ? 'btn-primary' : 'btn-outline'}`}
                style={{ fontSize: '11px', padding: '4px 10px' }}
              >
                {d.label}
              </button>
            ))}
          </div>

          {/* Mode Tabs */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <button
              onClick={() => setExplorationTab('overview')}
              className={`btn ${activeTab === 'overview' ? 'btn-secondary' : 'btn-outline'}`}
              style={{ fontSize: '12px', padding: '4px 10px' }}
            >
              Overview
            </button>
            <button
              onClick={() => setExplorationTab('deep_dive')}
              className={`btn ${activeTab === 'deep_dive' ? 'btn-secondary' : 'btn-outline'}`}
              style={{ fontSize: '12px', padding: '4px 10px' }}
            >
              10-Point Deep Dive
            </button>
            <button
              onClick={() => setExplorationTab('next_steps')}
              className={`btn ${activeTab === 'next_steps' ? 'btn-secondary' : 'btn-outline'}`}
              style={{ fontSize: '12px', padding: '4px 10px' }}
            >
              Next Steps
            </button>
          </div>
        </div>

        {/* Panel Body */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '24px', display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {loading ? (
            <div style={{ padding: '60px', textAlign: 'center' }}>
              <div className="animate-spin" style={{
                width: '36px', height: '36px', border: '3px solid var(--primary-light)',
                borderTopColor: 'var(--primary)', borderRadius: '50%', margin: '0 auto 16px'
              }} />
              <p style={{ color: 'var(--text-muted)', fontSize: '14px' }}>
                Analyzing topic <strong>"{currentTopic}"</strong> at <em>{depth}</em> depth...
              </p>
            </div>
          ) : data ? (
            <>
              {/* From Your Notes (Strict Mode 1) */}
              {data.from_notes && (
                <div style={{
                  backgroundColor: 'rgba(16, 185, 129, 0.08)',
                  border: '1.5px solid var(--accent-emerald)',
                  borderRadius: 'var(--radius-md)',
                  padding: '16px 18px'
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--accent-emerald)', fontWeight: 800, fontSize: '13px', marginBottom: '6px' }}>
                    <BookOpen size={16} /> From Your Scanned Notes
                  </div>
                  <div style={{ fontSize: '14px', lineHeight: 1.6, color: 'var(--text-main)', fontStyle: 'italic', whiteSpace: 'pre-wrap' }}>
                    {data.from_notes}
                  </div>
                </div>
              )}

              {/* Mode: Overview */}
              {activeTab === 'overview' && (
                <>
                  {/* Additional AI Knowledge (Mode 2) */}
                  <div style={{
                    backgroundColor: 'var(--bg-secondary)',
                    border: '1px solid var(--border-color)',
                    borderRadius: 'var(--radius-lg)',
                    padding: '18px 20px'
                  }}>
                    <h3 style={{ fontSize: '14px', fontWeight: 800, color: 'var(--primary)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <Sparkles size={16} /> Additional AI Knowledge ({depth.toUpperCase()} LEVEL)
                    </h3>
                    <p style={{ fontSize: '15px', lineHeight: 1.6, color: 'var(--text-main)', fontWeight: 500, marginBottom: '12px' }}>
                      {data.overview}
                    </p>
                    <div style={{ fontSize: '14px', lineHeight: 1.6, color: 'var(--text-main)', whiteSpace: 'pre-wrap' }}>
                      {data.detailed_explanation}
                    </div>
                  </div>

                  {/* Key Concepts */}
                  {data.key_concepts?.length > 0 && (
                    <div>
                      <h4 style={{ fontSize: '13px', fontWeight: 700, color: 'var(--text-main)', marginBottom: '8px' }}>
                        ✦ Key Concepts in {currentTopic}
                      </h4>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                        {data.key_concepts.map((kc, i) => (
                          <span key={i} className="badge badge-primary" style={{ padding: '6px 12px', fontSize: '12px' }}>
                            {typeof kc === 'string' ? kc : kc.concept || JSON.stringify(kc)}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Real-World Applications & Examples */}
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                    {data.applications?.length > 0 && (
                      <div style={{ backgroundColor: 'var(--bg-card-hover)', padding: '14px 16px', borderRadius: 'var(--radius-md)' }}>
                        <h4 style={{ fontSize: '13px', fontWeight: 700, color: 'var(--secondary)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                          <Zap size={14} /> Real-World Applications
                        </h4>
                        <ul style={{ paddingLeft: '18px', fontSize: '13px', lineHeight: 1.5, color: 'var(--text-main)' }}>
                          {data.applications.map((app, i) => (
                            <li key={i} style={{ marginBottom: '4px' }}>{app}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {data.examples?.length > 0 && (
                      <div style={{ backgroundColor: 'var(--bg-card-hover)', padding: '14px 16px', borderRadius: 'var(--radius-md)' }}>
                        <h4 style={{ fontSize: '13px', fontWeight: 700, color: 'var(--accent-amber)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                          <Lightbulb size={14} /> Worked Example
                        </h4>
                        <ul style={{ paddingLeft: '18px', fontSize: '13px', lineHeight: 1.5, color: 'var(--text-main)' }}>
                          {data.examples.map((ex, i) => (
                            <li key={i} style={{ marginBottom: '4px' }}>{ex}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>

                  {/* Common Mistakes */}
                  {data.common_mistakes?.length > 0 && (
                    <div style={{ backgroundColor: 'rgba(239, 68, 68, 0.08)', borderLeft: '3px solid var(--accent-rose)', padding: '12px 16px', borderRadius: '0 8px 8px 0' }}>
                      <h4 style={{ fontSize: '13px', fontWeight: 700, color: 'var(--accent-rose)', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <AlertTriangle size={14} /> Common Pitfalls to Avoid
                      </h4>
                      <ul style={{ paddingLeft: '18px', fontSize: '13px', color: 'var(--text-main)' }}>
                        {data.common_mistakes.map((cm, i) => (
                          <li key={i}>{cm}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </>
              )}

              {/* Mode: 10-Point Deep Dive */}
              {activeTab === 'deep_dive' && data.deep_dive && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                  <div style={{ padding: '14px 18px', backgroundColor: 'var(--primary-light)', borderRadius: 'var(--radius-md)', color: 'var(--primary)', fontWeight: 700, fontSize: '14px' }}>
                    📖 Structured 10-Point Deep Dive Analysis for "{currentTopic}"
                  </div>

                  {[
                    { num: 1, title: '1. Formal Definition', content: data.deep_dive.definition },
                    { num: 2, title: '2. Theoretical Background', content: data.deep_dive.background },
                    { num: 3, title: '3. Core Mechanism', content: data.deep_dive.core_concept },
                    { num: 4, title: '4. How It Works (Step-by-Step)', content: data.deep_dive.how_it_works },
                    { num: 5, title: '5. Practical Example', content: data.deep_dive.example },
                    { num: 6, title: '6. Primary Applications', content: Array.isArray(data.deep_dive.applications) ? data.deep_dive.applications.join('; ') : data.deep_dive.applications },
                    { num: 7, title: '7. Advantages', content: Array.isArray(data.deep_dive.advantages) ? data.deep_dive.advantages.join('; ') : data.deep_dive.advantages },
                    { num: 8, title: '8. Key Limitations', content: Array.isArray(data.deep_dive.limitations) ? data.deep_dive.limitations.join('; ') : data.deep_dive.limitations },
                    { num: 9, title: '9. Connected Concepts', content: Array.isArray(data.deep_dive.related_concepts) ? data.deep_dive.related_concepts.join(', ') : data.deep_dive.related_concepts },
                    { num: 10, title: '10. Quick Revision Notes', content: data.deep_dive.quick_revision }
                  ].map((sec) => (
                    <div key={sec.num} style={{ backgroundColor: 'var(--bg-secondary)', border: '1px solid var(--border-color)', padding: '14px 18px', borderRadius: 'var(--radius-md)' }}>
                      <h4 style={{ fontSize: '13px', fontWeight: 800, color: 'var(--primary)', marginBottom: '4px' }}>
                        {sec.title}
                      </h4>
                      <p style={{ fontSize: '14px', lineHeight: 1.5, color: 'var(--text-main)' }}>
                        {sec.content || 'N/A'}
                      </p>
                    </div>
                  ))}
                </div>
              )}

              {/* Mode: Next Steps & What Should I Learn Next */}
              {activeTab === 'next_steps' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                  <div style={{ backgroundColor: 'var(--bg-secondary)', padding: '16px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}>
                    <h3 style={{ fontSize: '16px', fontWeight: 800, color: 'var(--primary)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <Compass size={18} /> What Should I Learn Next?
                    </h3>
                    <p style={{ fontSize: '13px', color: 'var(--text-muted)', marginBottom: '14px' }}>
                      Based on your current topic <strong>"{currentTopic}"</strong>, the AI recommends this logical learning sequence:
                    </p>

                    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                      {data.next_learning_steps?.map((step, idx) => (
                        <div key={idx} style={{
                          display: 'flex',
                          alignItems: 'center',
                          gap: '12px',
                          padding: '12px 16px',
                          backgroundColor: 'var(--bg-card)',
                          borderRadius: 'var(--radius-md)',
                          border: '1px solid var(--border-color)'
                        }}>
                          <span style={{
                            width: '28px',
                            height: '28px',
                            borderRadius: '50%',
                            backgroundColor: 'var(--primary-light)',
                            color: 'var(--primary)',
                            fontWeight: 800,
                            fontSize: '13px',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center'
                          }}>
                            {idx + 1}
                          </span>
                          <span style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-main)', flex: 1 }}>
                            {step}
                          </span>
                          <button
                            onClick={() => {
                              const cleanStep = step.replace(/^[0-9.\s]+/, '');
                              setCurrentTopic(cleanStep);
                              setExplorationTab('overview');
                            }}
                            className="btn btn-outline"
                            style={{ fontSize: '11px', padding: '4px 8px' }}
                          >
                            Explore <ArrowRight size={12} />
                          </button>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {/* Clickable Related Topics Pills */}
              {data.related_topics?.length > 0 && (
                <div style={{ borderTop: '1px solid var(--border-color)', paddingTop: '16px' }}>
                  <h4 style={{ fontSize: '13px', fontWeight: 700, color: 'var(--text-main)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <Compass size={14} color="var(--primary)" /> Explore Related Topics
                  </h4>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                    {data.related_topics.map((rt, i) => (
                      <button
                        key={i}
                        onClick={() => {
                          setCurrentTopic(rt);
                          setExplorationTab('overview');
                        }}
                        className="btn btn-outline"
                        style={{ fontSize: '12px', padding: '6px 12px', borderRadius: '16px' }}
                      >
                        🔗 {rt}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </>
          ) : null}
        </div>

        {/* Footer Quick Action Bar (Core Feature Integration) */}
        <div style={{
          padding: '16px 24px',
          borderTop: '1px solid var(--border-color)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          backgroundColor: 'var(--bg-secondary)',
          flexWrap: 'wrap',
          gap: '10px'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <button
              onClick={() => handleSpeech(data?.overview || data?.detailed_explanation || currentTopic)}
              className="btn btn-secondary"
              style={{ fontSize: '12px', display: 'flex', alignItems: 'center', gap: '4px' }}
            >
              <Volume2 size={14} /> {speechActive ? 'Stop Voice' : '🔊 Listen'}
            </button>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <button
              onClick={() => {
                onClose();
                if (setActiveTab) setActiveTab('quiz');
              }}
              className="btn btn-secondary"
              style={{ fontSize: '12px', display: 'flex', alignItems: 'center', gap: '4px' }}
            >
              <BrainCircuit size={14} /> Quiz Me
            </button>

            <button
              onClick={() => {
                onClose();
                if (setActiveTab) setActiveTab('flashcards');
              }}
              className="btn btn-secondary"
              style={{ fontSize: '12px', display: 'flex', alignItems: 'center', gap: '4px' }}
            >
              <Layers size={14} /> Flashcards
            </button>

            <button
              onClick={() => {
                onClose();
                if (setActiveTab) setActiveTab('tutor');
              }}
              className="btn btn-primary"
              style={{ fontSize: '12px', display: 'flex', alignItems: 'center', gap: '4px' }}
            >
              <Sparkles size={14} /> Open in AI Tutor
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
