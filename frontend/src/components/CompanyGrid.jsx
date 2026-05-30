import React, { useState } from 'react';

const VERDICT_STYLE = {
  CORE:       { bg: '#064e3b', text: '#6ee7b7', border: '#065f46' },
  MIXED:      { bg: '#451a03', text: '#fcd34d', border: '#78350f' },
  IRRELEVANT: { bg: '#1f2937', text: '#6b7280', border: '#374151' },
  UNCLEAR:    { bg: '#1f2937', text: '#6b7280', border: '#374151' },
};

function VerdictBadge({ verdict }) {
  const s = VERDICT_STYLE[verdict] || VERDICT_STYLE.UNCLEAR;
  return (
    <span style={{
      background: s.bg, color: s.text, border: `1px solid ${s.border}`,
      padding: '3px 10px', borderRadius: 5, fontSize: 11, fontWeight: 700,
    }}>
      {verdict || '?'}
    </span>
  );
}

function ConfidenceBar({ value }) {
  const pct = Math.round((value || 0) * 100);
  const color = pct >= 80 ? '#10b981' : pct >= 50 ? '#f59e0b' : '#ef4444';
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
      <div style={{ flex: 1, height: 4, background: '#1e2a3a', borderRadius: 2, overflow: 'hidden' }}>
        <div style={{ width: `${pct}%`, height: '100%', background: color, borderRadius: 2 }} />
      </div>
      <span style={{ fontSize: 12, color, fontWeight: 600, minWidth: 34 }}>{pct}%</span>
    </div>
  );
}

export default function CompanyGrid({ companies = [] }) {
  const [filter, setFilter] = useState('all');
  const [search, setSearch] = useState('');

  const filtered = companies.filter(c => {
    const verdict = c.industry_verdict || '';
    if (filter === 'core' && verdict !== 'CORE') return false;
    if (filter === 'mixed' && verdict !== 'MIXED') return false;
    if (search) {
      const q = search.toLowerCase();
      return (c.name || '').toLowerCase().includes(q) ||
             (c.domain || '').toLowerCase().includes(q);
    }
    return true;
  });

  const counts = {
    core: companies.filter(c => c.industry_verdict === 'CORE').length,
    mixed: companies.filter(c => c.industry_verdict === 'MIXED').length,
  };

  if (companies.length === 0) {
    return <div style={s.empty}>No validated companies yet. Run the pipeline first.</div>;
  }

  return (
    <div>
      <div style={s.toolbar}>
        <input
          style={s.search}
          placeholder="Search companies..."
          value={search}
          onChange={e => setSearch(e.target.value)}
        />
        <div style={s.filters}>
          {[
            { key: 'all', label: `All (${companies.length})` },
            { key: 'core', label: `CORE (${counts.core})` },
            { key: 'mixed', label: `MIXED (${counts.mixed})` },
          ].map(f => (
            <button key={f.key}
              style={{ ...s.filterBtn, ...(filter === f.key ? s.filterActive : {}) }}
              onClick={() => setFilter(f.key)}>
              {f.label}
            </button>
          ))}
        </div>
      </div>

      <div style={s.grid}>
        {filtered.map((c, i) => (
          <div key={i} style={{
            ...s.card,
            borderColor: (VERDICT_STYLE[c.industry_verdict] || VERDICT_STYLE.UNCLEAR).border,
          }}>
            <div style={s.cardTop}>
              <div style={s.nameBlock}>
                <div style={s.companyName}>{c.name}</div>
                {c.domain && (
                  <a href={`https://${c.domain}`} target="_blank" rel="noreferrer" style={s.domain}>
                    {c.domain}
                  </a>
                )}
              </div>
              <VerdictBadge verdict={c.industry_verdict} />
            </div>

            <div style={s.confidenceRow}>
              <span style={s.confidenceLabel}>Confidence</span>
              <div style={{ flex: 1 }}>
                <ConfidenceBar value={c.industry_confidence} />
              </div>
            </div>

            {c.core_business && (
              <div style={s.row}>
                <span style={s.label}>Core business</span>
                <span style={s.value}>{c.core_business}</span>
              </div>
            )}

            {c.industry_reason && (
              <div style={s.reason}>{c.industry_reason}</div>
            )}

            <div style={s.meta}>
              {c.hq_country && <span style={s.metaTag}>📍 {c.hq_country}</span>}
              {c.employee_count && <span style={s.metaTag}>👥 {c.employee_count.toLocaleString()}</span>}
              {c.estimated_revenue && <span style={s.metaTag}>💰 {c.estimated_revenue}</span>}
            </div>
          </div>
        ))}
      </div>

      {filtered.length === 0 && (
        <div style={s.empty}>No companies match the filter.</div>
      )}
    </div>
  );
}

const s = {
  toolbar: { display: 'flex', gap: 12, alignItems: 'center', marginBottom: 16 },
  search: {
    flex: 1, background: '#161b27', border: '1px solid #1e2a3a',
    borderRadius: 8, padding: '8px 14px', color: '#e2e8f0', fontSize: 13, outline: 'none',
  },
  filters: { display: 'flex', gap: 4 },
  filterBtn: {
    background: '#161b27', border: '1px solid #1e2a3a', borderRadius: 6,
    padding: '6px 14px', color: '#6b7280', fontSize: 12, cursor: 'pointer',
  },
  filterActive: { background: '#1e2a3a', color: '#e2e8f0', borderColor: '#3730a3' },
  grid: { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(340px, 1fr))', gap: 14 },
  card: {
    background: '#161b27', border: '1px solid #1e2a3a',
    borderRadius: 10, padding: 18,
  },
  cardTop: { display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12, marginBottom: 12 },
  nameBlock: {},
  companyName: { fontWeight: 700, color: '#e2e8f0', fontSize: 15, marginBottom: 3 },
  domain: { fontSize: 11, color: '#6366f1', textDecoration: 'none' },
  confidenceRow: { display: 'flex', alignItems: 'center', gap: 10, marginBottom: 10 },
  confidenceLabel: { fontSize: 11, color: '#6b7280', width: 72, flexShrink: 0 },
  row: { display: 'flex', gap: 8, marginBottom: 6 },
  label: { fontSize: 11, color: '#6b7280', width: 88, flexShrink: 0 },
  value: { fontSize: 12, color: '#9ca3af', flex: 1 },
  reason: {
    fontSize: 12, color: '#9ca3af', lineHeight: 1.5,
    background: '#0f1117', borderRadius: 6, padding: '8px 10px', marginTop: 8,
  },
  meta: { display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 10 },
  metaTag: {
    background: '#1e2a3a', color: '#6b7280', padding: '3px 8px',
    borderRadius: 4, fontSize: 11,
  },
  empty: { color: '#4b5563', fontSize: 14, padding: 40, textAlign: 'center' },
};
