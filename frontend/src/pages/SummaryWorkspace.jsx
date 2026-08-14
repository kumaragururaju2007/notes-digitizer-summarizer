import React, { useState, useEffect } from 'react';
import { Sparkles, Download, RefreshCw, Layers, HelpCircle, BookOpen, Volume2, Tag, FileText, Compass } from 'lucide-react';
import { api } from '../services/api';
import TopicExplorationPanel from '../components/TopicExplorationPanel';

export default function SummaryWorkspace({ selectedNote, setActiveTab }) {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');
  const [isExplorationOpen, setIsExplorationOpen] = useState(false);

  useEffect(() => {
    async function loadSummary() {
      if (!selectedNote) return;
      setLoading(true);
      setErrorMsg('');
      try {
        const res = await api.getSummary(selectedNote.id);
        setSummary(res);
      } catch (err) {
        console.error(err);
        setErrorMsg(err.message || 'Failed to generate summary.');
      } finally {
        setLoading(false);
      }
    }
    loadSummary();
  }, [selectedNote]);

  const handleRegenerate = async () => {
    if (!selectedNote || loading) return;
    setLoading(true);
    setErrorMsg('');
    try {
      const res = await api.regenerateSummary(selectedNote.id);
      setSummary(res);
    } catch (err) {
      setErrorMsg(err.message || 'Failed to regenerate summary.');
    } finally {
      setLoading(false);
    }
  };

  if (!selectedNote) {
    return (
      <div className="card" style={{ textAlign: 'center', padding: '60px' }}>
        <h3>No note selected</h3>
        <p style={{ color: 'var(--text-muted)' }}>Select a note from My Notes to view its AI summary.</p>
        <button onClick={() => setActiveTab('my-notes')} className="btn btn-primary" style={{ marginTop: '16px' }}>View My Notes</button>
      </div>
    );
  }

  const pageCount = selectedNote.page_count || 1;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Top Header Controls */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '12px' }}>
        <div>
          <div style={{ display: 'flex', gap: '8px', marginBottom: '4px', alignItems: 'center' }}>
            <span className="badge badge-primary">{selectedNote.subject}</span>
            <span className="badge badge-secondary">{selectedNote.topic}</span>
            <span className="badge badge-emerald" style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
              <FileText size={12} /> Source: {pageCount > 1 ? `Pages 1–${pageCount}` : 'Page 1'}
            </span>
          </div>
          <h2 style={{ fontSize: '24px', fontWeight: 800 }}>Summary: {selectedNote.title}</h2>
        </div>

        <div style={{ display: 'flex', gap: '12px' }}>
          <button 
            onClick={() => setIsExplorationOpen(true)}
            className="btn btn-primary"
            style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
          >
            <Compass size={16} /> Learn More
          </button>
          <button onClick={handleRegenerate} disabled={loading} className="btn btn-outline" style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <RefreshCw size={16} className={loading ? "animate-spin" : ""} /> {loading ? 'Generating...' : 'Regenerate Summary'}
          </button>
          
          <a href={api.exportNoteUrl(selectedNote.id, 'markdown')} target="_blank" rel="noreferrer" className="btn btn-secondary">
            <Download size={16} /> Export Markdown
          </a>
        </div>
      </div>

      {errorMsg && (
        <div style={{ backgroundColor: 'rgba(239, 68, 68, 0.1)', border: '1px solid var(--accent-rose)', color: 'var(--accent-rose)', padding: '12px 16px', borderRadius: '8px', fontSize: '14px' }}>
          ⚠️ {errorMsg}
        </div>
      )}

      {loading && !summary ? (
        <div className="card" style={{ textAlign: 'center', padding: '60px' }}>
          <div className="animate-spin" style={{
            width: '40px', height: '40px', border: '4px solid var(--primary-light)',
            borderTopColor: 'var(--primary)', borderRadius: '50%', margin: '0 auto 16px'
          }} />
          <h4 style={{ fontWeight: 700 }}>Generating AI summary...</h4>
          <p style={{ color: 'var(--text-muted)', fontSize: '14px', marginTop: '6px' }}>
            Extracting definitions, formulas, and key concepts grounded in your notes...
          </p>
        </div>
      ) : (
        /* Main Grid */
        <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '24px' }}>
          {/* Left Column: Quick & Detailed Summaries */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
            {/* Quick Summary Card */}
            <div className="card" style={{ background: 'linear-gradient(135deg, var(--bg-card) 0%, var(--primary-light) 100%)', border: '1px solid var(--primary)' }}>
              <h4 style={{ fontSize: '16px', fontWeight: 700, color: 'var(--primary)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Sparkles size={18} /> Quick Summary
              </h4>
              <p style={{ fontSize: '14px', lineHeight: 1.6, color: 'var(--text-main)' }}>
                {summary?.quick_summary || 'No summary generated yet.'}
              </p>
            </div>

            {/* Detailed Summary Card */}
            <div className="card">
              <h4 style={{ fontSize: '16px', fontWeight: 700, marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <BookOpen size={18} color="var(--primary)" /> Detailed Note Overview
              </h4>
              
              <div style={{ fontSize: '14px', lineHeight: 1.7, color: 'var(--text-main)', whiteSpace: 'pre-wrap' }}>
                {summary?.detailed_summary || 'No detailed summary available.'}
              </div>
            </div>

            {/* Key Points Takeaways */}
            <div className="card">
              <h4 style={{ fontSize: '16px', fontWeight: 700, marginBottom: '12px' }}>
                Key Takeaways (Source Grounded)
              </h4>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {summary?.key_points_json?.map((point, idx) => (
                  <div key={idx} style={{ display: 'flex', gap: '10px', fontSize: '13px', color: 'var(--text-main)', padding: '6px 10px', borderRadius: '6px', backgroundColor: 'var(--bg-secondary)' }}>
                    <span style={{ color: 'var(--primary)', fontWeight: 700 }}>•</span>
                    <span>{point}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Right Column: Important Concepts & Keywords */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
            {/* Concept Definitions */}
            <div className="card">
              <h4 style={{ fontSize: '16px', fontWeight: 700, marginBottom: '12px', color: 'var(--secondary)' }}>
                Extracted Concepts & Definitions
              </h4>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {summary?.concepts_json?.map((c, idx) => (
                  <div key={idx} style={{ padding: '10px', borderRadius: '8px', backgroundColor: 'var(--bg-secondary)', border: '1px solid var(--border-color)' }}>
                    <p style={{ fontSize: '13px', fontWeight: 700, color: 'var(--text-main)' }}>{c.concept}</p>
                    <p style={{ fontSize: '12px', color: 'var(--text-muted)', marginTop: '2px' }}>{c.definition}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Keywords Tag Cloud */}
            <div className="card">
              <h4 style={{ fontSize: '15px', fontWeight: 700, marginBottom: '10px' }}>Keywords</h4>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                {summary?.keywords_json?.map((kw, idx) => (
                  <span key={idx} className="badge badge-secondary">{kw}</span>
                ))}
              </div>
            </div>

            {/* Next Study Actions */}
            <div className="card" style={{ background: 'var(--bg-secondary)' }}>
              <h4 style={{ fontSize: '15px', fontWeight: 700, marginBottom: '10px' }}>Next Study Actions</h4>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                <button onClick={() => setActiveTab('flashcards')} className="btn btn-outline" style={{ fontSize: '13px', justifyContent: 'flex-start' }}>
                  <Layers size={16} color="var(--secondary)" /> Study Flashcards
                </button>
                <button onClick={() => setActiveTab('quiz')} className="btn btn-outline" style={{ fontSize: '13px', justifyContent: 'flex-start' }}>
                  <HelpCircle size={16} color="var(--accent-amber)" /> Take Adaptive Quiz
                </button>
                <button onClick={() => setActiveTab('voice')} className="btn btn-outline" style={{ fontSize: '13px', justifyContent: 'flex-start' }}>
                  <Volume2 size={16} color="var(--primary)" /> Listen with Voice Reader
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      <TopicExplorationPanel
        isOpen={isExplorationOpen}
        onClose={() => setIsExplorationOpen(false)}
        topic={selectedNote?.topic}
        subject={selectedNote?.subject}
        noteId={selectedNote?.id}
        setActiveTab={setActiveTab}
      />
    </div>
  );
}
