// API client for the job application tracker backend.
//
// All functions return parsed JSON, or throw on HTTP errors.
// The Vite dev server proxies /api/* to http://localhost:8000, so we just
// use relative URLs — works identically in dev and (eventually) production.

const BASE = '/api';

async function request(path, options = {}) {
  const response = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });

  if (!response.ok) {
    const body = await response.text();
    throw new Error(`API error ${response.status}: ${body}`);
  }

  // DELETE returns 204 No Content — no body to parse
  if (response.status === 204) return null;

  return response.json();
}

export const api = {
  listApplications: (statusFilter) => {
    const qs = statusFilter ? `?status_filter=${statusFilter}` : '';
    return request(`/applications${qs}`);
  },

  getApplication: (id) => request(`/applications/${id}`),

  createApplication: (data) =>
    request('/applications', { method: 'POST', body: JSON.stringify(data) }),

  updateApplication: (id, updates) =>
    request(`/applications/${id}`, { method: 'PATCH', body: JSON.stringify(updates) }),

  deleteApplication: (id) =>
    request(`/applications/${id}`, { method: 'DELETE' }),

  addNote: (id, note) =>
    request(`/applications/${id}/notes`, {
      method: 'POST',
      body: JSON.stringify({ event_type: 'note', note }),
    }),

  getDashboard: () => request('/dashboard'),
};
