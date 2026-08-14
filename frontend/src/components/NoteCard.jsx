import React from 'react';
import { BookOpen, Star, FileText, Sparkles, ArrowRight, Trash2 } from 'lucide-react';

export default function NoteCard({ note, onSelect, onFavoriteToggle, onDelete }) {
  return (
    <div className="card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', position: 'relative' }}>
      <div>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px' }}>
          <span className="badge badge-primary">{note.subject || 'General'}</span>
          <div style={{ display: 'flex', gap: '6px' }}>
            <button
              onClick={(e) => { e.stopPropagation(); onFavoriteToggle && onFavoriteToggle(note.id, !note.is_favorite); }}
              style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: note.is_favorite ? 'var(--accent-amber)' : 'var(--text-muted)' }}
            >
              <Star size={18} fill={note.is_favorite ? 'var(--accent-amber)' : 'none'} />
            </button>
            {onDelete && (
              <button
                onClick={(e) => { e.stopPropagation(); onDelete(note.id); }}
                style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: 'var(--accent-rose)' }}
              >
                <Trash2 size={16} />
              </button>
            )}
          </div>
        </div>

        <h3 style={{ fontSize: '16px', fontWeight: 700, color: 'var(--text-main)', marginBottom: '8px' }}>
          {note.title}
        </h3>

        <p style={{ fontSize: '12px', color: 'var(--text-muted)', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden', marginBottom: '16px' }}>
          {note.clean_text || note.original_ocr_text || 'No text extracted.'}
        </p>
      </div>

      <div style={{ borderTop: '1px solid var(--border-color)', paddingTop: '12px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <span style={{ fontSize: '12px', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '4px' }}>
          <FileText size={14} /> {note.page_count || 1} {note.page_count === 1 ? 'Page' : 'Pages'}
        </span>

        <button
          onClick={() => onSelect(note)}
          className="btn btn-primary"
          style={{ padding: '6px 12px', fontSize: '12px' }}
        >
          View Workspace <ArrowRight size={14} />
        </button>
      </div>
    </div>
  );
}
