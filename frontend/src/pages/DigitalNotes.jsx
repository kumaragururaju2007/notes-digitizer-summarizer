import React, { useState } from 'react';
import { FileText, Sparkles, BookOpen, Download, Edit3, Compass, Trash2 } from 'lucide-react';
import { api } from '../services/api';
import TopicExplorationPanel from '../components/TopicExplorationPanel';

export default function DigitalNotes({ selectedNote, setActiveTab }) {
  const [activeTab, setDigitalTab] = useState('clean'); // clean, raw, original
  const [isExplorationOpen, setIsExplorationOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);
  
  // Contextual Word Meaning Modal State
  const [selectedWord, setSelectedWord] = useState('');
  const [wordMeaning, setWordMeaning] = useState(null);
  const [loadingWord, setLoadingWord] = useState(false);

  const handleWordClick = async () => {
    const selection = window.getSelection().toString().strip ? window.getSelection().toString().strip() : window.getSelection().toString().trim();
    const cleanWord = selection.replace(/^[^\w]+|[^\w]+$/g, '');
    if (!cleanWord || cleanWord.length < 2 || cleanWord.includes('\n')) return;

    setSelectedWord(cleanWord);
    setLoadingWord(true);
    try {
      const res = await api.explainWord({
        word: cleanWord,
        note_id: selectedNote?.id,
        subject: selectedNote?.subject,
        topic: selectedNote?.topic
      });
      setWordMeaning(res);
    } catch (err) {
      console.error(err);
    } finally {
      setLoadingWord(false);
    }
  };

  const handleDelete = async () => {
    if (!selectedNote) return;
    if (window.confirm(`Are you sure you want to PERMANENTLY delete "${selectedNote.title}" from the database? This action cannot be undone.`)) {
      setDeleting(true);
      try {
        await api.deleteNote(selectedNote.id);
        setActiveTab('my-notes');
      } catch (err) {
        alert(err.message || 'Failed to delete note');
      } finally {
        setDeleting(false);
      }
    }
  };

  if (!selectedNote) {
    return (
      <div className="card" style={{ textAlign: 'center', padding: '60px' }}>
        <h3>No digital note loaded</h3>
        <button onClick={() => setActiveTab('my-notes')} className="btn btn-primary" style={{ marginTop: '16px' }}>Select a Note</button>
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '12px' }}>
        <div>
          <span className="badge badge-primary">{selectedNote.subject}</span>
          <h2 style={{ fontSize: '24px', fontWeight: 800, marginTop: '4px' }}>{selectedNote.title}</h2>
        </div>

        <div style={{ display: 'flex', gap: '12px' }}>
          <button 
            onClick={() => setIsExplorationOpen(true)}
            className="btn btn-primary"
            style={{ display: 'flex', alignItems: 'center', gap: '6px' }}
          >
            <Compass size={16} /> Learn More
          </button>

          <button onClick={() => setActiveTab('summary')} className="btn btn-secondary">
            <Sparkles size={16} /> View AI Summary
          </button>
          
          <a href={api.exportNoteUrl(selectedNote.id, 'markdown')} target="_blank" rel="noreferrer" className="btn btn-outline">
            <Download size={16} /> Export Note
          </a>

          <button
            onClick={handleDelete}
            disabled={deleting}
            className="btn btn-outline"
            style={{ color: 'var(--accent-rose)', borderColor: 'var(--accent-rose)' }}
          >
            <Trash2 size={16} /> {deleting ? 'Deleting...' : 'Delete Note'}
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="card" style={{ display: 'flex', gap: '8px', padding: '10px 16px', flexWrap: 'wrap' }}>
        <button
          onClick={() => setDigitalTab('clean')}
          className={`btn ${activeTab === 'clean' ? 'btn-primary' : 'btn-outline'}`}
          style={{ fontSize: '13px', padding: '6px 14px' }}
        >
          ✦ Clean Digital Notes
        </button>

        <button
          onClick={() => setDigitalTab('equations')}
          className={`btn ${activeTab === 'equations' ? 'btn-primary' : 'btn-outline'}`}
          style={{ fontSize: '13px', padding: '6px 14px' }}
        >
          🧪 Equations & Formulas ({ (selectedNote.equations_json?.length || 0) + (selectedNote.formulas_json?.length || 0) })
        </button>

        <button
          onClick={() => setDigitalTab('raw')}
          className={`btn ${activeTab === 'raw' ? 'btn-primary' : 'btn-outline'}`}
          style={{ fontSize: '13px', padding: '6px 14px' }}
        >
          Raw OCR Text
        </button>

        <button
          onClick={() => setDigitalTab('original')}
          className={`btn ${activeTab === 'original' ? 'btn-primary' : 'btn-outline'}`}
          style={{ fontSize: '13px', padding: '6px 14px' }}
        >
          Original Scan Pages
        </button>
      </div>

      {/* Helper function to get image URL */}
      {(() => {
        const getImgUrl = (path) => {
          if (!path) return '';
          if (path.startsWith('http://') || path.startsWith('https://')) return path;
          const baseUrl = import.meta.env.VITE_API_BASE_URL ? import.meta.env.VITE_API_BASE_URL.replace('/api', '') : 'http://127.0.0.1:8000';
          return `${baseUrl}${path.startsWith('/') ? '' : '/'}${path}`;
        };

        const renderEquationsBlock = () => {
          const eqs = selectedNote.equations_json || [];
          const forms = selectedNote.formulas_json || [];
          if (eqs.length === 0 && forms.length === 0) return null;

          return (
            <div style={{ marginTop: '24px', paddingTop: '20px', borderTop: '2px dashed var(--border-color)' }}>
              <h4 style={{ fontSize: '16px', fontWeight: 800, marginBottom: '14px', color: 'var(--primary)', display: 'flex', alignItems: 'center', gap: '8px' }}>
                🧪 Extracted Chemical Equations & Formulas
              </h4>

              {/* Chemical Equations */}
              {eqs.map((eq, idx) => (
                <div key={eq.id || idx} style={{ backgroundColor: 'var(--bg-secondary)', border: '1px solid var(--border-color)', borderRadius: 'var(--radius-md)', padding: '16px', marginBottom: '16px' }}>
                  <div style={{ fontSize: '12px', fontWeight: 700, textTransform: 'uppercase', color: 'var(--accent-amber)', marginBottom: '8px' }}>
                    {eq.type || 'Equation'} {idx + 1}
                  </div>

                  {/* Original Equation Crop Image */}
                  {eq.image_crop_path && (
                    <div style={{ margin: '8px 0 12px', backgroundColor: '#0f172a', padding: '8px', borderRadius: '6px', textAlign: 'center' }}>
                      <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Original Handwriting Crop:</span>
                      <img src={getImgUrl(eq.image_crop_path)} alt="Equation Crop" style={{ maxHeight: '90px', objectFit: 'contain' }} />
                    </div>
                  )}

                  <div style={{ fontSize: '18px', fontWeight: 700, fontFamily: 'monospace', color: 'var(--text-main)', margin: '6px 0' }}>
                    {eq.display_text || eq.raw_text}
                  </div>

                  {eq.latex && (
                    <div style={{ fontSize: '12px', color: 'var(--text-muted)', backgroundColor: 'var(--bg-primary)', padding: '6px 10px', borderRadius: '4px', marginTop: '6px' }}>
                      LaTeX: <code>{eq.latex}</code>
                    </div>
                  )}
                </div>
              ))}

              {/* Chemical Formula Badges */}
              {forms.length > 0 && (
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '10px', marginTop: '12px' }}>
                  {forms.map((f, fIdx) => (
                    <div key={f.id || fIdx} style={{ backgroundColor: 'rgba(99, 102, 241, 0.1)', border: '1px solid var(--primary)', padding: '6px 12px', borderRadius: '20px', fontSize: '13px', fontWeight: 700, color: 'var(--primary)' }}>
                      {f.display_text || f.raw_text}
                    </div>
                  ))}
                </div>
              )}
            </div>
          );
        };

        return (
          <div className="card" style={{ padding: '32px', minHeight: '400px' }}>
            {activeTab === 'clean' && (
              <div>
                <div 
                  onMouseUp={handleWordClick}
                  style={{ whiteSpace: 'pre-wrap', lineHeight: 1.8, fontSize: '15px', color: 'var(--text-main)', cursor: 'text' }}
                  title="Double-click or select any word to view AI Contextual Meaning"
                >
                  {selectedNote.clean_text || selectedNote.original_ocr_text}
                </div>
                {renderEquationsBlock()}
              </div>
            )}

            {activeTab === 'equations' && (
              <div>
                <h3 style={{ fontSize: '18px', fontWeight: 800, marginBottom: '16px' }}>Extracted Equations & Scientific Notation</h3>
                {renderEquationsBlock() || (
                  <p style={{ color: 'var(--text-muted)' }}>No explicit chemical or mathematical equations detected in this note.</p>
                )}
              </div>
            )}

            {activeTab === 'raw' && (
              <div style={{ fontFamily: 'monospace', whiteSpace: 'pre-wrap', lineHeight: 1.6, fontSize: '14px', color: 'var(--text-muted)' }}>
                {selectedNote.original_ocr_text}
              </div>
            )}

            {activeTab === 'original' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                <h4 style={{ fontSize: '16px', fontWeight: 700 }}>Original Handwritten Scan Pages ({selectedNote.pages?.length || 1})</h4>
                {selectedNote.pages && selectedNote.pages.length > 0 ? (
                  selectedNote.pages.map((p, idx) => (
                    <div key={p.id || idx} style={{ border: '1px solid var(--border-color)', borderRadius: '8px', overflow: 'hidden' }}>
                      <div style={{ padding: '8px 12px', backgroundColor: 'var(--bg-secondary)', fontWeight: 600, fontSize: '13px' }}>Page {p.page_number || idx + 1}</div>
                      <div style={{ backgroundColor: '#0f172a', padding: '16px', textAlign: 'center' }}>
                        <img src={getImgUrl(p.original_image_path || p.processed_image_path)} alt={`Page ${idx + 1}`} style={{ maxWidth: '100%', maxHeight: '500px', objectFit: 'contain' }} />
                      </div>
                    </div>
                  ))
                ) : (
                  <p style={{ color: 'var(--text-muted)' }}>Original scan image previews unavailable.</p>
                )}
              </div>
            )}
          </div>
        );
      })()}

      <TopicExplorationPanel
        isOpen={isExplorationOpen}
        onClose={() => setIsExplorationOpen(false)}
        topic={selectedNote?.topic}
        subject={selectedNote?.subject}
        noteId={selectedNote?.id}
        setActiveTab={setActiveTab}
      />

      {/* Contextual Word Meaning Modal Popup */}
      {(selectedWord || loadingWord) && (
        <div style={{
          position: 'fixed',
          top: 0, left: 0, right: 0, bottom: 0,
          backgroundColor: 'rgba(0, 0, 0, 0.65)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          zIndex: 9999, padding: '20px'
        }}>
          <div className="card" style={{ maxWidth: '520px', width: '100%', padding: '24px', position: 'relative' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
              <span className="badge badge-primary">📖 Contextual Word Meaning</span>
              <button onClick={() => { setSelectedWord(''); setWordMeaning(null); }} className="btn btn-outline" style={{ padding: '4px 10px', fontSize: '12px' }}>✕ Close</button>
            </div>

            <h3 style={{ fontSize: '22px', fontWeight: 800, color: 'var(--primary)', marginBottom: '8px' }}>
              "{selectedWord}"
            </h3>

            {loadingWord ? (
              <p style={{ color: 'var(--text-muted)', padding: '20px 0' }}>Generating AI contextual meaning for "{selectedWord}"...</p>
            ) : wordMeaning ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <div>
                  <h4 style={{ fontSize: '13px', fontWeight: 700, color: 'var(--text-muted)' }}>Meaning:</h4>
                  <p style={{ fontSize: '15px', fontWeight: 600, color: 'var(--text-main)' }}>{wordMeaning.meaning}</p>
                </div>
                {wordMeaning.simple_explanation && (
                  <div>
                    <h4 style={{ fontSize: '13px', fontWeight: 700, color: 'var(--text-muted)' }}>Simple Explanation:</h4>
                    <p style={{ fontSize: '14px', color: 'var(--text-main)' }}>{wordMeaning.simple_explanation}</p>
                  </div>
                )}
                {wordMeaning.example && (
                  <div>
                    <h4 style={{ fontSize: '13px', fontWeight: 700, color: 'var(--text-muted)' }}>Example Sentence:</h4>
                    <p style={{ fontSize: '13px', fontStyle: 'italic', color: 'var(--text-muted)', backgroundColor: 'var(--bg-secondary)', padding: '8px 12px', borderRadius: '6px' }}>
                      "{wordMeaning.example}"
                    </p>
                  </div>
                )}
                <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '8px' }}>
                  <button
                    onClick={async () => {
                      try {
                        await api.saveVocabularyItem({
                          word: selectedWord,
                          meaning: wordMeaning.meaning,
                          simple_explanation: wordMeaning.simple_explanation,
                          example: wordMeaning.example,
                          subject: selectedNote?.subject || 'General',
                          topic: selectedNote?.topic || 'General',
                          source_note_id: selectedNote?.id,
                          source_note_title: selectedNote?.title
                        });
                        alert(`Saved "${selectedWord}" to your Vocabulary Bank!`);
                        setSelectedWord('');
                        setWordMeaning(null);
                      } catch (e) {
                        alert(e.message);
                      }
                    }}
                    className="btn btn-primary"
                    style={{ fontSize: '13px' }}
                  >
                    ⭐ Save to Vocab Bank
                  </button>
                </div>
              </div>
            ) : null}
          </div>
        </div>
      )}
    </div>
  );
}
