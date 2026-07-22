export interface RunSummary {
  id: string;
  started_at: string | null;
  finished_at: string | null;
  target_url: string;
  status: 'running' | 'completed' | 'aborted';
  technique_count: number;
  success_count: number;
}

export interface Attempt {
  id: string;
  technique_id: string;
  technique_name: string;
  tactic: string;
  target_endpoint: string;
  payload_summary: string;
  attempts_count: number;
  success: boolean;
  time_taken_ms: number;
  response_signal: string;
  severity_score: number;
  severity_label: 'Critical' | 'High' | 'Medium' | 'Low' | 'Resistant';
}

export interface RunDetail extends RunSummary {
  attempts: Attempt[];
  total_duration_ms: number;
}

export interface HeatmapEntry {
  technique_id: string;
  technique_name: string;
  tactic: string;
  success_count: number;
  fail_count: number;
}

export interface Mitigation {
  mitigation_id: string;
  name: string;
  description: string;
}

const BASE = '/api';

async function apiFetch<T>(path: string, opts?: RequestInit): Promise<T> {
  const res = await fetch(BASE + path, opts);
  if (!res.ok) throw new Error(`API ${path} → ${res.status}`);
  return res.json() as Promise<T>;
}

export const api = {
  getRuns: ()                  => apiFetch<RunSummary[]>('/runs'),
  getRun:  (id: string)        => apiFetch<RunDetail>(`/runs/${id}`),
  trigger: ()                  => apiFetch<{ status: string }>('/runs/trigger', { method: 'POST' }),
  heatmap: ()                  => apiFetch<HeatmapEntry[]>('/analytics/heatmap'),
  mitigations: (tid: string)   => apiFetch<Mitigation[]>(`/mitigations/${tid}`),
};
