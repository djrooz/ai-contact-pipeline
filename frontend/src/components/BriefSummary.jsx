import React from 'react';

function Card({ title, children }) {
  return (
    <div style={s.card}>
      <div style={s.cardTitle}>{title}</div>
      {children}
    </div>
  );
}

function Tags({ items, color = '#1e3a5f', textColor = '#60a5fa' }) {
  if (!items || items.length === 0) return <span style={s.empty}>—</span>;
  return (
    <div style={s.tags}>
      {items.map((item, i) => (
        <span key={i} style={{ ...s.tag, background: color, color: textColor }}>{item}</span>
      ))}
    </div>
  );
}

export default function BriefSummary({ requirements }) {
  if (!requirements) return <div style={s.empty}>No brief data</div>;

  const r = requirements;
  const revenue = r.revenue_min
    ? `$${(r.revenue_min / 1_000_000).toFixed(0)}M+`
    : 'Not specified';

  return (
    <div style={s.grid}>
      <Card title="Geography">
        <Tags items={r.geo} />
        {r.hq_required && <div style={s.note}>HQ must be in target country</div>}
      </Card>

      <Card title="Industry">
        <Tags items={r.industry} color="#064e3b" textColor="#6ee7b7" />
        {r.industry_strict && <div style={s.note}>Strict: industry must be core business</div>}
      </Card>

      <Card title="Revenue Threshold">
        <div style={s.bigVal}>{revenue}</div>
      </Card>

      <Card title="Target Levels">
        <Tags items={r.job_levels} color="#312e81" textColor="#a5b4fc" />
      </Card>

      <Card title="Target Functions">
        <Tags items={r.job_functions} color="#1e2a3a" textColor="#9ca3af" />
      </Card>

      <Card title="Search Parameters">
        <div style={s.paramRow}>
          <span style={s.paramKey}>Contacts per company</span>
          <span style={s.paramVal}>{r.limit_per_company}</span>
        </div>
        <div style={s.paramRow}>
          <span style={s.paramKey}>Target total contacts</span>
          <span style={s.paramVal}>{r.target_count}</span>
        </div>
        {r.deadline && (
          <div style={s.paramRow}>
            <span style={s.paramKey}>Deadline</span>
            <span style={s.paramVal}>{r.deadline}</span>
          </div>
        )}
      </Card>

      {r.exclude_companies && r.exclude_companies.length > 0 && (
        <div style={s.fullWidth}>
          <Card title={`Suppression List (${r.exclude_companies.length} companies)`}>
            <div style={s.supList}>
              {r.exclude_companies.map((c, i) => (
                <span key={i} style={s.supItem}>{c}</span>
              ))}
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}

const s = {
  grid: { display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16 },
  fullWidth: { gridColumn: '1 / -1' },
  card: { background: '#161b27', border: '1px solid #1e2a3a', borderRadius: 10, padding: 20 },
  cardTitle: { fontSize: 11, fontWeight: 700, color: '#6b7280', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 12 },
  tags: { display: 'flex', flexWrap: 'wrap', gap: 6 },
  tag: { padding: '4px 10px', borderRadius: 5, fontSize: 12, fontWeight: 500 },
  note: { fontSize: 11, color: '#6b7280', marginTop: 8 },
  bigVal: { fontSize: 28, fontWeight: 800, color: '#6366f1' },
  paramRow: { display: 'flex', justifyContent: 'space-between', marginBottom: 6 },
  paramKey: { fontSize: 13, color: '#6b7280' },
  paramVal: { fontSize: 13, fontWeight: 600, color: '#e2e8f0' },
  empty: { color: '#4b5563', fontSize: 13 },
  supList: { display: 'flex', flexWrap: 'wrap', gap: 6, maxHeight: 160, overflowY: 'auto' },
  supItem: { background: '#1e2a3a', color: '#9ca3af', padding: '3px 10px', borderRadius: 4, fontSize: 12 },
};
