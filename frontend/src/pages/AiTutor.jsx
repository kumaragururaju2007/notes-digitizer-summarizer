import React, { useState, useEffect, useRef } from 'react';
import { 
  Bot, Send, User, Sparkles, BookOpen, Layers, HelpCircle, 
  Compass, AlertCircle, ArrowRight, Lightbulb, Zap, Volume2
} from 'lucide-react';
import { api } from '../services/api';
import TopicExplorationPanel from '../components/TopicExplorationPanel';

// Lightweight Markdown Formatter for crisp AI responses
function renderFormattedMessage(text) {
  if (!text) return null;

  const lines = text.split('\n');
  const elements = [];

  lines.forEach((line, index) => {
    let trimmed = line.trim();
    if (!trimmed) {
      elements.push(<div key={index} style={{ height: '6px' }} />);
      return;
    }

    // Headers
    if (trimmed.startsWith('### ')) {
      elements.push(
        <h4 key={index} style={{ fontSize: '15px', fontWeight: 700, margin: '10px 0 6px 0', color: 'var(--primary)' }}>
          {trimmed.replace('### ', '')}
        </h4>
      );
      return;
    }
    if (trimmed.startsWith('## ')) {
      elements.push(
        <h3 key={index} style={{ fontSize: '17px', fontWeight: 800, margin: '12px 0 6px 0', color: 'var(--primary)' }}>
          {trimmed.replace('## ', '')}
        </h3>
      );
      return;
    }

    // Bullet points: '- ' or '* ' or '1. ', '2. ', '3. ', '4. ' etc.
    let isBullet = false;
    let bulletContent = trimmed;

    if (trimmed.startsWith('- ') || trimmed.startsWith('* ')) {
      isBullet = true;
      bulletContent = trimmed.substring(2);
    } else if (/^\d+\.\s/.test(trimmed)) {
      isBullet = true;
      bulletContent = trimmed.replace(/^\d+\.\s/, '');
    }

    // Process inline bolding **text**
    const parts = bulletContent.split(/(\*\*.*?\*\*)/g);
    const renderedParts = parts.map((part, i) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        return <strong key={i} style={{ color: 'var(--text-main)', fontWeight: 700 }}>{part.slice(2, -2)}</strong>;
      }
      return part;
    });

    if (isBullet) {
      elements.push(
        <div key={index} style={{ display: 'flex', gap: '8px', marginLeft: '6px', marginBottom: '6px', alignItems: 'flex-start' }}>
          <span style={{ color: 'var(--primary)', fontWeight: 'bold', lineHeight: 1.5, fontSize: '14px' }}>•</span>
          <div style={{ flex: 1, lineHeight: 1.6 }}>{renderedParts}</div>
        </div>
      );
    } else {
      elements.push(
        <p key={index} style={{ marginBottom: '8px', lineHeight: 1.6 }}>
          {renderedParts}
        </p>
      );
    }
  });

  return elements;
}

