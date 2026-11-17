// Centralized API service — all fetch calls to Django backend go through here

const BASE = '/api';

function getCookie(name) {
  const cookies = document.cookie.split(';');
  for (let c of cookies) {
    const [k, v] = c.trim().split('=');
    if (k === name) return decodeURIComponent(v);
  }
  return null;
}

async function request(url, options = {}) {
  const isFormData = options.body instanceof FormData;
  const headers = { ...options.headers };

  if (!isFormData && options.method && options.method !== 'GET') {
    headers['Content-Type'] = 'application/json';
  }

  const csrfToken = getCookie('csrftoken');
  if (csrfToken && options.method && options.method !== 'GET') {
    headers['X-CSRFToken'] = csrfToken;
  }

  const res = await fetch(`${BASE}${url}`, {
    credentials: 'include',
    ...options,
    headers,
  });

  let data;
  try {
    data = await res.json();
  } catch {
    data = {};
  }

  if (!res.ok) {
    const error = new Error(data?.error || `Request failed: ${res.status}`);
    error.status = res.status;
    error.data = data;
    throw error;
  }

  return data;
}

const get = (url, params = {}) => {
  const qs = new URLSearchParams(params).toString();
  return request(`${url}${qs ? `?${qs}` : ''}`, { method: 'GET' });
};

const post = (url, body, isForm = false) =>
  request(url, {
    method: 'POST',
    body: isForm ? body : JSON.stringify(body),
  });

const put = (url, body) =>
  request(url, { method: 'PUT', body: JSON.stringify(body) });

// ─── Auth ──────────────────────────────────────────────────────────────────
export const auth = {
  csrf:     () => get('/auth/csrf/'),
  me:       () => get('/auth/me/'),
  login:    (data) => post('/auth/login/', data),
  logout:   () => post('/auth/logout/', {}),
  register: (data) => post('/auth/register/', data),
  updateProfile: (data) => post('/auth/profile/', data),
  listUsers:   (params = {}) => get('/auth/users/', params),
  updateUser:  (id, data) => post(`/auth/users/${id}/`, data),
};

// ─── Complaints ────────────────────────────────────────────────────────────
export const complaints = {
  list:   (params = {}) => get('/complaints/', params),
  create: (formData)    => post('/complaints/', formData, true),
  detail: (id)          => get(`/complaints/${id}/`),
  updateStatus: (id, data) => post(`/complaints/${id}/status/`, data),
  assign:          (id, data) => post(`/complaints/${id}/assign/`, data),
  overridePriority:(id, data) => post(`/complaints/${id}/priority/`, data),
  cancel:          (id, data) => post(`/complaints/${id}/cancel/`, data),
  related:         (id)       => get(`/complaints/${id}/related/`),
};

// ─── Categories ────────────────────────────────────────────────────────────
export const categories = {
  list:   () => get('/complaints/categories/'),
  create: (data) => post('/complaints/categories/', data),
};

// ─── Incidents ─────────────────────────────────────────────────────────────
export const incidents = {
  list:   (params = {}) => get('/incidents/', params),
  create: (data)        => post('/incidents/', data),
  detail: (id)          => get(`/incidents/${id}/`),
  update: (id, data)    => post(`/incidents/${id}/update/`, data),
  link:   (id, data)    => post(`/incidents/${id}/link/`, data),
  suggest:(id)          => get(`/incidents/${id}/suggest/`),
};

// ─── Knowledge Base ────────────────────────────────────────────────────────
export const knowledge = {
  list:    (params = {}) => get('/knowledge/', params),
  detail:  (id)          => get(`/knowledge/${id}/`),
  create:  (data)        => post('/knowledge/', data),
  update:  (id, data)    => post(`/knowledge/${id}/update/`, data),
  delete:  (id)          => post(`/knowledge/${id}/delete/`, {}),
  suggest: (params = {}) => get('/knowledge/suggest/', params),
};

// ─── Notifications ─────────────────────────────────────────────────────────
export const notifications = {
  list:       (params = {}) => get('/notifications/', params),
  markRead:   (id)          => post(`/notifications/${id}/read/`, {}),
  markAllRead:()            => post('/notifications/read-all/', {}),
  verify:     (id, data)    => post(`/notifications/verify/${id}/`, data),
  feedback:   (id, data)    => post(`/notifications/feedback/${id}/`, data),
};

// ─── Dashboard / Analytics ─────────────────────────────────────────────────
export const dashboard = {
  user:    () => get('/notifications/dashboard/'),
  admin:   () => get('/notifications/analytics/'),
};
