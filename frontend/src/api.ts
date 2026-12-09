import type { ResearchRequest, Result } from './types';

const api = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '');

export async function analyze(request: ResearchRequest, signal: AbortSignal): Promise<Result> {
  const response = await fetch(api + '/api/analyze', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(request),
    signal,
  });
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(typeof error?.detail === 'string' ? error.detail : 'Research request failed. Check your inputs and connection.');
  }
  return await response.json() as Result;
}
