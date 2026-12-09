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

export async function officialPassages(): Promise<{url:string;passage:string}[]> {
  const res = await fetch(api + '/api/official-passages', {signal: AbortSignal.timeout(30000)});
  if (!res.ok) throw new Error('Official provider unavailable.');
  return (await res.json()).passages;
}

export async function inspectPDF(file: File): Promise<{status:string;reason:string;text:string}> {
  if (file.size > 45000) throw new Error('PDF must be 45 KB or smaller.');
  const bytes = new Uint8Array(await file.arrayBuffer());
  const data = btoa(Array.from(bytes, b=>String.fromCharCode(b)).join(''));
  const res = await fetch(api + '/api/documents/analyze', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({data}),signal:AbortSignal.timeout(15000)});
  if (!res.ok) throw new Error('PDF rejected or extraction timed out.');
  return await res.json();
}
