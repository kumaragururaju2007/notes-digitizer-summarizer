import React, { useState, useEffect } from 'react';
import { Search, Bell, Sun, Moon, Sparkles, BookOpen, Layers, HelpCircle, X, LogOut, User as UserIcon } from 'lucide-react';
import { useTheme } from '../context/ThemeContext';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';

export default function TopHeader({ activeTab, setActiveTab, pageTitle = 'Dashboard' }) {
  const { theme, toggleTheme } = useTheme();
  const { user, logout } = useAuth();
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState(null);
  const [isSearching, setIsSearching] = useState(false);
  const [showNotifications, setShowNotifications] = useState(false);
  const [showUserMenu, setShowUserMenu] = useState(false);

  useEffect(() => {
    if (!searchQuery.trim()) {
      setSearchResults(null);
      return;
    }
    const timer = setTimeout(async () => {
      setIsSearching(true);
      try {
        const res = await api.search(searchQuery);
        setSearchResults(res);
      } catch (err) {
        console.error(err);
      } finally {
        setIsSearching(false);
      }
    }, 300);
    return () => clearTimeout(timer);
  }, [searchQuery]);

  const notifications = [
    { id: 1, title: 'OCR Processing Completed', desc: 'Handwritten notes processed into digital workspace', time: '10m ago', icon: Sparkles },
    { id: 2, title: 'Flashcards Revision Due', desc: 'Active recall flashcards due for review today', time: '1h ago', icon: Layers },
    { id: 3, title: 'Quiz Performance Report', desc: 'High accuracy score on latest Adaptive Quiz', time: '2h ago', icon: BookOpen }
  ];

  return (
    <header style={{
      height: '70px',
      backgroundColor: 'var(--bg-secondary)',
      borderBottom: '1px solid var(--border-color)',
      padding: '0 32px',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      position: 'sticky',
      top: 0,
      zIndex: 90
    }}>
      {/* Current Page Title */}
      <h1 style={{ fontSize: '20px', fontWeight: 700, color: 'var(--text-main)' }}>
        {pageTitle}
      </h1>

      {/* Center Search Bar */}
      <div style={{ position: 'relative', width: '380px' }}>
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '10px',
          backgroundColor: 'var(--bg-card)',
          border: '1px solid var(--border-color)',
          borderRadius: 'var(--radius-full)',
          padding: '8px 16px',
          transition: 'border-color var(--transition-fast)'
        }}>
          <Search size={18} color="var(--text-muted)" />
          <input
            type="text"
            placeholder="Search notes, summaries, flashcards, questions..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            style={{
              border: 'none',
              background: 'transparent',
              color: 'var(--text-main)',
              fontSize: '13px',
              width: '100%'
            }}
          />
          {searchQuery && (
            <button onClick={() => setSearchQuery('')} style={{ background: 'transparent', border: 'none', color: 'var(--text-muted)' }}>
              <X size={16} />
            </button>
          )}
        </div>

        {/* Global Search Popup Results */}
        {searchResults && (
          <div style={{
            position: 'absolute',
            top: '48px',
            left: 0,
            right: 0,
            backgroundColor: 'var(--bg-card)',
            border: '1px solid var(--border-color)',
            borderRadius: 'var(--radius-md)',
            boxShadow: 'var(--shadow-lg)',
            padding: '16px',
            maxHeight: '400px',
            overflowY: 'auto',
            zIndex: 110
          }}>
            <p style={{ fontSize: '11px', fontWeight: 700, color: 'var(--text-muted)', marginBottom: '8px', textTransform: 'uppercase' }}>
              Search Results for "{searchQuery}"
            </p>

            {searchResults.notes?.length > 0 && (
              <div style={{ marginBottom: '12px' }}>
                <p style={{ fontSize: '12px', fontWeight: 600, color: 'var(--primary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <BookOpen size={14} /> Notes ({searchResults.notes.length})
                </p>
                {searchResults.notes.map(n => (
                  <div
                    key={n.id}
                    onClick={() => { setActiveTab('digital-notes'); setSearchQuery(''); }}
                    style={{ padding: '6px 8px', borderRadius: '6px', cursor: 'pointer', fontSize: '13px', color: 'var(--text-main)' }}
                    className="card-hover"
                  >
                    <strong>{n.title}</strong> — <span style={{ color: 'var(--text-muted)' }}>{n.subject}</span>
                  </div>
                ))}
              </div>
            )}

            {searchResults.flashcards?.length > 0 && (
              <div style={{ marginBottom: '12px' }}>
                <p style={{ fontSize: '12px', fontWeight: 600, color: 'var(--secondary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Layers size={14} /> Flashcards ({searchResults.flashcards.length})
                </p>
                {searchResults.flashcards.map(f => (
                  <div
                    key={f.id}
                    onClick={() => { setActiveTab('flashcards'); setSearchQuery(''); }}
                    style={{ padding: '6px 8px', borderRadius: '6px', cursor: 'pointer', fontSize: '13px', color: 'var(--text-main)' }}
                  >
                    {f.question}
                  </div>
                ))}
              </div>
            )}

            {searchResults.questions?.length > 0 && (
              <div>
                <p style={{ fontSize: '12px', fontWeight: 600, color: 'var(--accent-amber)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <HelpCircle size={14} /> Question Register ({searchResults.questions.length})
                </p>
                {searchResults.questions.map(q => (
                  <div
                    key={q.id}
                    onClick={() => { setActiveTab('questions'); setSearchQuery(''); }}
                    style={{ padding: '6px 8px', borderRadius: '6px', cursor: 'pointer', fontSize: '13px', color: 'var(--text-main)' }}
                  >
                    {q.question_text}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Right Controls */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '16px', position: 'relative' }}>
        {/* Notifications */}
        <button
          onClick={() => setShowNotifications(!showNotifications)}
          style={{
            position: 'relative',
            background: 'var(--bg-card)',
            border: '1px solid var(--border-color)',
            padding: '8px',
            borderRadius: '50%',
            color: 'var(--text-main)',
            cursor: 'pointer'
          }}
        >
          <Bell size={18} />
          <span style={{
            position: 'absolute',
            top: '2px',
            right: '2px',
            width: '8px',
            height: '8px',
            backgroundColor: 'var(--primary)',
            borderRadius: '50%'
          }}></span>
        </button>

        {showNotifications && (
          <div style={{
            position: 'absolute',
            top: '48px',
            right: 0,
            width: '320px',
            backgroundColor: 'var(--bg-card)',
            border: '1px solid var(--border-color)',
            borderRadius: 'var(--radius-lg)',
            boxShadow: 'var(--shadow-lg)',
            padding: '16px',
            zIndex: 110
          }}>
            <h4 style={{ fontSize: '14px', fontWeight: 700, marginBottom: '12px' }}>Notifications</h4>
            {notifications.map(n => {
              const Icon = n.icon;
              return (
                <div key={n.id} style={{ display: 'flex', gap: '12px', marginBottom: '12px', paddingBottom: '8px', borderBottom: '1px solid var(--border-color)' }}>
                  <div style={{ padding: '6px', borderRadius: '6px', backgroundColor: 'var(--primary-light)', color: 'var(--primary)' }}>
                    <Icon size={16} />
                  </div>
                  <div>
                    <p style={{ fontSize: '13px', fontWeight: 600 }}>{n.title}</p>
                    <p style={{ fontSize: '11px', color: 'var(--text-muted)' }}>{n.desc}</p>
                    <span style={{ fontSize: '10px', color: 'var(--text-muted)' }}>{n.time}</span>
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {/* Theme Switcher in Header */}
        <button
          onClick={toggleTheme}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '6px 12px',
            borderRadius: 'var(--radius-full)',
            backgroundColor: 'var(--bg-card)',
            border: '1px solid var(--border-color)',
            fontSize: '13px',
            color: 'var(--text-main)',
            fontWeight: 500,
            cursor: 'pointer'
          }}
        >
          {theme === 'dark' ? <Moon size={16} color="var(--primary)" /> : <Sun size={16} color="var(--accent-amber)" />}
          <span>{theme === 'dark' ? 'Dark' : 'Light'}</span>
        </button>

        {/* User Profile Badge & Dropdown */}
        <div style={{ position: 'relative' }}>
          <button
            onClick={() => setShowUserMenu(!showUserMenu)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              padding: '6px 12px',
              borderRadius: 'var(--radius-full)',
              backgroundColor: 'var(--primary-light)',
              color: 'var(--primary)',
              fontSize: '13px',
              fontWeight: 600,
              border: '1px solid rgba(99, 102, 241, 0.25)',
              cursor: 'pointer'
            }}
          >
            <span>{user?.avatar || '🎓'}</span>
            <span>{user?.name ? user.name.split(' ')[0] : 'Student'}</span>
          </button>

          {showUserMenu && (
            <div style={{
              position: 'absolute',
              top: '48px',
              right: 0,
              width: '240px',
              backgroundColor: 'var(--bg-card)',
              border: '1px solid var(--border-color)',
              borderRadius: 'var(--radius-lg)',
              boxShadow: 'var(--shadow-lg)',
              padding: '16px',
              zIndex: 110
            }}>
              <div style={{ marginBottom: '12px', paddingBottom: '12px', borderBottom: '1px solid var(--border-color)' }}>
                <p style={{ fontSize: '14px', fontWeight: 700, color: 'var(--text-main)' }}>{user?.name || 'Student User'}</p>
                <p style={{ fontSize: '12px', color: 'var(--text-muted)', overflow: 'hidden', textOverflow: 'ellipsis' }}>{user?.email || 'student@notewise.ai'}</p>
                {user?.college && (
                  <p style={{ fontSize: '11px', color: 'var(--primary)', marginTop: '4px', fontWeight: 600 }}>🏛️ {user.college}</p>
                )}
              </div>

              <button
                onClick={() => { setShowUserMenu(false); setActiveTab('settings'); }}
                style={{
                  width: '100%',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  padding: '8px 10px',
                  borderRadius: '6px',
                  backgroundColor: 'transparent',
                  border: 'none',
                  color: 'var(--text-main)',
                  fontSize: '13px',
                  cursor: 'pointer',
                  textAlign: 'left'
                }}
              >
                <UserIcon size={16} /> Account Settings
              </button>

              <button
                onClick={() => { setShowUserMenu(false); logout(); }}
                style={{
                  width: '100%',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  padding: '8px 10px',
                  borderRadius: '6px',
                  backgroundColor: 'rgba(239, 68, 68, 0.1)',
                  border: 'none',
                  color: '#EF4444',
                  fontSize: '13px',
                  fontWeight: 600,
                  cursor: 'pointer',
                  textAlign: 'left',
                  marginTop: '8px'
                }}
              >
                <LogOut size={16} /> Sign Out
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
