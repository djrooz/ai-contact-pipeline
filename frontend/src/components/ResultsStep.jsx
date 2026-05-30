import React, { useState } from 'react';
import axios from 'axios';
import BriefSummary from './BriefSummary';
import SuppressionList from './SuppressionList';
import CompanyGrid from './CompanyGrid';
import ContactTable from './ContactTable';

export default function ResultsStep({ jobId, data, onReset }) {
  const [downloading, setDownloading] = useState(false);
  const [activeTab, setActiveTab] = useState('contacts');

  const { requirements = {}, results = [], companies_processed = 0,
          companies_valid = 0, valid_companies = [], suppressed_companies = [] } = data || {};

  const included = results.filter(c => c.include !== false);

  const handleExport = async () => {
    setDownloading(true);
    try {
      const res = await axios.get(`/api/export/${jobId}`, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement('a');
      a.href = url;
      a.download = `contacts_${jobId.slice(0, 8)}.xlsx`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (e) {
      console.error('Export failed', e);
    } finally {
      setDownloading(false);
    }
  };

  const TABS = [
    { key: 'contacts', label: `Contacts (${included.length})` },
    { key: 'companies', label: `Companies (${companies_valid})` },
    { key: 'suppressed', label: `Suppressed (${suppressed_companies.length})` },
    { key: 'brief', label: 'Brief Summary' },
  ];

  return (
    <div>
      {/* Stats bar */}
      <div style={s.statsBar}>
        {[
          ['Companies Scanned', companies_processed],
          ['Industry Valid', companies_valid],
          ['Contacts Found', results.length],
          ['Shortlist', included.length],
          ['Suppressed', suppressed_companies.length],
        ].map(([label, val]) => (
          <div key={label} style={s.stat}>
            <div style={s.statVal}>{val}</div>
            <div style={s.statLabel}>{label}</div>
          </div>
        ))}
        <button style={{ ...s.exportBtn, opacity: downloading ? 0.7 : 1 }} onClick={handleExport} disabled={downloading}>
          {downloading ? '⟳ Exporting...' : '⬇ Export Excel'}
        </button>
        <button style={s.resetBtn} onClick={onReset}>← New Search</button>
      </div>

      {/* Tabs */}
      <div style={s.tabs}>
        {TABS.map(tab => (
          <button
            key={tab.key}
            style={{ ...s.tab, ...(activeTab === tab.key ? s.tabActive : {}) }}
            onClick={() => setActiveTab(tab.key)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div style={s.tabContent}>
        {activeTab === 'contacts' && <ContactTable contacts={results} />}
        {activeTab === 'companies' && <CompanyGrid companies={valid_companies} />}
        {activeTab === 'suppressed' && <SuppressionList items={suppressed_companies} />}
        {activeTab === 'brief' && <BriefSummary requirements={requirements} />}
      </div>
    </div>
  );
}

const s = {
  statsBar: {
    display: 'flex', alignItems: 'center', gap: 0,
    background: '#161b27', border: '1px solid #1e2a3a', borderRadius: 12,
    padding: '16px 24px', marginBottom: 20,
  },
  stat: { flex: 1, textAlign: 'center', borderRight: '1px solid #1e2a3a', padding: '0 16px' },
  statVal: { fontSize: 28, fontWeight: 800, color: '#6366f1', lineHeight: 1 },
  statLabel: { fontSize: 12, color: '#6b7280', marginTop: 4 },
  exportBtn: {
    marginLeft: 'auto', background: 'linear-gradient(135deg, #059669, #10b981)',
    border: 'none', borderRadius: 8, padding: '10px 20px',
    color: '#fff', fontWeight: 700, fontSize: 13, cursor: 'pointer',
  },
  resetBtn: {
    marginLeft: 10, background: '#1e2a3a', border: '1px solid #2d3a4a',
    borderRadius: 8, padding: '10px 16px', color: '#9ca3af',
    fontSize: 13, cursor: 'pointer',
  },
  tabs: { display: 'flex', gap: 4, marginBottom: 16 },
  tab: {
    background: 'transparent', border: '1px solid #1e2a3a', borderRadius: 8,
    padding: '8px 16px', color: '#6b7280', fontSize: 13, cursor: 'pointer',
  },
  tabActive: { background: '#1e2a3a', color: '#e2e8f0', borderColor: '#3730a3' },
  tabContent: {},
};
