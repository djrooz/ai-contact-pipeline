import React from 'react';

export default function SuppressionList({ items = [] }) {
  if (items.length === 0) {
    return (
      <div style={s.empty}>No companies were suppressed in this run.</div>
    );
  }

  return (
    <div>
      <div style={s.count}>{items.length} companies blocked by suppression engine</div>
      <div style={s.grid}>
        {items.map((item, i) => (
          <div key={i} style={s.card}>
            <div style={s.name}>{item.name}</div>
            <div style={s.reason}>{item.reason}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

const s = {
  count: { fontSize: 13, color: '#6b7280', marginBottom: 12 },
  grid: { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: 10 },
  card: { background: '#161b27', border: '1px solid #2d1515', borderRadius: 8, padding: 14 },
  name: { fontWeight: 600, color: '#fca5a5', fontSize: 13, marginBottom: 4 },
  reason: { fontSize: 12, color: '#6b7280', lineHeight: 1.4 },
  empty: { color: '#4b5563', fontSize: 14, padding: 24, textAlign: 'center' },
};
