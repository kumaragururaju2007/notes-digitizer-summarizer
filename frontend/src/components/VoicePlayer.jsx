import React, { useState, useEffect } from 'react';
import { Play, Pause, RotateCcw, Volume2, FastForward } from 'lucide-react';

export default function VoicePlayer({ payload, title = 'Voice Reader' }) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentSentenceIndex, setCurrentSentenceIndex] = useState(0);
  const [rate, setRate] = useState(1.0);
  const [synth, setSynth] = useState(null);

  const sentences = payload?.sentences || [];

  useEffect(() => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      setSynth(window.speechSynthesis);
    }
  }, []);

  const handlePlay = () => {
    if (!synth || sentences.length === 0) return;

    if (synth.paused) {
      synth.resume();
      setIsPlaying(true);
      return;
    }

    synth.cancel();
    const textToSpeak = sentences.slice(currentSentenceIndex).join('. ');
    const utterance = new SpeechSynthesisUtterance(textToSpeak);
    utterance.rate = rate;

    utterance.onboundary = (event) => {
      if (event.name === 'sentence') {
        setCurrentSentenceIndex(prev => Math.min(sentences.length - 1, prev + 1));
      }
    };

    utterance.onend = () => {
      setIsPlaying(false);
      setCurrentSentenceIndex(0);
    };

    synth.speak(utterance);
    setIsPlaying(true);
  };

  const handlePause = () => {
    if (synth) {
      synth.pause();
      setIsPlaying(false);
    }
  };

  const handleReset = () => {
    if (synth) {
      synth.cancel();
      setIsPlaying(false);
      setCurrentSentenceIndex(0);
    }
  };

  const changeRate = (newRate) => {
    setRate(newRate);
    if (isPlaying) {
      handleReset();
    }
  };

  return (
    <div style={{
      backgroundColor: 'var(--bg-card)',
      border: '1px solid var(--border-color)',
      borderRadius: 'var(--radius-lg)',
      padding: '16px 24px',
      boxShadow: 'var(--shadow-md)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      gap: '20px'
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
        <div style={{
          width: '42px',
          height: '42px',
          borderRadius: '50%',
          backgroundColor: 'var(--primary-light)',
          color: 'var(--primary)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center'
        }}>
          <Volume2 size={20} />
        </div>
        <div>
          <h4 style={{ fontSize: '15px', fontWeight: 700 }}>{title}</h4>
          <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
            Sentence {currentSentenceIndex + 1} of {sentences.length || 1}
          </p>
        </div>
      </div>

      {/* Controls */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        <button
          onClick={isPlaying ? handlePause : handlePlay}
          className="btn btn-primary"
          style={{ width: '40px', height: '40px', borderRadius: '50%', padding: 0 }}
        >
          {isPlaying ? <Pause size={18} /> : <Play size={18} style={{ marginLeft: '2px' }} />}
        </button>

        <button onClick={handleReset} className="btn btn-outline" style={{ padding: '8px' }} title="Reset">
          <RotateCcw size={16} />
        </button>

        {/* Speed selectors */}
        <div style={{ display: 'flex', gap: '4px', backgroundColor: 'var(--bg-secondary)', padding: '4px', borderRadius: 'var(--radius-full)' }}>
          {[0.75, 1.0, 1.25, 1.5, 2.0].map(r => (
            <button
              key={r}
              onClick={() => changeRate(r)}
              style={{
                padding: '4px 8px',
                borderRadius: 'var(--radius-full)',
                fontSize: '11px',
                fontWeight: 600,
                backgroundColor: rate === r ? 'var(--primary)' : 'transparent',
                color: rate === r ? '#FFF' : 'var(--text-muted)'
              }}
            >
              {r}x
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
