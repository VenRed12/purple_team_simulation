import type { Attempt } from '../api';

// Canonical ATT&CK Enterprise tactic order — we filter to only show
// tactics that appear in the current run.
const TACTIC_ORDER = [
  'Reconnaissance', 'Resource Development', 'Initial Access', 'Execution',
  'Persistence', 'Privilege Escalation', 'Defense Evasion', 'Credential Access',
  'Discovery', 'Lateral Movement', 'Collection', 'Command And Control',
  'Exfiltration', 'Impact',
];

function normalizeTactic(t: string): string {
  return t.split(' ').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
}

function sevClass(label: string): string {
  return `sev-${label.toLowerCase()}`;
}

interface Props { attempts: Attempt[]; }

export default function KillChainView({ attempts }: Props) {
  // Group attempts by normalized tactic
  const byTactic = new Map<string, Attempt[]>();
  for (const a of attempts) {
    const t = normalizeTactic(a.tactic);
    if (!byTactic.has(t)) byTactic.set(t, []);
    byTactic.get(t)!.push(a);
  }

  // Sort tactics by canonical ATT&CK order; unknown tactics go to the end
  const orderedTactics = [
    ...TACTIC_ORDER.filter(t => byTactic.has(t)),
    ...[...byTactic.keys()].filter(t => !TACTIC_ORDER.includes(t)),
  ];

  if (orderedTactics.length === 0) {
    return <div className="no-data">No attempts recorded in this run.</div>;
  }

  return (
    <div className="kill-chain-wrap">
      <div className="kill-chain">
        {orderedTactics.map((tactic, idx) => (
          <div key={tactic} style={{ display: 'flex', alignItems: 'flex-start' }}>
            <div className="kc-tactic">
              <div className="kc-tactic-name">{tactic}</div>
              <div className="kc-techniques">
                {byTactic.get(tactic)!.map(a => (
                  <div
                    key={a.id}
                    className={`kc-technique-card ${a.success ? 'success' : 'failed'}`}
                    title={a.response_signal}
                  >
                    <div className="kc-tid">{a.technique_id}</div>
                    <div className="kc-tname">{a.technique_name}</div>
                    {a.success && (
                      <span className={`kc-severity ${sevClass(a.severity_label)}`}>
                        {a.severity_label}
                      </span>
                    )}
                    {!a.success && (
                      <span className="kc-severity sev-resistant">Resisted</span>
                    )}
                    <div style={{
                      marginTop: 6,
                      fontSize: 10,
                      color: 'var(--text-muted)',
                      fontFamily: 'var(--font-mono)',
                    }}>
                      {a.attempts_count} attempt{a.attempts_count !== 1 ? 's' : ''}
                      {' · '}{a.time_taken_ms}ms
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Arrow connector between tactics */}
            {idx < orderedTactics.length - 1 && (
              <div className="kc-connector">›</div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
