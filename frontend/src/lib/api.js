const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const resp = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const body = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    const message = body?.error?.message || `Request failed (${resp.status})`;
    const err = new Error(message);
    err.status = resp.status;
    err.code = body?.error?.code;
    throw err;
  }
  return body;
}

export const api = {
  health: () => request("/health"),
  config: () => request("/config"),
  createSession: (payload) =>
    request("/sessions", { method: "POST", body: JSON.stringify(payload) }),
  getSession: (id) => request(`/sessions/${id}`),
  chat: (payload) => request("/chat", { method: "POST", body: JSON.stringify(payload) }),
  createArtifact: (payload) =>
    request("/artifacts", { method: "POST", body: JSON.stringify(payload) }),
};
