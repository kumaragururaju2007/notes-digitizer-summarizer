import React, { useState, useEffect, useRef } from 'react';
import { 
  BookOpen, Sparkles, HelpCircle, Volume2, Globe, Bot, Star, X, 
  Check, ArrowRight, Lightbulb, Zap, Info, Play, MessageSquare
} from 'lucide-react';
import { api } from '../services/api';

export default function WordMeaningPopover({ activeNote, setActiveTab, children }) {
  const [selectedText, setSelectedText] = useState('');
  const [contextSentence, setContextSentence] = useState('');
  const [popoverPos, setPopoverPos] = useState(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [modalTab, setModalTab] = useState('meaning'); // 'meaning' | 'translate'
  
  // Meaning state
  const [loading, setLoading] = useState(false);
  const [wordData, setWordData] = useState(null);
  const [savedSuccess, setSavedSuccess] = useState(false);
  const [selectedLang, setSelectedLang] = useState('Tamil');

  // Translation state (MyMemory Translation API)
  const [availableLangs, setAvailableLangs] = useState([]);
  const [fromLang, setFromLang] = useState('en');
  const [toLang, setToLang] = useState('ta');
  const [translatedText, setTranslatedText] = useState('');
  const [translating, setTranslating] = useState(false);
  const [translateStatusMsg, setTranslateStatusMsg] = useState('');
  const [translateError, setTranslateError] = useState(null);

  const containerRef = useRef(null);

  // Default fallback languages list matching MyMemory API supported languages
  const defaultLangs = [
    { code: 'auto', name: 'Auto Detect' },
    { code: 'en', name: 'English' },
    { code: 'ta', name: 'Tamil' },
    { code: 'hi', name: 'Hindi' },
    { code: 'te', name: 'Telugu' },
    { code: 'kn', name: 'Kannada' },
    { code: 'ml', name: 'Malayalam' },
    { code: 'es', name: 'Spanish' },
    { code: 'fr', name: 'French' },
    { code: 'de', name: 'German' },
    { code: 'ja', name: 'Japanese' },
    { code: 'zh', name: 'Chinese' },
    { code: 'it', name: 'Italian' },
    { code: 'ru', name: 'Russian' },
    { code: 'pt', name: 'Portuguese' },
    { code: 'ar', name: 'Arabic' }
  ];

  // Monitor text selection across document (Translates EXACTLY what the student selects: word, sentence, or paragraph)
  useEffect(() => {
    const handleSelectionChange = () => {
      const selection = window.getSelection();
      if (!selection || selection.isCollapsed) {
        return;
      }

      const text = selection.toString().trim();
      if (text.length >= 2 && text.length <= 2000 && !isModalOpen) {
        try {
          const range = selection.getRangeAt(0);
          const rect = range.getBoundingClientRect();
          
          // Get sentence surrounding selection for contextual explanation only
          const anchorNode = selection.anchorNode;
          let sentence = text;
          if (anchorNode && anchorNode.textContent) {
            const fullText = anchorNode.textContent;
            const idx = fullText.indexOf(text);
            if (idx !== -1) {
              const start = Math.max(0, idx - 80);
              const end = Math.min(fullText.length, idx + text.length + 80);
              sentence = fullText.substring(start, end).trim();
            }
          }

          setSelectedText(text);
          setContextSentence(sentence);
          setPopoverPos({
            top: Math.max(10, rect.top - 50 + window.scrollY),
            left: Math.min(window.innerWidth - 340, Math.max(10, rect.left + rect.width / 2 - 160))
          });
        } catch (e) {
          // Ignore selection positioning errors
        }
      }
    };

    const handleMouseDown = (e) => {
      // Don't close if clicking inside popover or modal
      if (e.target.closest('.word-popover-toolbar') || e.target.closest('.word-explanation-modal')) {
        return;
      }
      setTimeout(() => {
        const selection = window.getSelection();
        if (!selection || selection.isCollapsed) {
          setPopoverPos(null);
        }
      }, 200);
    };

    document.addEventListener('mouseup', handleSelectionChange);
    document.addEventListener('touchend', handleSelectionChange);
    document.addEventListener('mousedown', handleMouseDown);

    return () => {
      document.removeEventListener('mouseup', handleSelectionChange);
      document.removeEventListener('touchend', handleSelectionChange);
      document.removeEventListener('mousedown', handleMouseDown);
    };
  }, [isModalOpen]);

  const handleExplainWord = async (initialAction = 'meaning') => {
    if (!selectedText) return;
    setModalTab('meaning');
    setLoading(true);
    setIsModalOpen(true);
    setPopoverPos(null);
    setSavedSuccess(false);

    try {
      const res = await api.explainWord({
        word: selectedText,
        context_sentence: contextSentence,
        note_id: activeNote ? activeNote.id : null,
        subject: activeNote ? activeNote.subject : 'General',
        topic: activeNote ? activeNote.topic : 'General',
        target_lang: selectedLang
      });
      setWordData(res);
    } catch (err) {
      console.error('Failed to get word meaning:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleOpenTranslate = async () => {
    if (!selectedText) return;
    setModalTab('translate');
    setIsModalOpen(true);
    setPopoverPos(null);
    setTranslateError(null);
    setTranslatedText('');

    // Fetch languages if not loaded
    let langsToUse = availableLangs;
    if (langsToUse.length === 0) {
      try {
        const res = await api.getTranslationLanguages();
        if (Array.isArray(res) && res.length > 0) {
          langsToUse = res;
          setAvailableLangs(res);
        } else {
          langsToUse = defaultLangs;
          setAvailableLangs(defaultLangs);
        }
      } catch (e) {
        langsToUse = defaultLangs;
        setAvailableLangs(defaultLangs);
      }
    }

    // Trigger translation of EXACT selected text
    executeTranslation(fromLang, toLang);
  };

  const executeTranslation = async (src = fromLang, tgt = toLang) => {
    if (!selectedText || !selectedText.trim()) {
      setTranslateError("Please select some text to translate.");
      return;
    }

    if (src !== 'auto' && src.toLowerCase() === tgt.toLowerCase()) {
      setTranslateError("Source and target languages are the same.");
      setTranslatedText('');
      setTranslateStatusMsg('');
      return;
    }

    setTranslating(true);
    setTranslateError(null);
    setTranslateStatusMsg('Translating...');

    try {
      const res = await api.translateText({
        text: selectedText,
        source: src,
        target: tgt
      });
      setTranslatedText(res.translated_text);
      setTranslateStatusMsg('Translation complete.');
    } catch (err) {
      console.error('Translation failed:', err);
      setTranslateError(err.message || 'Translation service is temporarily unavailable.');
      setTranslateStatusMsg('');
    } finally {
      setTranslating(false);
    }
  };

  const handleSpeech = (text) => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel(); // stop current speech
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = 0.9;
      utterance.pitch = 1.0;
      window.speechSynthesis.speak(utterance);
    }
  };

  const handleSaveToVocabulary = async () => {
    if (!wordData) return;
    try {
      await api.saveVocabulary({
        word: wordData.word,
        meaning: wordData.meaning,
        simple_explanation: wordData.simple_explanation,
        contextual_meaning: wordData.contextual_meaning,
        example: wordData.example,
        pronunciation_text: wordData.pronunciation_text,
        subject: wordData.subject,
        topic: wordData.topic,
        context_sentence: wordData.context_sentence,
        from_note_definition: wordData.from_note_definition,
        ai_explanation: wordData.ai_explanation,
        source_note_id: activeNote ? activeNote.id : null,
        source_note_title: activeNote ? activeNote.title : null,
        translations_json: wordData.translations_json
      });
      setSavedSuccess(true);
      setTimeout(() => setSavedSuccess(false), 3000);
    } catch (err) {
      console.error('Failed to save vocabulary:', err);
    }
  };

  const handleAskTutor = () => {
    if (setActiveTab) {
      setIsModalOpen(false);
      setActiveTab('tutor');
    }
  };

  const languages = [
    'Tamil', 'Hindi', 'Malayalam', 'Telugu', 'Spanish', 'French', 'German', 'Japanese'
  ];

  const langsList = availableLangs.length > 0 ? availableLangs : defaultLangs;

  return (
    <div ref={containerRef} style={{ position: 'relative', width: '100%', minHeight: '100%' }}>
      {children}

      {/* Floating Selection Toolbar (Requirement 8: Meaning | Translate | Explain) */}
      {popoverPos && !isModalOpen && (
        <div 
          className="word-popover-toolbar animate-fade-in"
          style={{
            position: 'fixed',
            top: popoverPos.top,
            left: popoverPos.left,
            zIndex: 9999,
            backgroundColor: 'var(--bg-card)',
            color: 'var(--text-main)',
            border: '1px solid var(--border-color)',
            boxShadow: 'var(--shadow-lg)',
            borderRadius: '24px',
            padding: '4px 8px',
            display: 'flex',
            alignItems: 'center',
            gap: '4px',
            backdropFilter: 'blur(12px)',
            cursor: 'pointer'
          }}
        >
          <button
            onClick={() => handleExplainWord('meaning')}
            style={{
              background: 'linear-gradient(135deg, var(--primary) 0%, #4F46E5 100%)',
              color: '#FFF',
              border: 'none',
              borderRadius: '16px',
              padding: '6px 12px',
              fontSize: '12px',
              fontWeight: 600,
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              cursor: 'pointer'
            }}
          >
            <BookOpen size={14} /> Meaning
          </button>

          <button
            onClick={handleOpenTranslate}
            style={{
              background: 'linear-gradient(135deg, #10B981 0%, #059669 100%)',
              color: '#FFF',
              border: 'none',
              borderRadius: '16px',
              padding: '6px 12px',
              fontSize: '12px',
              fontWeight: 600,
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              cursor: 'pointer'
            }}
          >
            <Globe size={14} /> Translate
          </button>
          
          <button
            onClick={() => handleExplainWord('simple')}
            style={{
              background: 'transparent',
              border: 'none',
              color: 'var(--text-muted)',
              padding: '6px 10px',
              borderRadius: '12px',
              cursor: 'pointer',
              fontSize: '12px',
              fontWeight: 500,
              display: 'flex',
              alignItems: 'center',
              gap: '4px'
            }}
          >
            <Sparkles size={14} color="var(--accent-amber)" /> Explain
          </button>

          <button
            onClick={() => handleSpeech(selectedText)}
            style={{
              background: 'transparent',
              border: 'none',
              color: 'var(--text-muted)',
              padding: '6px 8px',
              borderRadius: '12px',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center'
            }}
            title="Pronounce"
          >
            <Volume2 size={16} />
          </button>
        </div>
      )}

      {/* Detailed Action Modal */}
      {isModalOpen && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          backgroundColor: 'rgba(15, 23, 42, 0.65)',
          backdropFilter: 'blur(6px)',
          zIndex: 10000,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '20px'
        }} className="animate-fade-in">
          <div className="word-explanation-modal" style={{
            backgroundColor: 'var(--bg-card)',
            border: '1px solid var(--border-color)',
            borderRadius: 'var(--radius-xl)',
            boxShadow: 'var(--shadow-xl)',
            width: '100%',
            maxWidth: '620px',
            maxHeight: '88vh',
            overflowY: 'auto',
            display: 'flex',
            flexDirection: 'column'
          }}>
            {/* Modal Header with Tabs */}
            <div style={{
              padding: '16px 24px',
              borderBottom: '1px solid var(--border-color)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              background: 'var(--bg-secondary)'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                <button
                  onClick={() => setModalTab('translate')}
                  style={{
                    background: modalTab === 'translate' ? 'var(--primary-light)' : 'transparent',
                    color: modalTab === 'translate' ? 'var(--primary)' : 'var(--text-muted)',
                    border: 'none',
                    borderRadius: '8px',
                    padding: '6px 12px',
                    fontWeight: 700,
                    fontSize: '14px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    cursor: 'pointer'
                  }}
                >
                  <Globe size={16} /> Translate
                </button>

                <button
                  onClick={() => handleExplainWord('meaning')}
                  style={{
                    background: modalTab === 'meaning' ? 'var(--primary-light)' : 'transparent',
                    color: modalTab === 'meaning' ? 'var(--primary)' : 'var(--text-muted)',
                    border: 'none',
                    borderRadius: '8px',
                    padding: '6px 12px',
                    fontWeight: 700,
                    fontSize: '14px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    cursor: 'pointer'
                  }}
                >
                  <BookOpen size={16} /> Meaning & Explanation
                </button>
              </div>

              <button
                onClick={() => setIsModalOpen(false)}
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

            {/* Modal Body */}
            {modalTab === 'translate' ? (
              /* Translate Modal View (Requirement 8) */
              <div style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '20px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--primary)', fontWeight: 700, fontSize: '15px' }}>
                  <Globe size={18} /> Hugging Face Translation Engine
                </div>

                <div>
                  <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '6px' }}>
                    Selected text:
                  </label>
                  <div style={{
                    padding: '12px 16px',
                    borderRadius: 'var(--radius-md)',
                    backgroundColor: 'var(--bg-secondary)',
                    fontSize: '14px',
                    color: 'var(--text-main)',
                    maxHeight: '140px',
                    overflowY: 'auto',
                    border: '1px solid var(--border-color)',
                    whiteSpace: 'pre-wrap',
                    fontFamily: 'inherit'
                  }}>
                    {selectedText}
                  </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                  <div>
                    <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '6px' }}>
                      From:
                    </label>
                    <select
                      value={fromLang}
                      onChange={(e) => {
                        setFromLang(e.target.value);
                        executeTranslation(e.target.value, toLang);
                      }}
                      className="select-input"
                      style={{ width: '100%', padding: '10px 12px', borderRadius: '8px', fontSize: '13px' }}
                    >
                      <option value="auto">Auto Detect</option>
                      {langsList.filter(l => l.code !== 'auto').map(l => (
                        <option key={l.code} value={l.code}>{l.name}</option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-muted)', display: 'block', marginBottom: '6px' }}>
                      To:
                    </label>
                    <select
                      value={toLang}
                      onChange={(e) => {
                        setToLang(e.target.value);
                        executeTranslation(fromLang, e.target.value);
                      }}
                      className="select-input"
                      style={{ width: '100%', padding: '10px 12px', borderRadius: '8px', fontSize: '13px' }}
                    >
                      {langsList.filter(l => l.code !== 'auto').map(l => (
                        <option key={l.code} value={l.code}>{l.name}</option>
                      ))}
                    </select>
                  </div>
                </div>

                <button
                  onClick={() => executeTranslation(fromLang, toLang)}
                  disabled={translating}
                  className="btn btn-primary"
                  style={{ width: '100%', padding: '12px 16px', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px', fontSize: '14px' }}
                >
                  {translating ? <div className="animate-spin" style={{ width: '16px', height: '16px', border: '2px solid #FFF', borderTopColor: 'transparent', borderRadius: '50%' }} /> : <Globe size={18} />}
                  {translating ? 'Translating...' : 'Translate'}
                </button>

                {translateStatusMsg && (
                  <div style={{ fontSize: '12px', color: translating ? 'var(--accent-blue)' : 'var(--accent-emerald)', fontWeight: 600, textAlign: 'center' }}>
                    {translateStatusMsg}
                  </div>
                )}

                {translateError ? (
                  <div style={{
                    padding: '14px 18px',
                    borderRadius: 'var(--radius-md)',
                    backgroundColor: 'rgba(239, 68, 68, 0.1)',
                    border: '1px solid rgba(239, 68, 68, 0.3)',
                    color: 'var(--accent-rose)',
                    fontSize: '13px',
                    lineHeight: 1.5
                  }}>
                    <strong>Error:</strong> {translateError}
                  </div>
                ) : translatedText ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    <label style={{ fontSize: '12px', fontWeight: 600, color: 'var(--text-muted)' }}>
                      Translation:
                    </label>
                    <div style={{
                      padding: '16px 20px',
                      borderRadius: 'var(--radius-md)',
                      backgroundColor: 'var(--bg-secondary)',
                      borderLeft: '4px solid var(--primary)',
                      fontSize: '16px',
                      fontWeight: 600,
                      color: 'var(--text-main)',
                      lineHeight: 1.6,
                      whiteSpace: 'pre-wrap'
                    }}>
                      {translatedText}
                    </div>
                  </div>
                ) : null}
              </div>
            ) : (
              /* Meaning & Explanation View */
              <div style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '20px' }}>
                {loading ? (
                  <div style={{ padding: '40px', textAlign: 'center' }}>
                    <div className="animate-spin" style={{
                      width: '36px', height: '36px', border: '3px solid var(--primary-light)',
                      borderTopColor: 'var(--primary)', borderRadius: '50%', margin: '0 auto 16px'
                    }} />
                    <p style={{ color: 'var(--text-muted)', fontSize: '14px' }}>
                      Analyzing subject context & note definitions for <strong>"{selectedText}"</strong>...
                    </p>
                  </div>
                ) : wordData ? (
                  <>
                    {/* From Your Notes */}
                    {wordData.from_note_definition ? (
                      <div style={{
                        backgroundColor: 'rgba(16, 185, 129, 0.08)',
                        border: '1.5px solid var(--accent-emerald)',
                        borderRadius: 'var(--radius-md)',
                        padding: '16px 18px'
                      }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--accent-emerald)', fontWeight: 700, fontSize: '13px', marginBottom: '6px' }}>
                          <BookOpen size={16} /> From Your Scanned Notes
                        </div>
                        <p style={{ fontSize: '14px', lineHeight: 1.6, color: 'var(--text-main)', fontStyle: 'italic' }}>
                          "{wordData.from_note_definition}"
                        </p>
                      </div>
                    ) : (
                      <div style={{
                        backgroundColor: 'var(--bg-secondary)',
                        borderRadius: 'var(--radius-md)',
                        padding: '12px 16px',
                        fontSize: '12px',
                        color: 'var(--text-muted)',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px'
                      }}>
                        <Info size={14} color="var(--primary)" />
                        <span>Note check complete: No direct definition string found in scanned page. Below is the subject-aware AI explanation.</span>
                      </div>
                    )}

                    {/* Contextual Meaning */}
                    <div>
                      <h4 style={{ fontSize: '13px', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.5px', color: 'var(--primary)', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <Sparkles size={14} /> Contextual Meaning
                      </h4>
                      <p style={{ fontSize: '15px', lineHeight: 1.6, color: 'var(--text-main)', fontWeight: 500 }}>
                        {wordData.meaning}
                      </p>
                    </div>

                    {/* Simple Explanation */}
                    {wordData.simple_explanation && (
                      <div style={{ backgroundColor: 'var(--bg-card-hover)', borderRadius: 'var(--radius-md)', padding: '16px' }}>
                        <h4 style={{ fontSize: '13px', fontWeight: 700, color: 'var(--accent-amber)', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                          <Lightbulb size={16} /> Simple Explanation (Analogy)
                        </h4>
                        <p style={{ fontSize: '14px', lineHeight: 1.6, color: 'var(--text-main)' }}>
                          {wordData.simple_explanation}
                        </p>
                      </div>
                    )}

                    {/* Subject Example */}
                    {wordData.example && (
                      <div>
                        <h4 style={{ fontSize: '13px', fontWeight: 700, color: 'var(--secondary)', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                          <Zap size={14} /> {wordData.subject} Example
                        </h4>
                        <div style={{ padding: '12px 16px', borderLeft: '3px solid var(--secondary)', backgroundColor: 'var(--bg-secondary)', borderRadius: '0 8px 8px 0', fontSize: '14px', color: 'var(--text-main)' }}>
                          {wordData.example}
                        </div>
                      </div>
                    )}

                    {/* Context Sentence */}
                    {wordData.context_sentence && (
                      <div style={{ fontSize: '12px', color: 'var(--text-muted)', fontStyle: 'italic', borderTop: '1px dashed var(--border-color)', paddingTop: '12px' }}>
                        <strong>Source Context:</strong> "{wordData.context_sentence}"
                      </div>
                    )}
                  </>
                ) : null}
              </div>
            )}

            {/* Modal Footer Actions */}
            <div style={{
              padding: '16px 24px',
              borderTop: '1px solid var(--border-color)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              backgroundColor: 'var(--bg-secondary)'
            }}>
              <button
                onClick={handleAskTutor}
                className="btn btn-secondary"
                style={{ fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}
              >
                <Bot size={16} /> Ask AI Tutor about "{selectedText.length > 20 ? selectedText.substring(0, 20) + '...' : selectedText}"
              </button>

              {modalTab === 'meaning' && wordData && (
                <button
                  onClick={handleSaveToVocabulary}
                  className="btn btn-primary"
                  disabled={savedSuccess}
                  style={{ fontSize: '13px', display: 'flex', alignItems: 'center', gap: '6px' }}
                >
                  {savedSuccess ? (
                    <>
                      <Check size={16} /> Saved to Vocabulary!
                    </>
                  ) : (
                    <>
                      <Star size={16} /> Add to My Vocabulary
                    </>
                  )}
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
