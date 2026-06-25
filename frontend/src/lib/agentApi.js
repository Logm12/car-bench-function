const API_BASE = process.env.NEXT_PUBLIC_AGENT_API_BASE || "http://localhost:8000";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `HTTP ${response.status}`);
  }

  if (response.status === 204) return null;
  return response.json();
}

export function listSessions(driverId) {
  return request(`/api/sessions?driver_id=${encodeURIComponent(driverId || "default-driver")}`);
}

export function createSession({ driverId, title } = {}) {
  return request("/api/sessions", {
    method: "POST",
    body: JSON.stringify({ driver_id: driverId || "default-driver", title }),
  });
}

export function getSession(sessionId) {
  return request(`/api/sessions/${sessionId}`);
}

export function renameSession(sessionId, title) {
  return request(`/api/sessions/${sessionId}`, {
    method: "PATCH",
    body: JSON.stringify({ title }),
  });
}

export function deleteSession(sessionId) {
  return request(`/api/sessions/${sessionId}`, { method: "DELETE" });
}

export function sendMessage({ message, sessionId, threadId, driverId }) {
  return request("/api/chat", {
    method: "POST",
    body: JSON.stringify({
      message,
      session_id: sessionId,
      thread_id: threadId,
      driver_id: driverId || "default-driver",
    }),
  });
}

export function resumeToolCall({ sessionId, threadId, approved }) {
  return request("/api/resume", {
    method: "POST",
    body: JSON.stringify({
      session_id: sessionId,
      thread_id: threadId,
      approved,
    }),
  });
}
