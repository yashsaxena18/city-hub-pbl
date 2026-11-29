const envApi = import.meta.env.VITE_API_URL;
const envWs = import.meta.env.VITE_WS_URL;

const API_BASE = envApi ? envApi.replace(/\/+$/, "") : "http://127.0.0.1:8000";
const WS_BASE = envWs
  ? envWs
  : API_BASE.startsWith("https://")
  ? API_BASE.replace(/^https:\/\//, "wss://") + "/ws"
  : API_BASE.startsWith("http://")
  ? API_BASE.replace(/^http:\/\//, "ws://") + "/ws"
  : "ws://127.0.0.1:8000/ws";

export async function fetchFullState() {
  const res = await fetch(`${API_BASE}/api/state`);
  if (!res.ok) throw new Error("Failed to fetch state from backend");
  return res.json();
}

export async function apiClearDummyData() {
  const res = await fetch(`${API_BASE}/api/reset-demo-data`, { method: "POST" });
  if (!res.ok) throw new Error("Failed to clear demo data");
  return res.json();
}

export async function apiCreateIncident(data: any) {
  const res = await fetch(`${API_BASE}/api/incidents`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to create incident");
  return res.json();
}

export async function apiAssignIncident(id: string, data: { departmentId: string; officerId?: string | null; actor: string; note?: string }) {
  const res = await fetch(`${API_BASE}/api/incidents/${id}/assign`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to assign incident");
  return res.json();
}

export async function apiAssignWorker(id: string, data: { workerId: string; actor: string; note?: string }) {
  const res = await fetch(`${API_BASE}/api/incidents/${id}/assign-worker`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to assign worker");
  return res.json();
}

export async function apiUpdateStatus(id: string, data: { status: string; actor: string; note?: string; beforePhotos?: string[]; afterPhotos?: string[] }) {
  const res = await fetch(`${API_BASE}/api/incidents/${id}/status`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to update status");
  return res.json();
}

export async function apiUpdatePriority(id: string, data: { priority: string; actor: string }) {
  const res = await fetch(`${API_BASE}/api/incidents/${id}/priority`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to update priority");
  return res.json();
}

export async function apiAddNote(id: string, data: { actor: string; message: string }) {
  const res = await fetch(`${API_BASE}/api/incidents/${id}/timeline-note`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to add note");
  return res.json();
}

export async function apiEscalate(id: string, data: { actor: string; reason: string }) {
  const res = await fetch(`${API_BASE}/api/incidents/${id}/escalate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to escalate incident");
  return res.json();
}

export async function apiReviewAi(id: string, data: { review: string; actor: string; override?: any }) {
  const res = await fetch(`${API_BASE}/api/incidents/${id}/ai-review`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error("Failed to review AI assessment");
  return res.json();
}

export async function apiMarkNotificationRead(id: string) {
  const res = await fetch(`${API_BASE}/api/notifications/${id}/read`, { method: "POST" });
  if (!res.ok) throw new Error("Failed to mark read");
  return res.json();
}

export async function apiMarkAllNotificationsRead(userId?: string) {
  const url = userId ? `${API_BASE}/api/notifications/read-all?user_id=${userId}` : `${API_BASE}/api/notifications/read-all`;
  const res = await fetch(url, { method: "POST" });
  if (!res.ok) throw new Error("Failed to mark all read");
  return res.json();
}

export async function apiUpdateSla(rules: any[], actor = "Administrator") {
  const res = await fetch(`${API_BASE}/api/sla?actor=${encodeURIComponent(actor)}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(rules),
  });
  if (!res.ok) throw new Error("Failed to update SLA rules");
  return res.json();
}

export async function apiCreateUser(user: any, actor = "Administrator") {
  const res = await fetch(`${API_BASE}/api/users?actor=${encodeURIComponent(actor)}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(user),
  });
  if (!res.ok) throw new Error("Failed to create user");
  return res.json();
}

export async function apiToggleUser(userId: string, actor = "Administrator") {
  const res = await fetch(`${API_BASE}/api/users/${userId}/toggle-active?actor=${encodeURIComponent(actor)}`, {
    method: "PATCH",
  });
  if (!res.ok) throw new Error("Failed to toggle user");
  return res.json();
}

/**
 * Creates a real-time WebSocket connection to the backend
 * and invokes onMessage when any update is broadcasted across clients.
 */
export function connectRealtimeWebSocket(onMessage: (msg: any) => void) {
  let ws: WebSocket | null = null;
  let timer: any = null;
  let isClosed = false;

  function connect() {
    if (isClosed) return;
    try {
      ws = new WebSocket(WS_BASE);
      ws.onopen = () => {
        // Connected to real-time live sync
      };
      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          onMessage(data);
        } catch {
          // ignore parse errors
        }
      };
      ws.onclose = () => {
        if (!isClosed) {
          timer = setTimeout(connect, 2000);
        }
      };
      ws.onerror = () => {
        ws?.close();
      };
    } catch {
      if (!isClosed) {
        timer = setTimeout(connect, 3000);
      }
    }
  }

  connect();

  return () => {
    isClosed = true;
    if (timer) clearTimeout(timer);
    if (ws) ws.close();
  };
}

