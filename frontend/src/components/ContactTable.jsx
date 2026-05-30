import React, { useState } from 'react';

function ScoreBar({ score }) {
  const color = score >= 80 ? '#10b981' : score >= 60 ? '#f59e0b' : score >= 40 ? '#6366f1' : '#ef4444';
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
      <div style={{ flex: 1, height: 6, background: '#1e2a3a', borderRadius: 3, overflow: 'hidden' }}>
        <div style={{ width: `${score}%`, height: '100%', background: color, borderRadius: 3 }} />
      </div>
      <span style={{ fontSize: 13, fontWeight: 700, color, minWidth: 28 }}>{score}</span>
    </div>
  );
}

function Badge({ text, color = '#1e2a3a', textColor = '#9ca3af' }) {
  return (
    <span style={{ background: color, color: textColor, padding: '2px 8px', borderRadius: 4, fontSize: 11, fontWeight: 600, margin: '2px' }}>
      {text}
    </span>
  );
}

function LevelBadge({ level }) {
  const map = {
    'C-Level': ['#312e81', '#a5b4fc'],
    'VP': ['#1e3a5f', '#60a5fa'],
    'Director': ['#064e3b', '#6ee7b7'],
  };
  const [bg, text] = map[level] || ['#1e2a3a', '#9ca3af'];
  return <Badge text={level} color={bg} textColor={text} />;
}

function AuditModal({ contact, onClose }) {
  const ac = contact.audit_card || {};
  return (
    <div style={ms.overlay} onClick={onClose}>
      <div style={ms.modal} onClick={e => e.stopPropagation()}>
        <div style={ms.header}>
          <h3 style={ms.title}>Audit Trail</h3>
          <button style={ms.close} onClick={onClose}>✕</button>
        </div>

        <div style={ms.section}>
          <div style={ms.sectionTitle}>Contact</div>
          <div style={ms.row}><span style={ms.key}>Name</span><span style={ms.val}>{ac.contact_name}</span></div>
          <div style={ms.row}><span style={ms.key}>Title</span><span style={ms.val}>{ac.contact_title}</span></div>
          <div style={ms.row}><span style={ms.key}>Level</span><span style={ms.val}><LevelBadge level={ac.level} /></span></div>
          <div style={ms.row}><span style={ms.key}>Functions</span><span style={ms.val}>{(ac.functions_matched || []).join(', ') || '—'}</span></div>
          <div style={ms.row}><span style={ms.key}>Score</span><span style={ms.val}><ScoreBar score={ac.score || 0} /></span></div>
        </div>

        <div style={ms.section}>
          <div style={ms.sectionTitle}>Company</div>
          <div style={ms.row}><span style={ms.key}>Name</span><span style={ms.val}>{ac.company}</span></div>
          <div style={ms.row}><span style={ms.key}>Industry</span>
            <span style={ms.val}>
              <Badge
                text={ac.company_verdict}
                color={ac.company_verdict === 'CORE' ? '#064e3b' : ac.company_verdict === 'MIXED' ? '#451a03' : '#1e2a3a'}
                textColor={ac.company_verdict === 'CORE' ? '#6ee7b7' : ac.company_verdict === 'MIXED' ? '#fcd34d' : '#9ca3af'}
              />
              {ac.company_confidence != null && (
                <span style={{ fontSize: 12, color: '#6b7280', marginLeft: 6 }}>
                  {(ac.company_confidence * 100).toFixed(0)}% confidence
                </span>
              )}
            </span>
          </div>
          <div style={ms.row}><span style={ms.key}>Core Business</span><span style={ms.val}>{ac.core_business || '—'}</span></div>
          <div style={ms.row}><span style={ms.key}>Reason</span><span style={ms.val}>{ac.company_reason || '—'}</span></div>
        </div>

        <div style={ms.section}>
          <div style={ms.sectionTitle}>Qualification</div>
          <div style={ms.row}><span style={ms.key}>Suppression</span>
            <span style={ms.val}>
              <Badge
                text={ac.suppression_check || 'PASS'}
                color={ac.suppression_check === 'BLOCKED' ? '#7f1d1d' : '#064e3b'}
                textColor={ac.suppression_check === 'BLOCKED' ? '#fca5a5' : '#6ee7b7'}
              />
            </span>
          </div>
          <div style={ms.row}><span style={ms.key}>Reasoning</span><span style={ms.val}>{ac.qualification_reason || '—'}</span></div>
        </div>

        <div style={ms.explanation}>{ac.explanation}</div>
      </div>
    </div>
  );
}

