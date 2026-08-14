import React, { useState, useEffect } from 'react';
import { History, FileText, CheckCircle2, Clock, Plus } from 'lucide-react';
import { api } from '../services/api';

export default function HistoryPage({ setActiveTab, setSelectedNote }) {
  const [historyItems, setHistoryItems] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadHistory() {
      try {
        const res = await api.getHistory();
        if (res && Array.isArray(res.items)) {
          setHistoryItems(res.items);
        } else if (Array.isArray(res)) {
          setHistoryItems(res);
        }
      } catch (err) {
        console.error('Failed to load history:', err);
      } finally {
        setLoading(false);
      }
    }
    loadHistory();
  }, []);

  const handleOpenNote = async (item) => {
    try {
      const fullNote = await api.getNoteById(item.id);
      if (setSelectedNote) {
        setSelectedNote(fullNote);
      }
      setActiveTab('digital-notes');
    } catch (e) {
      setActiveTab('digital-notes');
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div>
        <h2 style={{ fontSize: '24px', fontWeight: 800 }}>Processing Session History</h2>
        <p style={{ fontSize: '14px', color: 'var(--text-muted)' }}>Timeline of uploaded notes and generated AI study materials</p>
      </div>

      {loading ? (
        <div style={{ padding: '40px', textAlign: 'center' }}>
          <div className="animate-spin" style={{
            width: '32px', height: '32px', border: '3px solid var(--primary-light)',
            borderTopColor: 'var(--primary)', borderRadius: '50%', margin: '0 auto 12px'
          }} />
          <p style={{ fontSize: '13px', color: 'var(--text-muted)' }}>Loading processing history...</p>
        </div>
      ) : historyItems.length > 0 ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {historyItems.map(item => (
            <div key={item.id} className="card" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '16px 24px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                <div style={{ width: '42px', height: '42px', borderRadius: '12px', backgroundColor: 'var(--primary-light)', color: 'var(--primary)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  <FileText size={20} />
                </div>
                <div>
                  <span className="badge badge-primary">{item.subject || 'Subject not identified'}</span>
                  <h4 style={{ fontSize: '16px', fontWeight: 700, marginTop: '2px' }}>{item.title}</h4>
                  <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>{item.pages} Pages • {item.date || 'Recently'}</span>
                </div>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                <span className="badge badge-emerald" style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <CheckCircle2 size={14} /> {item.status || 'Completed'}
                </span>
                <button onClick={() => handleOpenNote(item)} className="btn btn-outline" style={{ fontSize: '13px' }}>
                  Open Note
                </button>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="card" style={{ textAlign: 'center', padding: '48px 24px', backgroundColor: 'var(--bg-secondary)' }}>
          <History size={44} color="var(--primary)" style={{ margin: '0 auto 16px' }} />
          <h3 style={{ fontSize: '18px', fontWeight: 700, marginBottom: '8px' }}>No processing sessions yet.</h3>
          <p style={{ fontSize: '14px', color: 'var(--text-muted)', marginBottom: '20px', maxWidth: '420px', margin: '0 auto 20px' }}>
            Upload or scan your handwritten study notes to start building your digitized processing history.
          </p>
          <button onClick={() => setActiveTab('scanner')} className="btn btn-primary" style={{ padding: '10px 20px' }}>
            <Plus size={16} /> Scan First Note
          </button>
        </div>
      )}
    </div>
  );
}
