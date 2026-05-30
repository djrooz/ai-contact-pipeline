import React, { useEffect, useRef, useState } from 'react';
import axios from 'axios';

const STAGES = [
  { key: 'brief_parser', label: 'Brief Parser', icon: '📋' },
  { key: 'suppression', label: 'Suppression Engine', icon: '🛡' },
  { key: 'company_discovery', label: 'Company Discovery', icon: '🔍' },
  { key: 'industry_validator', label: 'Industry Validator', icon: '🏭' },
  { key: 'contact_finder', label: 'Contact Finder', icon: '👤' },
  { key: 'title_qualifier', label: 'Title Qualifier', icon: '✅' },
  { key: 'completed', label: 'Finalizing', icon: '📊' },
];

export default function ProgressStep({ jobId, apiKeys, onComplete, onError }) {
  const [logs, setLogs] = useState([]);
  const [currentStage, setCurrentStage] = useState('');
  const [progress, setProgress] = useState(0);
  const [started, setStarted] = useState(false);
  const [error, setError] = useState('');
  const logsEndRef = useRef(null);
  const esRef = useRef(null);

  useEffect(() => {
    startPipeline();
    return () => { if (esRef.current) esRef.current.close(); };
  }, []);

  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [logs]);

  const startPipeline = async () => {
    try {
      await axios.post('/api/run', {
        job_id: jobId,
        claude_key: apiKeys.claude || undefined,
        apollo_key: apiKeys.apollo || undefined,
        proxycurl_key: apiKeys.proxycurl || undefined,
      });
      setStarted(true);
      connectSSE();
    } catch (e) {
      if (e.response?.status === 409) {
        // Pipeline already running — just connect to the stream
        setStarted(true);
        connectSSE();
        return;
      }
      const msg = e.response?.data?.detail || 'Failed to start pipeline';
      setError(msg);
      addLog('error', msg);
    }
  };

  const connectSSE = () => {
    const backendUrl = process.env.REACT_APP_API_URL || 'http://localhost:8000';
    const es = new EventSource(`${backendUrl}/api/status/${jobId}`);
    esRef.current = es;

    es.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        setCurrentStage(data.stage || '');
        setProgress(data.progress || 0);
        addLog(data.status === 'failed' ? 'error' : 'info', data.message);

        if (data.status === 'completed') {
          es.close();
          fetchResults();
        } else if (data.status === 'failed') {
          es.close();
          setError(data.message);
        }
      } catch (e) {
        console.error('SSE parse error', e);
      }
    };

    es.onerror = () => {
      es.close();
      addLog('warn', 'Connection lost, polling for status...');
      setTimeout(pollStatus, 3000);
    };
  };

  const pollStatus = async () => {
    try {
      const res = await axios.get(`/api/results/${jobId}`);
      if (res.data.status === 'completed') {
        onComplete(res.data);
      } else if (res.data.status === 'failed') {
        setError(res.data.error || 'Pipeline failed');
      } else {
        setTimeout(pollStatus, 3000);
      }
    } catch (e) {
      if (e.response?.status === 202) {
        setTimeout(pollStatus, 3000);
      } else {
        setError('Failed to get pipeline status');
      }
    }
  };

  const fetchResults = async () => {
    try {
      const res = await axios.get(`/api/results/${jobId}`);
      onComplete(res.data);
    } catch (e) {
      setError('Failed to fetch results');
    }
  };

  const addLog = (type, message) => {
    if (!message) return;
    setLogs(prev => [...prev.slice(-199), {
      type,
      message,
      time: new Date().toLocaleTimeString(),
    }]);
  };

  const activeStageIdx = STAGES.findIndex(s => s.key === currentStage);

  return (
    <div style={s.container}>
      {/* Progress Header */}
      <div style={s.header}>
        <div style={s.progressBar}>
          <div style={{ ...s.progressFill, width: `${progress}%` }} />
        </div>
        <div style={s.progressLabel}>{progress}% complete</div>
      </div>

      <div style={s.grid}>
        {/* Stage Indicators */}
        <div style={s.stages}>
          <h3 style={s.sectionTitle}>Pipeline Stages</h3>
          {STAGES.map((stage, idx) => {
            const done = activeStageIdx > idx;
            const active = activeStageIdx === idx;
            return (
              <div key={stage.key} style={{ ...s.stageItem, ...(active ? s.stageActive : {}), ...(done ? s.stageDone : {}) }}>
                <span style={s.stageIcon}>{done ? '✓' : stage.icon}</span>
                <span style={s.stageName}>{stage.label}</span>
                {active && <span style={s.spinner}>⟳</span>}
              </div>
            );
          })}
        </div>

        {/* Live Log */}
        <div style={s.logContainer}>
          <h3 style={s.sectionTitle}>Live Log</h3>
          <div style={s.logBox}>
            {logs.length === 0 && (
              <div style={s.logEmpty}>Waiting for pipeline to start...</div>
            )}
            {logs.map((log, i) => (
              <div key={i} style={{ ...s.logLine, color: log.type === 'error' ? '#f87171' : log.type === 'warn' ? '#fbbf24' : '#a3e6c0' }}>
                <span style={s.logTime}>{log.time}</span>
                <span style={s.logMsg}>{log.message}</span>
              </div>
            ))}
            <div ref={logsEndRef} />
          </div>

          {error && (
            <div style={s.errorBox}>
              <strong>Pipeline Error:</strong> {error}
              <button style={s.retryBtn} onClick={onError}>← Start Over</button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

const s = {
  container: {},
  header: { background: '#161b27', border: '1px solid #1e2a3a', borderRadius: 12, padding: 24, marginBottom: 24 },
  progressBar: { height: 8, background: '#1e2a3a', borderRadius: 4, overflow: 'hidden', marginBottom: 8 },
  progressFill: { height: '100%', background: 'linear-gradient(90deg, #6366f1, #10b981)', borderRadius: 4, transition: 'width 0.5s ease' },
  progressLabel: { fontSize: 13, color: '#9ca3af', textAlign: 'right' },
  grid: { display: 'grid', gridTemplateColumns: '260px 1fr', gap: 24 },
  stages: { background: '#161b27', border: '1px solid #1e2a3a', borderRadius: 12, padding: 20 },
  sectionTitle: { fontSize: 13, fontWeight: 600, color: '#6b7280', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 16 },
  stageItem: {
    display: 'flex', alignItems: 'center', gap: 10,
    padding: '10px 12px', borderRadius: 8, marginBottom: 4,
    color: '#6b7280', fontSize: 13,
  },
  stageActive: { background: '#1a1f35', color: '#818cf8', border: '1px solid #3730a3' },
  stageDone: { color: '#10b981' },
  stageIcon: { fontSize: 16 },
  stageName: { flex: 1 },
  spinner: { animation: 'spin 1s linear infinite', fontSize: 16 },
  logContainer: { background: '#161b27', border: '1px solid #1e2a3a', borderRadius: 12, padding: 20 },
  logBox: { background: '#0f1117', borderRadius: 8, padding: 16, height: 420, overflowY: 'auto', fontFamily: 'monospace', fontSize: 12 },
  logEmpty: { color: '#4b5563' },
  logLine: { display: 'flex', gap: 10, marginBottom: 4, lineHeight: 1.5 },
  logTime: { color: '#4b5563', flexShrink: 0 },
  logMsg: { wordBreak: 'break-word' },
  errorBox: {
    background: '#7f1d1d', border: '1px solid #ef4444', borderRadius: 8,
    padding: 14, color: '#fca5a5', fontSize: 13, marginTop: 16,
    display: 'flex', justifyContent: 'space-between', alignItems: 'center',
  },
  retryBtn: {
    background: '#374151', border: 'none', color: '#e2e8f0',
    padding: '6px 14px', borderRadius: 6, cursor: 'pointer', fontSize: 12,
  },
};
