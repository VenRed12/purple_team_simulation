import { useState, useEffect, useCallback } from 'react';
import { api } from '../api';
import type { RunSummary, RunDetail, HeatmapEntry } from '../api';
import MetricsRow from '../components/MetricsRow';
import KillChainView from '../components/KillChainView';
import AttckHeatmap from '../components/AttckHeatmap';
import MitigationCards from '../components/MitigationCards';

function timeAgo(iso: string | null): string {
  if (!iso) return '—';
  const diff = Date.now() - new Date(iso).getTime();
  const s = Math.floor(diff / 1000);
  if (s < 60)  return `${s}s ago`;
  if (s < 3600) return `${Math.floor(s/60)}m ago`;
  return `${Math.floor(s/3600)}h ago`;
}

export default function Dashboard() {
  const [runs, setRuns]           = useState<RunSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [run, setRun]             = useState<RunDetail | null>(null);
  const [heatmap, setHeatmap]     = useState<HeatmapEntry[]>([]);
  const [triggering, setTriggering] = useState(false);
  const [loadingRun, setLoadingRun] = useState(false);
  const [error, setError]         = useState<string | null>(null);

  const loadRuns = useCallback(async () => {
    try {
      const data = await api.getRuns();
      setRuns(data);
      // If the selected run is now completed, stop polling
      if (selectedId) {
        const current = data.find(r => r.id === selectedId);
        if (current && current.status !== 'running') {
          // refresh the run detail
          const detail = await api.getRun(selectedId);
          setRun(detail);
        }
      }
    } catch (e) {
      // silently fail on background polls
    }
  }, [selectedId]);

  // Load runs on mount and poll every 3s (to catch when a triggered run completes)
  useEffect(() => {
    loadRuns();
    api.heatmap().then(setHeatmap).catch(() => {});
    const interval = setInterval(() => {
      loadRuns();
      api.heatmap().then(setHeatmap).catch(() => {});
    }, 3000);
    return () => clearInterval(interval);
  }, [loadRuns]);

  // Load run detail when selection changes
  useEffect(() => {
    if (!selectedId) { setRun(null); return; }
    setLoadingRun(true);
    api.getRun(selectedId)
      .then(setRun)
      .catch(e => setError(String(e)))
      .finally(() => setLoadingRun(false));
  }, [selectedId]);

  // Auto-select the latest run if none selected
  useEffect(() => {
    if (!selectedId && runs.length > 0) {
      setSelectedId(runs[0].id);
    }
  }, [runs, selectedId]);

  async function handleTrigger() {
    setTriggering(true);
    setError(null);
    try {
      await api.trigger();
      // Brief pause then reload runs list
      setTimeout(loadRuns, 800);
    } catch (e: any) {
      setError(`Failed to trigger: ${e.message}`);
    } finally {
      setTriggering(false);
    }
  }

  const selectedRunMeta = runs.find(r => r.id === selectedId);
  const isRunning = selectedRunMeta?.status === 'running';

  return (
    <div className="app-shell">
      {/* ── Header ──────────────────────────────────────── */}
      <header className="header">
        <div className="header-logo">
          <div className="logo-icon">⚡</div>
          <div>
            <div className="logo-title">ATT&CK SIM PLATFORM</div>
            <div className="logo-sub">Adversary Emulation · Purple Team</div>
          </div>
        </div>
        <div className="header-right">
          <div className="target-badge">
            <div className="dot" />
            juice-shop:3000
          </div>
          <button
            className="btn btn-primary"
            onClick={handleTrigger}
            disabled={triggering}
          >
            {triggering ? <span className="spinner" /> : '▶'}
            {triggering ? 'Triggering…' : 'Run Campaign'}
          </button>
        </div>
      </header>

      {/* ── Sidebar ─────────────────────────────────────── */}
      <aside className="sidebar">
        <div className="sidebar-header">
          <h3>Campaign Runs</h3>
          <span style={{ fontFamily: 'var(--font-mono)', fontSize: 11, color: 'var(--text-muted)' }}>
            {runs.length}
          </span>
        </div>
        <div className="sidebar-runs">
          {runs.length === 0 && (
            <div style={{ padding: 16, fontSize: 12, color: 'var(--text-muted)' }}>
              No runs yet. Click "Run Campaign" to start.
            </div>
          )}
          {runs.map(r => (
            <div
              key={r.id}
              className={`run-item ${selectedId === r.id ? 'active' : ''}`}
              onClick={() => setSelectedId(r.id)}
            >
              <div className="run-item-id">#{r.id.slice(0, 8)}</div>
              <div className="run-item-meta">
                <span>{timeAgo(r.started_at)}</span>
                <span className={`run-status ${r.status}`}>{r.status}</span>
              </div>
              <div style={{ marginTop: 4, fontSize: 11, color: 'var(--text-muted)' }}>
                {r.success_count}/{r.technique_count} succeeded
              </div>
            </div>
          ))}
        </div>
      </aside>

      {/* ── Main ────────────────────────────────────────── */}
      <main className="main-content">
        {error && (
          <div style={{
            background: 'var(--fail-dim)', border: '1px solid var(--fail)',
            borderRadius: 6, padding: '10px 16px', fontSize: 13, color: 'var(--fail)',
          }}>
            {error}
          </div>
        )}

        {!selectedId && (
          <div className="empty-state">
            <div className="empty-icon">🎯</div>
            <h2>No run selected</h2>
            <p>Click "Run Campaign" to execute the ATT&CK-mapped attack chain against Juice Shop,
               or select a past run from the sidebar.</p>
            <button className="btn btn-primary" onClick={handleTrigger} disabled={triggering}>
              {triggering ? 'Triggering…' : '▶ Run Campaign'}
            </button>
          </div>
        )}

        {selectedId && loadingRun && (
          <div className="empty-state">
            <div className="spinner" style={{ width: 32, height: 32, borderWidth: 3 }} />
            <p>Loading run…</p>
          </div>
        )}

        {selectedId && !loadingRun && run && (
          <>
            {/* Run header */}
            <div className="run-header">
              <div className="run-header-left">
                <h2>Run #{run.id.slice(0, 8)}</h2>
                <div className="run-sub">
                  {run.started_at ? new Date(run.started_at).toLocaleString() : '—'}
                  {' · '}{run.target_url}
                </div>
              </div>
              <span className={`run-status ${run.status}`} style={{ fontSize: 12, padding: '4px 10px' }}>
                {run.status.toUpperCase()}
              </span>
            </div>

            {isRunning && (
              <div className="run-running-banner">
                <span className="spinner" />
                Attack campaign running — auto-refreshing…
              </div>
            )}

            {/* Metrics */}
            <MetricsRow run={run} />

            {/* Kill Chain */}
            <div className="card">
              <div className="card-title">Attack Kill Chain</div>
              <KillChainView attempts={run.attempts} />
            </div>

            {/* Bottom row: heatmap + mitigations */}
            <div className="row" style={{ gap: 16, alignItems: 'flex-start' }}>
              <div className="card flex-1">
                <div className="card-title">Attack Coverage (All Runs)</div>
                <AttckHeatmap data={heatmap} />
              </div>
            </div>

            <div className="card">
              <div className="card-title">Findings & Mitigations</div>
              <MitigationCards attempts={run.attempts} />
            </div>
          </>
        )}
      </main>
    </div>
  );
}
