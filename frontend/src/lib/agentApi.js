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

export function sendMessage({ message, threadId, driverId, disabledTools = [] }) {
  return request("/api/chat", {
    method: "POST",
    body: JSON.stringify({
      message,
      thread_id: threadId,
      driver_id: driverId || "default-driver",
      disabled_tools: disabledTools,
    }),
  });
}

export function fetchTools() {
  return request("/api/tools", { method: "GET" });
}

export function fetchVehicleState(stateId) {
  const query = stateId ? `?state_id=${encodeURIComponent(stateId)}` : "";
  return request(`/api/vehicle-state${query}`, { method: "GET" });
}

export function resumeToolCall({ threadId, approved }) {
  return request("/api/resume", {
    method: "POST",
    body: JSON.stringify({
      thread_id: threadId,
      approved,
    }),
  });
}
