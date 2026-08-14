import React, { useState, useEffect } from 'react';
import { BookOpen, Search, Plus, Filter, Grid, List, FolderTree, ChevronDown, ChevronRight, FileText } from 'lucide-react';
import NoteCard from '../components/NoteCard';
import { api } from '../services/api';

export default function MyNotes({ setActiveTab, setSelectedNote }) {
  const [notes, setNotes] = useState([]);
  const [subjects, setSubjects] = useState([]);
  const [filterSubject, setFilterSubject] = useState('');
  const [favoritesOnly, setFavoritesOnly] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [viewMode, setViewMode] = useState('tree'); // tree, grid, list
  const [expandedSubjects, setExpandedSubjects] = useState({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchSubjects() {
      try {
        const subjList = await api.getSubjects();
        setSubjects(subjList);
        // Expand all subjects by default
        const initExpanded = {};
        subjList.forEach(s => initExpanded[s] = true);
        setExpandedSubjects(initExpanded);
      } catch (err) {
        console.error(err);
      }
    }
    fetchSubjects();
  }, []);

  useEffect(() => {
    loadNotes();
  }, [filterSubject, favoritesOnly]);

  async function loadNotes() {
    setLoading(true);
    try {
      const res = await api.getNotes(filterSubject, favoritesOnly);
      setNotes(res);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }

  const handleFavoriteToggle = async (id, newFavState) => {
    try {
      await api.updateNote(id, { is_favorite: newFavState });
      setNotes(prev => prev.map(n => n.id === id ? { ...n, is_favorite: newFavState } : n));
    } catch (err) {
      alert(err.message);
    }
  };

  const handleDeleteNote = async (id) => {
    if (!window.confirm('Are you sure you want to delete this note?')) return;
    try {
      await api.deleteNote(id);
      setNotes(prev => prev.filter(n => n.id !== id));
    } catch (err) {
      alert(err.message);
    }
  };

  const toggleSubjectExpand = (subj) => {
    setExpandedSubjects(prev => ({ ...prev, [subj]: !prev[subj] }));
  };

  const filteredNotes = notes.filter(n =>
    n.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
    n.subject.toLowerCase().includes(searchQuery.toLowerCase()) ||
    n.topic.toLowerCase().includes(searchQuery.toLowerCase())
  );

  // Group notes dynamically by Subject -> Topic
  const groupedNotes = filteredNotes.reduce((acc, note) => {
    const subj = note.subject || 'Uncategorized';
    const top = note.topic || 'General';
    if (!acc[subj]) acc[subj] = {};
    if (!acc[subj][top]) acc[subj][top] = [];
    acc[subj][top].push(note);
    return acc;
  }, {});

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div>
          <h2 style={{ fontSize: '24px', fontWeight: 800 }}>My Digital Knowledge Library</h2>
          <p style={{ fontSize: '14px', color: 'var(--text-muted)' }}>Browse all your scanned and digitized notes organized dynamically</p>
        </div>

        <button onClick={() => setActiveTab('scanner')} className="btn btn-primary">
          <Plus size={16} /> Digitize New Notes
        </button>
      </div>

      {/* Filter & View Switcher */}
      <div className="card" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '12px 20px', flexWrap: 'wrap', gap: '12px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <select
            value={filterSubject}
            onChange={(e) => setFilterSubject(e.target.value)}
            style={{ padding: '8px 12px', borderRadius: '6px', border: '1px solid var(--border-color)', backgroundColor: 'var(--bg-secondary)', color: 'var(--text-main)', fontSize: '13px' }}
          >
            <option value="">All Subjects</option>
            {subjects.map(subj => (
              <option key={subj} value={subj}>{subj}</option>
            ))}
          </select>

          <button
            onClick={() => setFavoritesOnly(!favoritesOnly)}
            className={`btn ${favoritesOnly ? 'btn-primary' : 'btn-outline'}`}
            style={{ padding: '6px 12px', fontSize: '13px' }}
          >
            ⭐ Favorites Only
          </button>
        </div>

        <div style={{ display: 'flex', gap: '6px' }}>
          <button
            onClick={() => setViewMode('tree')}
            className={`btn ${viewMode === 'tree' ? 'btn-primary' : 'btn-outline'}`}
            style={{ padding: '6px 10px', fontSize: '13px', display: 'flex', alignItems: 'center', gap: '4px' }}
            title="Dynamic Subject Tree View"
          >
            <FolderTree size={16} /> Tree View
          </button>
          <button
            onClick={() => setViewMode('grid')}
            className={`btn ${viewMode === 'grid' ? 'btn-primary' : 'btn-outline'}`}
            style={{ padding: '6px 10px' }}
            title="Grid View"
          >
            <Grid size={16} />
          </button>
          <button
            onClick={() => setViewMode('list')}
            className={`btn ${viewMode === 'list' ? 'btn-primary' : 'btn-outline'}`}
            style={{ padding: '6px 10px' }}
            title="List View"
          >
            <List size={16} />
          </button>
        </div>
      </div>

      {/* Render Dynamic Tree View */}
      {viewMode === 'tree' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {Object.keys(groupedNotes).length === 0 ? (
            <div className="card" style={{ textAlign: 'center', padding: '60px' }}>
              <BookOpen size={48} color="var(--primary)" style={{ margin: '0 auto 16px' }} />
              <h3>Your knowledge library is empty</h3>
              <p style={{ color: 'var(--text-muted)', marginBottom: '16px' }}>Scan your first notes to build your learning workspace.</p>
              <button onClick={() => setActiveTab('scanner')} className="btn btn-primary">Digitize Notes</button>
            </div>
          ) : (
            Object.entries(groupedNotes).map(([subjectName, topicsMap]) => {
              const isExpanded = expandedSubjects[subjectName] !== false;
              return (
                <div key={subjectName} className="card" style={{ padding: '0', overflow: 'hidden' }}>
                  {/* Subject Folder Header */}
                  <div 
                    onClick={() => toggleSubjectExpand(subjectName)}
                    style={{
                      padding: '16px 20px',
                      backgroundColor: 'var(--bg-secondary)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      cursor: 'pointer',
                      borderBottom: isExpanded ? '1px solid var(--border-color)' : 'none'
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                      {isExpanded ? <ChevronDown size={18} color="var(--primary)" /> : <ChevronRight size={18} color="var(--text-muted)" />}
                      <h3 style={{ fontSize: '16px', fontWeight: 800, color: 'var(--primary)' }}>
                        📂 {subjectName}
                      </h3>
                      <span className="badge badge-primary" style={{ fontSize: '11px' }}>
                        {Object.values(topicsMap).flat().length} notes
                      </span>
                    </div>
                    <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                      {Object.keys(topicsMap).length} topic branches
                    </span>
                  </div>

                  {/* Topics & Notes Children */}
                  {isExpanded && (
                    <div style={{ padding: '16px 20px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
                      {Object.entries(topicsMap).map(([topicName, noteList]) => (
                        <div key={topicName} style={{ borderLeft: '2px solid var(--primary-light)', paddingLeft: '16px' }}>
                          <h4 style={{ fontSize: '14px', fontWeight: 700, color: 'var(--text-main)', marginBottom: '10px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                            🏷️ {topicName}
                          </h4>
                          <div style={{
                            display: 'grid',
                            gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))',
                            gap: '12px'
                          }}>
                            {noteList.map(n => (
                              <NoteCard
                                key={n.id}
                                note={n}
                                onSelect={(note) => {
                                  setSelectedNote(note);
                                  setActiveTab('digital-notes');
                                }}
                                onFavoriteToggle={handleFavoriteToggle}
                                onDelete={handleDeleteNote}
                              />
                            ))}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      )}

      {/* Note Grid */}
      <div style={{
        display: viewMode === 'grid' ? 'grid' : 'flex',
        gridTemplateColumns: viewMode === 'grid' ? 'repeat(auto-fill, minmax(300px, 1fr))' : undefined,
        flexDirection: viewMode === 'list' ? 'column' : undefined,
        gap: '20px'
      }}>
        {filteredNotes.map(n => (
          <NoteCard
            key={n.id}
            note={n}
            onSelect={(note) => {
              setSelectedNote(note);
              setActiveTab('digital-notes');
            }}
            onFavoriteToggle={handleFavoriteToggle}
            onDelete={handleDeleteNote}
          />
        ))}

        {filteredNotes.length === 0 && (
          <div className="card" style={{ textAlign: 'center', padding: '60px', gridColumn: '1 / -1' }}>
            <BookOpen size={48} color="var(--primary)" style={{ margin: '0 auto 16px' }} />
            <h3>Your knowledge library is empty</h3>
            <p style={{ color: 'var(--text-muted)', marginBottom: '16px' }}>Scan your first notes to build your learning workspace.</p>
            <button onClick={() => setActiveTab('scanner')} className="btn btn-primary">Digitize Notes</button>
          </div>
        )}
      </div>
    </div>
  );
}
