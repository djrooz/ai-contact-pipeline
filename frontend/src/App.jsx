import React, { useState } from 'react';
import UploadStep from './components/UploadStep';
import ProgressStep from './components/ProgressStep';
import ResultsStep from './components/ResultsStep';

const STEPS = { UPLOAD: 'upload', PROGRESS: 'progress', RESULTS: 'results' };

export default function App() {
  const [step, setStep] = useState(STEPS.UPLOAD);
  const [jobId, setJobId] = useState(null);
  const [apiKeys, setApiKeys] = useState({ claude: '', apollo: '', proxycurl: '' });
  const [results, setResults] = useState(null);

  const handleUploadComplete = (id, keys) => {
    setJobId(id);
    setApiKeys(keys);
    setStep(STEPS.PROGRESS);
  };

  const handlePipelineComplete = (data) => {
    setResults(data);
    setStep(STEPS.RESULTS);
  };

  const handleReset = () => {
    setStep(STEPS.UPLOAD);
    setJobId(null);
    setResults(null);
  };

  return (
    <div style={styles.container}>
      <header style={styles.header}>
        <div style={styles.headerInner}>
          <div style={styles.logo}>
            <span style={styles.logoIcon}>◈</span>
            <span style={styles.logoText}>AI Contact Search Pipeline</span>
          </div>
          <div style={styles.stepIndicator}>
            {['Upload', 'Processing', 'Results'].map((label, i) => {
              const stepKeys = [STEPS.UPLOAD, STEPS.PROGRESS, STEPS.RESULTS];
              const active = step === stepKeys[i];
              const done = Object.values(STEPS).indexOf(step) > i;
              return (
                <div key={label} style={styles.stepItem}>
                  <div style={{
                    ...styles.stepBadge,
                    background: done ? '#10b981' : active ? '#6366f1' : '#374151',
                    color: done || active ? '#fff' : '#9ca3af',
                  }}>
                    {done ? '✓' : i + 1}
                  </div>
                  <span style={{ ...styles.stepLabel, color: active ? '#e2e8f0' : '#6b7280' }}>
                    {label}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </header>

      <main style={styles.main}>
        {step === STEPS.UPLOAD && (
          <UploadStep onComplete={handleUploadComplete} />
        )}
        {step === STEPS.PROGRESS && (
          <ProgressStep
            jobId={jobId}
            apiKeys={apiKeys}
            onComplete={handlePipelineComplete}
            onError={handleReset}
          />
        )}
        {step === STEPS.RESULTS && (
          <ResultsStep
            jobId={jobId}
            data={results}
            onReset={handleReset}
          />
        )}
      </main>
    </div>
  );
}

const styles = {
  container: { minHeight: '100vh', background: '#0f1117' },
  header: {
    background: '#161b27',
    borderBottom: '1px solid #1e2a3a',
    padding: '0 24px',
    position: 'sticky',
    top: 0,
    zIndex: 100,
  },
  headerInner: {
    maxWidth: 1200,
    margin: '0 auto',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    height: 64,
  },
  logo: { display: 'flex', alignItems: 'center', gap: 10 },
  logoIcon: { fontSize: 22, color: '#6366f1' },
  logoText: { fontSize: 18, fontWeight: 700, color: '#e2e8f0', letterSpacing: '-0.3px' },
  stepIndicator: { display: 'flex', alignItems: 'center', gap: 8 },
  stepItem: { display: 'flex', alignItems: 'center', gap: 6 },
  stepBadge: {
    width: 24, height: 24, borderRadius: '50%',
    display: 'flex', alignItems: 'center', justifyContent: 'center',
    fontSize: 11, fontWeight: 700,
  },
  stepLabel: { fontSize: 13, fontWeight: 500 },
  main: { maxWidth: 1200, margin: '0 auto', padding: '32px 24px' },
};