export default function ContactTable({ contacts }) {
  const [auditContact, setAuditContact] = useState(null);
  const [filter, setFilter] = useState('all');
  const [search, setSearch] = useState('');

  const filtered = contacts.filter(c => {
    if (filter === 'included' && c.include === false) return false;
    if (filter === 'excluded' && c.include !== false) return false;
    if (search) {
      const q = search.toLowerCase();
      return (c.name || '').toLowerCase().includes(q) ||
             (c.title || '').toLowerCase().includes(q) ||
             (c.company_name || '').toLowerCase().includes(q);
    }
    return true;
  });

  return (
    <div>
      <div style={s.toolbar}>
        <input
          style={s.search}
          placeholder="Search contacts..."
          value={search}
          onChange={e => setSearch(e.target.value)}
        />
        <div style={s.filters}>
          {['all', 'included', 'excluded'].map(f => (
            <button key={f} style={{ ...s.filterBtn, ...(filter === f ? s.filterActive : {}) }} onClick={() => setFilter(f)}>
              {f.charAt(0).toUpperCase() + f.slice(1)}
            </button>
          ))}
        </div>
      </div>

      <div style={s.tableWrap}>
        <table style={s.table}>
          <thead>
            <tr>
              {['Score', 'Name & Title', 'Company', 'Level', 'Functions', 'Email', 'Status', 'Audit'].map(h => (
                <th key={h} style={s.th}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 && (
              <tr><td colSpan={8} style={s.empty}>No contacts found</td></tr>
            )}
            {filtered.map((c, i) => {
              const ac = c.audit_card || {};
              const included = c.include !== false;
              return (
                <tr key={i} style={{ ...s.tr, opacity: included ? 1 : 0.5 }}>
                  <td style={s.td}><ScoreBar score={c.score || 0} /></td>
                  <td style={s.td}>
                    <div style={s.contactName}>{c.name}</div>
                    <div style={s.contactTitle}>{c.title}</div>
                    {c.linkedin_url && (
                      <a href={c.linkedin_url} target="_blank" rel="noreferrer" style={s.link}>LinkedIn</a>
                    )}
                  </td>
                  <td style={s.td}>
                    <div style={s.companyName}>{c.company_name}</div>
                    <Badge
                      text={ac.company_verdict || '?'}
                      color={ac.company_verdict === 'CORE' ? '#064e3b' : ac.company_verdict === 'MIXED' ? '#451a03' : '#1e2a3a'}
                      textColor={ac.company_verdict === 'CORE' ? '#6ee7b7' : ac.company_verdict === 'MIXED' ? '#fcd34d' : '#9ca3af'}
                    />
                  </td>
                  <td style={s.td}><LevelBadge level={ac.level || '?'} /></td>
                  <td style={s.td}>
                    {(ac.functions_matched || []).map(f => <Badge key={f} text={f} />)}
                  </td>
                  <td style={s.td}>
                    {c.email ? (
                      <a href={`mailto:${c.email}`} style={s.emailLink}>{c.email}</a>
                    ) : (
                      <span style={s.noEmail}>—</span>
                    )}
                  </td>
                  <td style={s.td}>
                    <Badge
                      text={included ? 'Include' : 'Exclude'}
                      color={included ? '#064e3b' : '#1e2a3a'}
                      textColor={included ? '#6ee7b7' : '#6b7280'}
                    />
                  </td>
                  <td style={s.td}>
                    <button style={s.auditBtn} onClick={() => setAuditContact(c)}>View</button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {auditContact && <AuditModal contact={auditContact} onClose={() => setAuditContact(null)} />}
    </div>
  );
}

const s = {
  toolbar: { display: 'flex', gap: 12, alignItems: 'center', marginBottom: 12 },
  search: {
    flex: 1, background: '#161b27', border: '1px solid #1e2a3a', borderRadius: 8,
    padding: '8px 14px', color: '#e2e8f0', fontSize: 13, outline: 'none',
  },
  filters: { display: 'flex', gap: 4 },
  filterBtn: { background: '#161b27', border: '1px solid #1e2a3a', borderRadius: 6, padding: '6px 14px', color: '#6b7280', fontSize: 12, cursor: 'pointer' },
  filterActive: { background: '#1e2a3a', color: '#e2e8f0', borderColor: '#3730a3' },
  tableWrap: { overflowX: 'auto', borderRadius: 12, border: '1px solid #1e2a3a' },
  table: { width: '100%', borderCollapse: 'collapse', fontSize: 13 },
  th: { background: '#161b27', color: '#6b7280', padding: '12px 16px', textAlign: 'left', fontWeight: 600, fontSize: 11, textTransform: 'uppercase', letterSpacing: '0.05em', borderBottom: '1px solid #1e2a3a', whiteSpace: 'nowrap' },
  tr: { borderBottom: '1px solid #1e2a3a' },
  td: { padding: '12px 16px', verticalAlign: 'middle', background: '#0f1117' },
  contactName: { fontWeight: 600, color: '#e2e8f0', marginBottom: 2 },
  contactTitle: { fontSize: 12, color: '#9ca3af' },
  link: { fontSize: 11, color: '#6366f1', textDecoration: 'none' },
  companyName: { fontWeight: 500, color: '#e2e8f0', marginBottom: 4 },
  emailLink: { color: '#60a5fa', textDecoration: 'none', fontSize: 12 },
  noEmail: { color: '#4b5563' },
  auditBtn: { background: '#1e2a3a', border: '1px solid #2d3a4a', borderRadius: 6, padding: '4px 12px', color: '#9ca3af', fontSize: 12, cursor: 'pointer' },
  empty: { textAlign: 'center', color: '#4b5563', padding: 40 },
};

const ms = {
  overlay: { position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000, padding: 24 },
  modal: { background: '#161b27', border: '1px solid #1e2a3a', borderRadius: 16, padding: 28, width: '100%', maxWidth: 560, maxHeight: '85vh', overflowY: 'auto' },
  header: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 },
  title: { fontSize: 18, fontWeight: 700, color: '#e2e8f0' },
  close: { background: 'transparent', border: 'none', color: '#6b7280', fontSize: 18, cursor: 'pointer' },
  section: { background: '#0f1117', borderRadius: 8, padding: 16, marginBottom: 12 },
  sectionTitle: { fontSize: 11, fontWeight: 700, color: '#6b7280', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 10 },
  row: { display: 'flex', gap: 12, marginBottom: 8, alignItems: 'flex-start' },
  key: { fontSize: 12, color: '#6b7280', width: 100, flexShrink: 0 },
  val: { fontSize: 13, color: '#e2e8f0', flex: 1 },
  explanation: { background: '#1a1f35', border: '1px solid #3730a3', borderRadius: 8, padding: 14, fontSize: 13, color: '#a5b4fc', lineHeight: 1.6 },
};