export default function AiTutor({ selectedNote, setActiveTab }) {
  const [messages, setMessages] = useState([
    {
      id: 'welcome-1',
      sender: 'ai',
      message: 'Hello! I am your NoteWise AI Tutor.\n\nAsk any question grounded in your uploaded notes or explore concepts step-by-step!',
      context_source: 'NoteWise Tutor System',
      is_note_based: true,
      related_topics: selectedNote?.topic ? [selectedNote.topic, `Applications of ${selectedNote.topic}`, `Key Formulas`] : []
    }
  ]);
  const [inputMessage, setInputMessage] = useState('');
  const [sessionId, setSessionId] = useState(null);
  const [contextScope, setContextScope] = useState('document');
  const [selectedPageNum, setSelectedPageNum] = useState(1);
  const [sending, setSending] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  
  // Topic Exploration Panel modal state
  const [isExplorationOpen, setIsExplorationOpen] = useState(false);
  const [explorationTopic, setExplorationTopic] = useState(selectedNote?.topic || 'Core Principles');

  const chatEndRef = useRef(null);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, sending]);

  const handleSend = async (customText = null) => {
    let textToSend = customText || inputMessage;
    if (!textToSend.trim() || sending) return;

    const userMsg = {
      id: Date.now().toString(),
      sender: 'user',
      message: textToSend,
      context_source: 'User Input',
      is_note_based: true
    };
    setMessages(prev => [...prev, userMsg]);
    if (!customText) setInputMessage('');
    setSending(true);
    setErrorMsg('');

    try {
      const res = await api.sendTutorMessage({
        note_id: selectedNote?.id,
        session_id: sessionId,
        message: textToSend,
        context_scope: contextScope,
        page_number: selectedPageNum
      });

      if (res.session_id) setSessionId(res.session_id);

      setMessages(prev => [...prev, {
        id: res.message_id || Date.now().toString(),
        sender: 'ai',
        message: res.message,
        context_source: res.context_source || 'From your notes',
        is_note_based: res.is_note_based ?? true,
        related_topics: res.related_topics || [selectedNote?.topic || 'Core Principles']
      }]);
    } catch (err) {
      setErrorMsg(err.message || 'AI Tutor failed to respond.');
    } finally {
      setSending(false);
    }
  };

  const openLearnMorePanel = (topicToExplore) => {
    setExplorationTopic(topicToExplore || selectedNote?.topic || 'Core Principles');
    setIsExplorationOpen(true);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: 'calc(100vh - 145px)', maxWidth: '1150px', width: '100%', margin: '0 auto', gap: '14px', boxSizing: 'border-box' }}>
      {/* Top Header Card */}
      <div className="card" style={{ padding: '14px 20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '12px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{ width: '40px', height: '40px', borderRadius: '12px', background: 'linear-gradient(135deg, var(--primary) 0%, #6366F1 100%)', color: '#FFF', display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: 'var(--shadow-sm)' }}>
            <Bot size={22} />
          </div>
          <div>
            <h3 style={{ fontSize: '18px', fontWeight: 800, margin: 0, color: 'var(--text-main)' }}>Personalized AI Tutor</h3>
            <p style={{ fontSize: '12px', color: 'var(--text-muted)', margin: '2px 0 0 0' }}>
              {selectedNote ? `${selectedNote.subject} — ${selectedNote.title}` : 'Grounded Learning Workspace'}
            </p>
          </div>
        </div>

        <button
          onClick={() => openLearnMorePanel(selectedNote?.topic)}
          className="btn btn-secondary"
          style={{ fontSize: '12px', padding: '6px 14px', display: 'flex', alignItems: 'center', gap: '6px' }}
        >
          <Compass size={15} color="var(--primary)" /> Learn More Panel
        </button>
      </div>

      {errorMsg && (
        <div style={{ backgroundColor: 'rgba(239, 68, 68, 0.1)', border: '1px solid var(--accent-rose)', color: 'var(--accent-rose)', padding: '10px 16px', borderRadius: '8px', fontSize: '13px' }}>
          ⚠️ {errorMsg}
        </div>
      )}

      {/* Main Chat Dialogue Scroll Area */}
      <div className="card" style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '16px', padding: '20px', backgroundColor: 'var(--bg-card)', borderRadius: 'var(--radius-lg)' }}>
        {messages.map((m, idx) => (
          <div
            key={idx}
            style={{
              display: 'flex',
              gap: '12px',
              justifyContent: m.sender === 'user' ? 'flex-end' : 'flex-start'
            }}
          >
            {m.sender === 'ai' && (
              <div style={{ width: '36px', height: '36px', borderRadius: '50%', background: 'linear-gradient(135deg, var(--primary) 0%, #6366F1 100%)', color: '#FFF', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '16px', flexShrink: 0, boxShadow: '0 2px 6px rgba(99, 102, 241, 0.2)' }}>
                🤖
              </div>
            )}

            <div
              style={{
                maxWidth: '85%',
                padding: '16px 20px',
                borderRadius: 'var(--radius-lg)',
                backgroundColor: m.sender === 'user' ? 'var(--primary)' : 'var(--bg-secondary)',
                color: m.sender === 'user' ? '#FFF' : 'var(--text-main)',
                border: m.sender === 'user' ? 'none' : '1px solid var(--border-color)',
                fontSize: '14px',
                boxShadow: 'var(--shadow-sm)'
              }}
            >
              <div>
                {m.sender === 'user' ? (
                  <div style={{ whiteSpace: 'pre-wrap', lineHeight: 1.6 }}>{m.message}</div>
                ) : (
                  renderFormattedMessage(m.message)
                )}
              </div>
              
              {m.sender === 'ai' && (
                <>
                  <div style={{ marginTop: '12px', paddingTop: '10px', borderTop: '1px solid var(--border-color)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '12px', color: 'var(--text-muted)' }}>
                    <span style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
                      <Sparkles size={13} color="var(--primary)" />
                      <strong>Source:</strong> {m.context_source || 'From your notes'}
                    </span>

                    <button
                      onClick={() => openLearnMorePanel(selectedNote?.topic)}
                      style={{ background: 'transparent', border: 'none', color: 'var(--primary)', fontWeight: 600, fontSize: '12px', cursor: 'pointer' }}
                    >
                      [Learn More]
                    </button>
                  </div>

                  {m.related_topics && m.related_topics.length > 0 && (
                    <div style={{ marginTop: '10px', display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
                      <span style={{ fontSize: '11px', color: 'var(--text-muted)', fontWeight: 600 }}>Explore Related:</span>
                      {m.related_topics.map((rt, i) => (
                        <button
                          key={i}
                          onClick={() => openLearnMorePanel(rt)}
                          style={{
                            background: 'var(--bg-card)',
                            border: '1px solid var(--border-color)',
                            color: 'var(--primary)',
                            padding: '3px 10px',
                            borderRadius: '12px',
                            fontSize: '11px',
                            cursor: 'pointer',
                            fontWeight: 500,
                            transition: 'all 0.15s ease'
                          }}
                          className="card-hover"
                        >
                          🔗 {rt}
                        </button>
                      ))}
                    </div>
                  )}
                </>
              )}
            </div>

            {m.sender === 'user' && (
              <div style={{ width: '36px', height: '36px', borderRadius: '50%', backgroundColor: 'var(--secondary-light)', color: 'var(--secondary)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '16px', flexShrink: 0 }}>
                🎓
              </div>
            )}
          </div>
        ))}

        {/* Typing indicator */}
        {sending && (
          <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
            <div style={{ width: '36px', height: '36px', borderRadius: '50%', background: 'linear-gradient(135deg, var(--primary) 0%, #6366F1 100%)', color: '#FFF', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '16px' }}>
              🤖
            </div>
            <div style={{ padding: '12px 18px', borderRadius: 'var(--radius-lg)', backgroundColor: 'var(--bg-secondary)', border: '1px solid var(--border-color)', fontSize: '13px', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <div className="animate-spin" style={{ width: '14px', height: '14px', border: '2px solid var(--primary)', borderTopColor: 'transparent', borderRadius: '50%' }} />
              AI Tutor is processing response...
            </div>
          </div>
        )}

        <div ref={chatEndRef} />
      </div>

      {/* Action Shortcut Pills */}
      <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', alignItems: 'center' }}>
        {[
          'Tell me more about this topic',
          'Explain this in more detail',
          'Give me a real-world example',
          'What are the advantages and disadvantages?',
          'What should I learn next?',
          'Explain the advanced concepts'
        ].map((action, idx) => (
          <button
            key={idx}
            disabled={sending}
            onClick={() => handleSend(action)}
            style={{
              fontSize: '12px',
              fontWeight: 500,
              padding: '6px 14px',
              borderRadius: 'var(--radius-full)',
              border: '1px solid var(--border-color)',
              backgroundColor: 'var(--bg-card)',
              color: 'var(--text-main)',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              transition: 'all 0.15s ease',
              boxShadow: '0 1px 3px rgba(0,0,0,0.03)'
            }}
            className="card-hover"
          >
            <Sparkles size={13} color="var(--primary)" /> {action}
          </button>
        ))}
      </div>

      {/* Bottom Input Area */}
      <div style={{
        display: 'flex',
        gap: '10px',
        alignItems: 'center',
        backgroundColor: 'var(--bg-card)',
        padding: '6px 8px 6px 20px',
        borderRadius: 'var(--radius-full)',
        border: '1.5px solid var(--border-color)',
        boxShadow: '0 4px 14px rgba(0,0,0,0.04)'
      }}>
        <input
          type="text"
          placeholder="Ask your AI tutor a question..."
          value={inputMessage}
          disabled={sending}
          onChange={(e) => setInputMessage(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSend()}
          style={{
            flex: 1,
            border: 'none',
            outline: 'none',
            backgroundColor: 'transparent',
            color: 'var(--text-main)',
            fontSize: '14px'
          }}
        />

        <button
          onClick={() => handleSend()}
          disabled={sending || !inputMessage.trim()}
          className="btn btn-primary"
          style={{
            width: '44px',
            height: '44px',
            borderRadius: '50%',
            padding: 0,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            opacity: (!inputMessage.trim() || sending) ? 0.6 : 1,
            transition: 'all 0.2s ease',
            boxShadow: '0 2px 8px rgba(99, 102, 241, 0.3)'
          }}
        >
          <Send size={18} />
        </button>
      </div>

      {/* Topic Exploration Modal */}
      <TopicExplorationPanel
        isOpen={isExplorationOpen}
        onClose={() => setIsExplorationOpen(false)}
        topic={explorationTopic}
        subject={selectedNote?.subject}
        noteId={selectedNote?.id}
        setActiveTab={setActiveTab}
      />
    </div>
  );
}


