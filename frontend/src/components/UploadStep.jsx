import React, { useState, useRef } from 'react';
import axios from 'axios';

export default function UploadStep({ onComplete }) {
  const [file, setFile] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [claudeKey, setClaudeKey] = useState('');
  const [apolloKey, setApolloKey] = useState('');
  const [proxycurlKey, setProxycurlKey] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [keyStatus, setKeyStatus] = useState({});
  const fileRef = useRef();

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    const f = e.dataTransfer.files[0];
    if (f && (f.name.endsWith('.xlsx') || f.name.endsWith('.xls'))) {
      setFile(f);
      setError('');
    } else {
      setError('Please upload an Excel file (.xlsx or .xls)');
    }
  };

  const handleFileChange = (e) => {
    const f = e.target.files[0];
    if (f) { setFile(f); setError(''); }
  };

  const validateKeys = async () => {
    if (!claudeKey && !apolloKey) return;
    try {
      const res = await axios.post('/api/validate-key', {
        claude_key: claudeKey || undefined,
        apollo_key: apolloKey || undefined,
      });
      setKeyStatus(res.data);
    } catch (e) {
      console.error('Key validation error', e);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!file) { setError('Please select an Excel brief file'); return; }
    if (!claudeKey) { setError('Claude API key is required'); return; }

    setLoading(true);
    setError('');
    try {
      const form = new FormData();
      form.append('file', file);
      const res = await axios.post('/api/upload', form);
      onComplete(res.data.job_id, { claude: claudeKey, apollo: apolloKey, proxycurl: proxycurlKey });
    } catch (e) {
      setError(e.response?.data?.detail || 'Upload failed');
      setLoading(false);
    }
  };

  return (
    <div style={s.container}>
      <div style={s.card}>
        <h1 style={s.title}>Upload Your Brief</h1>
        <p style={s.subtitle}>
          Upload an Excel file with two sheets: <code style={s.code}>info</code> (search criteria)
          and <code style={s.code}>sup</code> (companies to exclude)
        </p>

        <form onSubmit={handleSubmit}>
          {/* Drop Zone */}
          <div
            style={{ ...s.dropzone, ...(dragging ? s.dropzoneDragging : {}), ...(file ? s.dropzoneHasFile : {}) }}
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            onClick={() => fileRef.current.click()}
          >
            <input ref={fileRef} type="file" accept=".xlsx,.xls" onChange={handleFileChange} style={{ display: 'none' }} />
            {file ? (
              <div style={s.fileInfo}>
                <div style={s.fileIcon}>📊</div>
                <div style={s.fileName}>{file.name}</div>
                <div style={s.fileSize}>{(file.size / 1024).toFixed(1)} KB</div>
                <button type="button" style={s.removeBtn} onClick={(e) => { e.stopPropagation(); setFile(null); }}>
                  ✕ Remove
                </button>
              </div>
            ) : (
              <div style={s.dropPrompt}>
                <div style={s.dropIcon}>⬆</div>
                <div style={s.dropText}>Drag & drop Excel brief here</div>
                <div style={s.dropSubtext}>or click to browse (.xlsx, .xls)</div>
              </div>
            )}
          </div>

          {/* API Keys */}
          <div style={s.keysSection}>
            <h2 style={s.keysTitle}>API Keys</h2>

            <div style={s.keyField}>
              <label style={s.label}>
                Claude API Key <span style={s.required}>*</span>
                {keyStatus.claude && (
                  <span style={{ ...s.keyBadge, background: keyStatus.claude.valid ? '#065f46' : '#7f1d1d' }}>
                    {keyStatus.claude.valid ? '✓ Valid' : '✗ Invalid'}
                  </span>
                )}
              </label>
              <input
                style={s.input}
                type="password"
                placeholder="sk-ant-..."
                value={claudeKey}
                onChange={(e) => setClaudeKey(e.target.value)}
                onBlur={validateKeys}
              />
            </div>

            <div style={s.keyField}>
              <label style={s.label}>
                Apollo.io API Key <span style={s.optional}>(optional — company search)</span>
                {keyStatus.apollo && (
                  <span style={{ ...s.keyBadge, background: keyStatus.apollo.valid ? '#065f46' : '#7f1d1d' }}>
                    {keyStatus.apollo.valid ? '✓ Valid' : '✗ Invalid'}
                  </span>
                )}
              </label>
              <input
                style={s.input}
                type="password"
                placeholder="Apollo API key"
                value={apolloKey}
                onChange={(e) => setApolloKey(e.target.value)}
                onBlur={validateKeys}
              />
            </div>

            <div style={s.keyField}>
              <label style={s.label}>
                Proxycurl API Key <span style={s.optional}>(optional — LinkedIn contacts, $0.01/profile)</span>
              </label>
              <input
                style={s.input}
                type="password"
                placeholder="Proxycurl API key"
                value={proxycurlKey}
                onChange={(e) => setProxycurlKey(e.target.value)}
              />
            </div>
          </div>

          {error && <div style={s.error}>{error}</div>}

          <button type="submit" style={{ ...s.btn, opacity: loading ? 0.7 : 1 }} disabled={loading}>
            {loading ? 'Uploading...' : 'Start Pipeline →'}
          </button>
        </form>
      </div>

      {/* Info Box */}
      <div style={s.infoBox}>
        <h3 style={s.infoTitle}>Pipeline Stages</h3>
        {[
          ['1', 'Brief Parser', 'Claude reads and structures your brief criteria'],
          ['2', 'Suppression Engine', 'Fuzzy matching + corporate graph exclusions'],
          ['3', 'Company Discovery', 'Apollo.io search + curated seeds enriched with Apollo IDs'],
          ['4', 'Industry Validator', 'Website scraping + Claude reasoning (CORE/MIXED/IRRELEVANT)'],
          ['5', 'Contact Finder', 'Apollo → Proxycurl → web scrape + Claude extraction'],
          ['6', 'Title Qualifier', 'Claude validates level and function match'],
          ['7', 'Scorer', 'Relevance score 0–100 per contact'],
          ['8', 'Audit Trail', 'Explanation card for every contact'],
        ].map(([num, name, desc]) => (
          <div key={num} style={s.infoItem}>
            <div style={s.infoNum}>{num}</div>
            <div>
              <div style={s.infoName}>{name}</div>
              <div style={s.infoDesc}>{desc}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

const s = {
  container: { display: 'grid', gridTemplateColumns: '1fr 380px', gap: 24, alignItems: 'start' },
  card: { background: '#161b27', border: '1px solid #1e2a3a', borderRadius: 12, padding: 32 },
  title: { fontSize: 24, fontWeight: 700, color: '#e2e8f0', marginBottom: 8 },
  subtitle: { fontSize: 14, color: '#9ca3af', marginBottom: 28, lineHeight: 1.6 },
  code: { background: '#1e2a3a', padding: '2px 6px', borderRadius: 4, fontFamily: 'monospace', fontSize: 13 },
  dropzone: {
    border: '2px dashed #2d3a4a', borderRadius: 10, padding: 40,
    textAlign: 'center', cursor: 'pointer', marginBottom: 28,
    transition: 'all 0.2s', background: '#0f1117',
  },
  dropzoneDragging: { border: '2px dashed #6366f1', background: '#1a1f35' },
  dropzoneHasFile: { border: '2px solid #10b981', background: '#0a1f18' },
  fileInfo: { display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6 },
  fileIcon: { fontSize: 32 },
  fileName: { fontSize: 15, fontWeight: 600, color: '#10b981' },
  fileSize: { fontSize: 12, color: '#6b7280' },
  removeBtn: { background: '#374151', border: 'none', color: '#9ca3af', padding: '4px 12px', borderRadius: 6, cursor: 'pointer', fontSize: 12, marginTop: 4 },
  dropPrompt: {},
  dropIcon: { fontSize: 36, marginBottom: 12, color: '#4b5563' },
  dropText: { fontSize: 15, color: '#9ca3af', marginBottom: 4 },
  dropSubtext: { fontSize: 13, color: '#4b5563' },
  keysSection: { marginBottom: 24 },
  keysTitle: { fontSize: 15, fontWeight: 600, color: '#e2e8f0', marginBottom: 16 },
  keyField: { marginBottom: 16 },
  label: { display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, color: '#9ca3af', marginBottom: 6, fontWeight: 500 },
  required: { color: '#ef4444' },
  optional: { color: '#4b5563', fontWeight: 400, fontSize: 12 },
  keyBadge: { fontSize: 11, padding: '2px 8px', borderRadius: 4, color: '#fff', fontWeight: 600 },
  input: {
    width: '100%', background: '#0f1117', border: '1px solid #2d3a4a',
    borderRadius: 8, padding: '10px 14px', color: '#e2e8f0', fontSize: 14,
    outline: 'none',
  },
  error: { background: '#7f1d1d', border: '1px solid #ef4444', borderRadius: 8, padding: '10px 14px', color: '#fca5a5', fontSize: 13, marginBottom: 16 },
  btn: {
    width: '100%', background: 'linear-gradient(135deg, #6366f1, #4f46e5)',
    border: 'none', borderRadius: 10, padding: '14px 24px',
    color: '#fff', fontSize: 15, fontWeight: 700, cursor: 'pointer',
  },
  infoBox: { background: '#161b27', border: '1px solid #1e2a3a', borderRadius: 12, padding: 24 },
  infoTitle: { fontSize: 15, fontWeight: 600, color: '#e2e8f0', marginBottom: 16 },
  infoItem: { display: 'flex', gap: 12, marginBottom: 14, alignItems: 'flex-start' },
  infoNum: {
    minWidth: 24, height: 24, background: '#1e2a3a', borderRadius: '50%',
    display: 'flex', alignItems: 'center', justifyContent: 'center',
    fontSize: 11, fontWeight: 700, color: '#6366f1', flexShrink: 0,
  },
  infoName: { fontSize: 13, fontWeight: 600, color: '#e2e8f0', marginBottom: 2 },
  infoDesc: { fontSize: 12, color: '#6b7280', lineHeight: 1.5 },
};
