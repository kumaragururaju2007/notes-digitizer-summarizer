import React from 'react';

export default function StatCard({ title, value, icon: Icon, color = 'var(--primary)', trend }) {
  return (
    <div className="card" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
      <div>
        <p style={{ fontSize: '13px', color: 'var(--text-muted)', fontWeight: 500 }}>{title}</p>
        <h3 style={{ fontSize: '28px', fontWeight: 800, color: 'var(--text-main)', marginTop: '4px' }}>{value}</h3>
        {trend && (
          <span style={{ fontSize: '11px', color: 'var(--accent-emerald)', fontWeight: 600, marginTop: '2px', display: 'inline-block' }}>
            ↑ {trend}
          </span>
        )}
      </div>
      <div style={{
        width: '48px',
        height: '48px',
        borderRadius: '12px',
        backgroundColor: `${color}20`,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        color: color
      }}>
        {Icon && <Icon size={24} />}
      </div>
    </div>
  );
}
