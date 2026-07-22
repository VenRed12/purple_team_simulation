import { useEffect, useState } from 'react';
import { api } from '../api';
import type { Attempt, Mitigation } from '../api';

interface Props { attempts: Attempt[]; }

interface TechMits {
  attempt: Attempt;
  mitigations: Mitigation[];
  loading: boolean;
}

function sevClass(label: string) {
  return `sev-${label.toLowerCase()}`;
}

export default function MitigationCards({ attempts }: Props) {
  const [techMits, setTechMits] = useState<TechMits[]>([]);

  useEffect(() => {
    // Only fetch mitigations for techniques that succeeded (those are the findings)
    const successful = attempts.filter(a => a.success);
    const initial = successful.map(a => ({ attempt: a, mitigations: [], loading: true }));
    setTechMits(initial);

    successful.forEach((attempt, idx) => {
      api.mitigations(attempt.technique_id).then(mits => {
        setTechMits(prev => prev.map((tm, i) =>
          i === idx ? { ...tm, mitigations: mits, loading: false } : tm
        ));
      }).catch(() => {
        setTechMits(prev => prev.map((tm, i) =>
          i === idx ? { ...tm, loading: false } : tm
        ));
      });
    });
  }, [attempts]);

  if (!attempts.some(a => a.success)) {
    return (
      <div className="no-data">
        No successful techniques in this run — nothing to remediate.
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      {techMits.map(({ attempt, mitigations, loading }) => (
        <div key={attempt.id}>
          {/* Technique finding header */}
          <div style={{
            display: 'flex', alignItems: 'center', gap: 10,
            marginBottom: 10, flexWrap: 'wrap',
          }}>
            <span style={{
              fontFamily: 'var(--font-mono)', fontSize: 12,
              color: 'var(--accent)', background: 'var(--accent-dim)',
              padding: '2px 8px', borderRadius: 4, fontWeight: 600,
            }}>
              {attempt.technique_id}
            </span>
            <span style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-bright)' }}>
              {attempt.technique_name}
            </span>
            <span className={`kc-severity ${sevClass(attempt.severity_label)}`}
              style={{ fontSize: 10, fontWeight: 700, padding: '2px 7px', borderRadius: 3,
                      letterSpacing: '0.06em', textTransform: 'uppercase' }}>
              {attempt.severity_label}
            </span>
          </div>

          {/* Finding detail */}
          <div style={{
            background: 'var(--bg-card-alt)', border: '1px solid var(--border)',
            borderRadius: 6, padding: '10px 14px', marginBottom: 10,
            fontSize: 12, color: 'var(--text-muted)',
          }}>
            <strong style={{ color: 'var(--text-primary)' }}>Finding: </strong>
            {attempt.payload_summary}
            <br />
            <strong style={{ color: 'var(--text-primary)' }}>Evidence: </strong>
            {attempt.response_signal}
            <br />
            <span style={{ fontFamily: 'var(--font-mono)', fontSize: 11 }}>
              {attempt.attempts_count} attempt{attempt.attempts_count !== 1 ? 's' : ''}
              {' · '}{attempt.time_taken_ms}ms
              {' · '}{attempt.target_endpoint}
            </span>
          </div>

          {/* Mitigations */}
          {loading ? (
            <div style={{ display: 'flex', gap: 8 }}>
              {[1,2].map(i => (
                <div key={i} className="skeleton" style={{ height: 80, flex: 1 }} />
              ))}
            </div>
          ) : mitigations.length === 0 ? (
            <div className="no-data" style={{ textAlign: 'left', padding: '12px 14px' }}>
              No ATT&CK mitigations found — run <code>load_attck_data.py</code> to populate
              the reference tables, or add manual mitigations here.
            </div>
          ) : (
            <div className="mitigation-grid">
              {mitigations.slice(0, 4).map(m => (
                <div key={m.mitigation_id} className="mit-card">
                  <div className="mit-card-header">
                    <span className="mit-id">{m.mitigation_id}</span>
                    <span className="mit-name">{m.name}</span>
                  </div>
                  <p className="mit-desc">{m.description}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
