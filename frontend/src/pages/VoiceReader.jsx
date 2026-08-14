import React, { useState, useEffect } from 'react';
import { Volume2, Play, Pause, RotateCcw, Sparkles, BookOpen, Layers, HelpCircle, FileText } from 'lucide-react';
import VoicePlayer from '../components/VoicePlayer';
import { api } from '../services/api';

export default function VoiceReader({ selectedNote }) {
  const [mode, setMode] = useState('summary'); // summary, full, ocr_raw, key_points, flashcards, questions
  const [payload, setPayload] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadVoiceData() {
      if (!selectedNote) return;
      setLoading(true);
      try {
        const res = await api.getVoicePayload(selectedNote.id, mode);
        setPayload(res);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    loadVoiceData();
  }, [selectedNote, mode]);

  if (!selectedNote) {
    return (
      <div className="card" style={{ textAlign: 'center', padding: '60px' }}>
        <Volume2 size={48} color="var(--primary)" style={{ margin: '0 auto 16px' }} />
        <h3>No note selected for Voice Reader</h3>
        <p style={{ color: 'var(--text-muted)' }}>Select a note from My Notes to start listening.</p>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: '900px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Header */}
      <div>
        <span className="badge badge-primary" style={{ marginBottom: '4px' }}>Smart Voice Reader</span>
        <h2 style={{ fontSize: '24px', fontWeight: 800 }}>Audio Learning Player</h2>
        <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>
          Listen to your extracted scanned content, digital notes, summaries, flashcards, or practice questions.
        </p>
      </div>

      {/* Mode Selection */}
      <div className="card" style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
        {[
          { id: 'summary', label: '✦ AI Summary', icon: Sparkles },
          { id: 'full', label: 'Clean Digital Notes', icon: BookOpen },
          { id: 'ocr_raw', label: 'Original OCR Text', icon: FileText },
          { id: 'key_points', label: 'Key Takeaways', icon: Layers },
          { id: 'flashcards', label: 'Flashcards', icon: Layers },
          { id: 'questions', label: 'Question Bank', icon: HelpCircle }
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => setMode(tab.id)}
            className={`btn ${mode === tab.id ? 'btn-primary' : 'btn-outline'}`}
            style={{ padding: '8px 14px', fontSize: '13px' }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Persistent Audio Player Bar */}
      <VoicePlayer payload={payload} title={`${selectedNote.title} (${mode.replace('_', ' ').toUpperCase()})`} />

      {/* Spoken Text Highlighting Workspace */}
      <div className="card" style={{ padding: '24px', minHeight: '300px' }}>
        <h4 style={{ fontSize: '15px', fontWeight: 700, marginBottom: '16px', color: 'var(--text-muted)' }}>
          Spoken Text Content:
        </h4>
        <div style={{ fontSize: '15px', lineHeight: 1.8, color: 'var(--text-main)' }}>
          {payload?.sentences?.map((sentence, idx) => (
            <span
              key={idx}
              style={{
                padding: '2px 4px',
                borderRadius: '4px',
                backgroundColor: 'transparent',
                transition: 'all 0.2s'
              }}
            >
              {sentence}.{' '}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
