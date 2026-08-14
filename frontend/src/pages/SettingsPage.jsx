import React, { useState } from 'react';
import { Settings, Sun, Moon, Volume2 } from 'lucide-react';
import { useTheme } from '../context/ThemeContext';

export default function SettingsPage() {
  const { theme, toggleTheme } = useTheme();
  const [voiceRate, setVoiceRate] = useState(1.0);

  return (
    <div style={{ maxWidth: '800px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div>
        <h2 style={{ fontSize: '24px', fontWeight: 800 }}>Platform Settings</h2>
        <p style={{ fontSize: '14px', color: 'var(--text-muted)' }}>Configure theme and voice reader preferences</p>
      </div>

      {/* Theme Settings */}
      <div className="card">
        <h4 style={{ fontSize: '16px', fontWeight: 700, marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          {theme === 'dark' ? <Moon size={18} color="var(--primary)" /> : <Sun size={18} color="var(--accent-amber)" />} Theme Appearance
        </h4>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div>
            <p style={{ fontSize: '14px', fontWeight: 600 }}>Active Mode: {theme === 'dark' ? 'Dark Mode (#080B14)' : 'Light Mode (#F7F8FC)'}</p>
            <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>Theme choice automatically persists in your browser.</p>
          </div>
          <button onClick={toggleTheme} className="btn btn-outline">
            Switch to {theme === 'dark' ? 'Light' : 'Dark'} Mode
          </button>
        </div>
      </div>

      {/* Voice Preferences */}
      <div className="card">
        <h4 style={{ fontSize: '16px', fontWeight: 700, marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Volume2 size={18} color="var(--secondary)" /> Voice Reader Settings
        </h4>
        <div>
          <label style={{ fontSize: '13px', fontWeight: 600, display: 'block', marginBottom: '6px' }}>Default Speech Speed ({voiceRate}x)</label>
          <input
            type="range"
            min="0.75"
            max="2.0"
            step="0.25"
            value={voiceRate}
            onChange={(e) => setVoiceRate(Number(e.target.value))}
            style={{ width: '100%' }}
          />
        </div>
      </div>
    </div>
  );
}

