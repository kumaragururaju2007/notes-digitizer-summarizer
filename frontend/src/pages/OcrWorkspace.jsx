import React, { useState, useEffect } from 'react';
import { FileText, Edit3, Copy, Save, Sparkles, Check, ArrowRight, RefreshCw, Tag } from 'lucide-react';
import { api } from '../services/api';

export default function OcrWorkspace({ selectedNote, setActiveTab }) {
  const [note, setNote] = useState(selectedNote);
  const [cleanText, setCleanText] = useState(selectedNote?.clean_text || selectedNote?.original_ocr_text || '');
  const [title, setTitle] = useState(selectedNote?.title || '');
  const [subject, setSubject] = useState(selectedNote?.subject || '');
  const [topic, setTopic] = useState(selectedNote?.topic || '');
  const [isEditingMetadata, setIsEditingMetadata] = useState(false);
  const [copied, setCopied] = useState(false);
  const [saving, setSaving] = useState(false);
  const [activeWorkspaceTab, setWorkspaceTab] = useState('clean'); // raw or clean

  useEffect(() => {
    if (selectedNote) {
      setNote(selectedNote);
      setCleanText(selectedNote.clean_text || selectedNote.original_ocr_text || '');
      setTitle(selectedNote.title || '');
      setSubject(selectedNote.subject || '');
      setTopic(selectedNote.topic || '');
    }
  }, [selectedNote]);

  if (!note) {
    return (
      <div className="card" style={{ textAlign: 'center', padding: '60px' }}>
        <h3>No note selected for OCR workspace</h3>
        <p style={{ color: 'var(--text-muted)', marginBottom: '16px' }}>Upload notes in the Multi-Page Scanner first.</p>
        <button onClick={() => setActiveTab('scanner')} className="btn btn-primary">Go to Scanner</button>
      </div>
    );
  }

  const handleSave = async () => {
    setSaving(true);
    try {
      const updated = await api.updateNote(note.id, {
        clean_text: cleanText,
        title: title,
        subject: subject,
        topic: topic
      });
      setNote(updated);
      setIsEditingMetadata(false);
    } catch (err) {
      alert(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleCopy = () => {
    navigator.clipboard.writeText(cleanText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const getImageUrl = (path) => {
    if (!path) return '';
    if (path.startsWith('http://') || path.startsWith('https://')) return path;
    const baseUrl = import.meta.env.VITE_API_BASE_URL ? import.meta.env.VITE_API_BASE_URL.replace('/api', '') : 'http://127.0.0.1:8000';
    return `${baseUrl}${path.startsWith('/') ? '' : '/'}${path}`;
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      {/* Subject Not Confident Alert Banner */}
      {(note.subject === "Subject could not be confidently identified." || note.subject_confidence === "low") && (
        <div style={{
          backgroundColor: 'rgba(245, 158, 11, 0.12)',
          border: '1.5px solid var(--accent-amber)',
          borderRadius: 'var(--radius-lg)',
          padding: '16px 20px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '16px'
        }} className="animate-fade-in">
          <div>
            <div style={{ fontWeight: 800, color: 'var(--accent-amber)', fontSize: '15px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              ⚠️ Subject could not be confidently identified.
            </div>
            <p style={{ fontSize: '13px', color: 'var(--text-main)', marginTop: '4px' }}>
              The OCR scanner extracted content but needs your input to organize this document into the correct academic folder.
            </p>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <input
              type="text"
              placeholder="e.g. History, Computer Science, Law..."
              value={subject === "Subject could not be confidently identified." ? '' : subject}
              onChange={(e) => setSubject(e.target.value)}
              className="input-field"
              style={{ width: '220px', padding: '8px 12px', fontSize: '13px' }}
            />
            <button
              onClick={handleSave}
              className="btn btn-primary"
              style={{ fontSize: '13px' }}
            >
              Confirm Subject
            </button>
          </div>
        </div>
      )}

      {/* Header Bar with User Override Metadata Form */}
      <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '12px', padding: '20px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div>
            {!isEditingMetadata ? (
              <div>
                <div style={{ display: 'flex', gap: '8px', marginBottom: '4px' }}>
                  <span className={`badge ${note.subject === 'Subject could not be confidently identified.' ? 'badge-secondary' : 'badge-primary'}`}>
                    {note.subject}
                  </span>
                  <span className="badge badge-secondary">{note.topic}</span>
                </div>
                <h2 style={{ fontSize: '24px', fontWeight: 800, color: 'var(--text-main)' }}>{note.title}</h2>
              </div>
            ) : (
              <span style={{ fontSize: '13px', fontWeight: 700, color: 'var(--primary)' }}>
                ✦ Edit Note Metadata (User Override)
              </span>
            )}
          </div>

          <div style={{ display: 'flex', gap: '12px' }}>
            <button
              onClick={() => setIsEditingMetadata(!isEditingMetadata)}
              className="btn btn-outline"
            >
              <Edit3 size={16} /> {isEditingMetadata ? 'Cancel Edit' : 'Edit Metadata'}
            </button>

            <button onClick={handleCopy} className="btn btn-outline">
              {copied ? <Check size={16} color="var(--accent-emerald)" /> : <Copy size={16} />}
              {copied ? 'Copied!' : 'Copy Text'}
            </button>

            <button onClick={handleSave} className="btn btn-secondary">
              <Save size={16} /> {saving ? 'Saving...' : 'Save Edits'}
            </button>

            <button onClick={() => setActiveTab('summary')} className="btn btn-primary">
              View AI Summary <ArrowRight size={16} />
            </button>
          </div>
        </div>

        {/* User Override Metadata Form */}
        {isEditingMetadata && (
          <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr 1fr', gap: '12px', paddingTop: '12px', borderTop: '1px solid var(--border-color)' }}>
            <div>
              <label style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Title</label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                style={{ width: '100%', padding: '8px', borderRadius: '6px', border: '1px solid var(--border-color)', backgroundColor: 'var(--bg-secondary)', color: 'var(--text-main)', fontSize: '13px' }}
              />
            </div>
            <div>
              <label style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Subject</label>
              <input
                type="text"
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                style={{ width: '100%', padding: '8px', borderRadius: '6px', border: '1px solid var(--border-color)', backgroundColor: 'var(--bg-secondary)', color: 'var(--text-main)', fontSize: '13px' }}
              />
            </div>
            <div>
              <label style={{ fontSize: '11px', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Topic</label>
              <input
                type="text"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                style={{ width: '100%', padding: '8px', borderRadius: '6px', border: '1px solid var(--border-color)', backgroundColor: 'var(--bg-secondary)', color: 'var(--text-main)', fontSize: '13px' }}
              />
            </div>
          </div>
        )}
      </div>

      {/* Split Workspace View */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.2fr', gap: '24px', height: 'calc(100vh - 260px)' }}>
        {/* Left Side: Original Image / PDF Pages */}
        <div className="card" style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden', padding: '16px' }}>
          <h4 style={{ fontSize: '15px', fontWeight: 700, marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <FileText size={18} color="var(--primary)" /> Document Page Previews ({note.pages?.length || 1})
            {note.source_type && (
              <span className="badge badge-secondary" style={{ fontSize: '11px', marginLeft: 'auto', textTransform: 'uppercase' }}>
                {note.source_type}
              </span>
            )}
          </h4>

          <div style={{ flex: 1, backgroundColor: 'var(--bg-primary)', borderRadius: 'var(--radius-md)', padding: '16px', overflowY: 'auto', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            {note.pages && note.pages.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', width: '100%' }}>
                {note.pages.map((p, idx) => {
                  const isPdfText = p.source_type === 'pdf_text';
                  const isPdfScanned = p.source_type === 'pdf_scanned';
                  const pageSourceLabel = isPdfText ? 'Text Extracted from PDF' : isPdfScanned ? 'OCR from Scanned PDF' : 'OCR from Scanned Image';

                  return (
                    <div key={p.id} style={{ border: '1px solid var(--border-color)', borderRadius: 'var(--radius-md)', overflow: 'hidden', backgroundColor: 'var(--bg-card)' }}>
                      <div style={{ padding: '8px 12px', backgroundColor: 'var(--bg-secondary)', fontSize: '12px', fontWeight: 600, display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid var(--border-color)' }}>
                        <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                          Page {p.page_number || (idx + 1)}
                          <span className={`badge ${isPdfText ? 'badge-primary' : 'badge-secondary'}`} style={{ fontSize: '10px' }}>
                            {pageSourceLabel}
                          </span>
                        </span>
                        <span style={{ color: p.confidence_score !== null && p.confidence_score !== undefined ? 'var(--accent-emerald)' : 'var(--text-muted)' }}>
                          {isPdfText ? 'Direct Extraction (100%)' : p.confidence_score !== null && p.confidence_score !== undefined ? `OCR Confidence: ${Math.round(p.confidence_score * 100)}%` : 'Not available'}
                        </span>
                      </div>
                      <div style={{ padding: '12px', textAlign: 'center', backgroundColor: '#0f172a', display: 'flex', justifyContent: 'center' }}>
                        <img
                          src={getImageUrl(p.processed_image_path || p.original_image_path)}
                          alt={`Page ${idx + 1}`}
                          style={{ maxWidth: '100%', maxHeight: '420px', objectFit: 'contain', borderRadius: '6px' }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <p style={{ color: 'var(--text-muted)' }}>No page preview images available.</p>
            )}
          </div>
        </div>

        {/* Right Side: Digital Text Workspace */}
        <div className="card" style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden', padding: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px' }}>
            <div style={{ display: 'flex', gap: '8px' }}>
              <button
                onClick={() => setWorkspaceTab('clean')}
                className={`btn ${activeWorkspaceTab === 'clean' ? 'btn-primary' : 'btn-outline'}`}
                style={{ padding: '6px 12px', fontSize: '12px' }}
              >
                ✦ Clean Digital Notes
              </button>
              <button
                onClick={() => setWorkspaceTab('raw')}
                className={`btn ${activeWorkspaceTab === 'raw' ? 'btn-primary' : 'btn-outline'}`}
                style={{ padding: '6px 12px', fontSize: '12px' }}
              >
                Raw OCR Text
              </button>
            </div>
            <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
              Editable Workspace
            </span>
          </div>

          <textarea
            value={activeWorkspaceTab === 'clean' ? cleanText : (note.original_ocr_text || '')}
            onChange={(e) => activeWorkspaceTab === 'clean' && setCleanText(e.target.value)}
            readOnly={activeWorkspaceTab === 'raw'}
            style={{
              flex: 1,
              width: '100%',
              padding: '16px',
              borderRadius: 'var(--radius-md)',
              border: '1px solid var(--border-color)',
              backgroundColor: 'var(--bg-secondary)',
              color: 'var(--text-main)',
              fontSize: '14px',
              lineHeight: 1.6,
              resize: 'none'
            }}
          />

          {/* Equation & Formula Preview Block */}
          {activeWorkspaceTab === 'clean' && note.equations_json && note.equations_json.length > 0 && (
            <div style={{ marginTop: '12px', padding: '12px', backgroundColor: 'var(--bg-primary)', border: '1px solid var(--border-color)', borderRadius: 'var(--radius-md)', maxHeight: '180px', overflowY: 'auto' }}>
              <div style={{ fontSize: '11px', fontWeight: 700, textTransform: 'uppercase', color: 'var(--primary)', marginBottom: '6px' }}>
                🧪 Extracted Equation Image Crops & Formulas
              </div>
              {note.equations_json.map((eq, idx) => (
                <div key={idx} style={{ display: 'flex', alignItems: 'center', gap: '12px', padding: '6px 0', borderBottom: '1px solid var(--border-color)' }}>
                  {eq.image_crop_path && (
                    <img src={getImageUrl(eq.image_crop_path)} alt="Crop" style={{ height: '36px', borderRadius: '4px', backgroundColor: '#0f172a', padding: '2px' }} />
                  )}
                  <span style={{ fontSize: '13px', fontWeight: 700, fontFamily: 'monospace' }}>{eq.display_text || eq.raw_text}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
