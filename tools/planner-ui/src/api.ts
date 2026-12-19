export async function api<T>(path: string, body?: unknown, method = 'POST', signal?: AbortSignal): Promise<T> {
  const response = await fetch(path, body === undefined ? { signal } : {
    method, body: JSON.stringify(body), headers: { 'Content-Type': 'application/json' }, signal
  });
  if (!response.ok) {
    const problem = await response.json().catch(() => null);
    const detail = problem?.detail;
    const message = typeof detail === 'string' ? detail : Array.isArray(detail) ?
      detail.map((item: { loc: string[]; msg: string }) => `${item.loc.slice(1).join(' › ')}: ${item.msg}`).join('; ') :
      `Request failed (${response.status})`;
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

// Keep the request ID across a lost response or page reload. Clear only on acknowledgement.
export async function create<T>(path: string, value: Record<string, unknown>): Promise<T> {
  const payload = JSON.stringify({ path, value });
  let pending: { payload: string; id: string } | null = null;
  try { pending = JSON.parse(sessionStorage.getItem('sfe-pending') || 'null'); } catch { /* stale cache */ }
  if (!pending || pending.payload !== payload) pending = { payload, id: crypto.randomUUID() };
  sessionStorage.setItem('sfe-pending', JSON.stringify(pending));
  const result = await api<T>(path, { ...value, request_id: pending.id });
  sessionStorage.removeItem('sfe-pending');
  return result;
}

export function date(value: string | null | undefined, timezone = 'Africa/Casablanca') {
  if (!value) return '—';
  return new Intl.DateTimeFormat('en-GB', {
    timeZone: timezone, month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'
  }).format(new Date(value));
}
export function wall(value: string | null) { return value?.replace('T', ' · ') || 'Not set'; }
