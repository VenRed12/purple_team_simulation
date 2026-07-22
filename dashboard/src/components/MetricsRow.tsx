import type { RunDetail } from '../api';

interface Props { run: RunDetail; }

function fmt(ms: number): string {
  if (ms < 1000) return `${ms}ms`;
  return `${(ms / 1000).toFixed(1)}s`;
}

export default function MetricsRow({ run }: Props) {
  const total    = run.attempts.length;
  const success  = run.attempts.filter(a => a.success).length;
  const rate     = total ? Math.round((success / total) * 100) : 0;
  const maxSev   = run.attempts.reduce((m, a) => Math.max(m, a.severity_score), 0);
  const duration = run.total_duration_ms;

  const rateColor = rate >= 75 ? 'fail' : rate >= 40 ? 'warn' : 'success';

  function maxSevLabel(score: number) {
    if (score >= 90) return { label: 'CRITICAL', cls: 'fail' };
    if (score >= 70) return { label: 'HIGH',     cls: 'warn' };
    if (score >= 40) return { label: 'MEDIUM',   cls: 'warn' };
    if (score >  0)  return { label: 'LOW',      cls: 'success' };
    return                   { label: 'NONE',    cls: 'accent' };
  }

  const { label: sevLabel, cls: sevCls } = maxSevLabel(maxSev);

  return (
    <div className="metrics-row">
      <div className="metric-card">
        <div className="metric-label">Techniques Run</div>
        <div className="metric-value accent">{total}</div>
        <div className="metric-sub">{success} succeeded</div>
      </div>

      <div className="metric-card">
        <div className="metric-label">Success Rate</div>
        <div className={`metric-value ${rateColor}`}>{rate}%</div>
        <div className="metric-sub">across {total} technique{total !== 1 ? 's' : ''}</div>
      </div>

      <div className="metric-card">
        <div className="metric-label">Total Duration</div>
        <div className="metric-value">{fmt(duration)}</div>
        <div className="metric-sub">attack chain wall-time</div>
      </div>

      <div className="metric-card">
        <div className="metric-label">Max Severity</div>
        <div className={`metric-value ${sevCls}`}>{sevLabel}</div>
        <div className="metric-sub">ease-of-compromise rating</div>
      </div>
    </div>
  );
}
