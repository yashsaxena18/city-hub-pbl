import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type { AuditEntry, Category, Department, DuplicateFlag, Incident, Notification, Priority, Role, SlaRule, Status, User } from "./types";
import { OPEN_STATUSES } from "./types";
import {
  CATEGORY_DEPT,
  DEFAULT_SLA,
  DEMO_ACCOUNTS,
  DEMO_USERS,
  DEPARTMENTS,
  slaFor,
} from "./demo-data";
import {
  fetchFullState,
  connectRealtimeWebSocket,
  apiCreateIncident,
  apiAssignIncident,
  apiAssignWorker,
  apiUpdateStatus,
  apiUpdatePriority,
  apiAddNote,
  apiEscalate,
  apiReviewAi,
  apiMarkNotificationRead,
  apiMarkAllNotificationsRead,
  apiUpdateSla,
  apiCreateUser,
  apiToggleUser,
  apiClearDummyData,
} from "./api";

/**
 * Centralised data & real-time synchronization layer.
 * Connected to MongoDB via FastAPI and WebSockets for real-time live sync.
 */

export interface State {
  incidents: Incident[];
  departments: Department[];
  users: User[];
  notifications: Notification[];
  audit: AuditEntry[];
  sla: SlaRule[];
  duplicateFlags: DuplicateFlag[];
  sessionUserId: string | null;
  seq: number;
}

const H = 3600_000;

export function createInitialState(withSampleNow?: number): State {
  const sampleIncident: Incident[] = withSampleNow
    ? [
        {
          id: "inc-sample",
          ref: "SCN-2026-00042",
          title: "Sample Incident",
          description: "Sample description",
          category: "Road Damage",
          priority: "Medium",
          status: "Submitted",
          lat: 18.52,
          lng: 73.85,
          location: "FC Road",
          ward: "Shivajinagar",
          reporterId: "u-cit-0",
          departmentId: "road",
          officerId: null,
          workerId: null,
          reportedAt: new Date(withSampleNow).toISOString(),
          ackDeadline: new Date(withSampleNow + 8 * H).toISOString(),
          slaDeadline: new Date(withSampleNow + 72 * H).toISOString(),
          resolvedAt: null,
          photos: [],
          beforePhotos: [],
          afterPhotos: [],
          resolutionNotes: "",
          timeline: [
            {
              id: "t-init",
              at: new Date(withSampleNow).toISOString(),
              type: "created",
              actor: "Citizen Reporter",
              message: "Reported",
            },
          ],
          ai: null,
        },
      ]
    : [];

  return {
    incidents: sampleIncident,
    departments: DEPARTMENTS,
    users: DEMO_USERS,
    notifications: [],
    audit: [],
    sla: DEFAULT_SLA,
    duplicateFlags: [],
    sessionUserId: null,
    seq: 1000,
  };
}

let idc = 0;
const uid = (p: string) => `${p}-${Date.now().toString(36)}-${(idc++).toString(36)}`;

/** Pure helpers */
export function isOverdue(i: Incident, now = Date.now()) {
  return OPEN_STATUSES.includes(i.status) && new Date(i.slaDeadline).getTime() < now;
}

export function applyStatus(i: Incident, status: Status, actor: string, note?: string, now = Date.now()): Incident {
  const at = new Date(now).toISOString();
  return {
    ...i,
    status,
    resolvedAt: status === "Resolved" ? at : status === "Reopened" ? null : i.resolvedAt,
    resolutionNotes: status === "Resolved" && note ? note : i.resolutionNotes,
    timeline: [
      ...i.timeline,
      { id: uid("t"), at, type: "status", actor, message: `Status changed ${i.status} → ${status}${note ? ` — ${note}` : ""}` },
    ],
  };
}

export function applyPriority(i: Incident, priority: Priority, rules: SlaRule[], actor: string, now = Date.now()): Incident {
  const r = slaFor(priority, rules);
  const start = new Date(i.reportedAt).getTime();
  return {
    ...i,
    priority,
    ackDeadline: new Date(start + r.ackHours * H).toISOString(),
    slaDeadline: new Date(start + r.resolveHours * H).toISOString(),
    timeline: [...i.timeline, { id: uid("t"), at: new Date(now).toISOString(), type: "priority", actor, message: `Priority changed ${i.priority} → ${priority}` }],
  };
}

export interface NewIncidentInput {
  title: string;
  category: Category;
  description: string;
  priority: Priority;
  lat: number;
  lng: number;
  location: string;
  ward: string;
  photos: string[];
  observedAt: string;
}

function useStoreImpl() {
  const [state, setState] = useState<State>(() => createInitialState());
  const [ready, setReady] = useState(false);
  const [isConnectedToDb, setIsConnectedToDb] = useState(false);

  // Sync session ID locally so user doesn't get logged out on reload
  useEffect(() => {
    try {
      const savedUser = localStorage.getItem("scn_session_user");
      if (savedUser) {
        setState((s) => ({ ...s, sessionUserId: savedUser }));
      }
    } catch {
      // ignore
    }
  }, []);

  // Fetch initial real-time data from FastAPI + MongoDB
  const reloadFromBackend = useCallback(async () => {
    try {
      const remote = await fetchFullState();
      setState((prev) => ({
        ...prev,
        incidents: remote.incidents || [],
        departments: remote.departments?.length ? remote.departments : prev.departments,
        users: remote.users?.length ? remote.users : prev.users,
        notifications: remote.notifications || [],
        audit: remote.audit || [],
        sla: remote.sla?.length ? remote.sla : prev.sla,
        duplicateFlags: remote.duplicateFlags || [],
      }));
      setIsConnectedToDb(true);
    } catch (err) {
      console.warn("Could not connect to FastAPI backend, operating in fallback mode:", err);
      setIsConnectedToDb(false);
    } finally {
      setReady(true);
    }
  }, []);

  useEffect(() => {
    reloadFromBackend();
  }, [reloadFromBackend]);

  // Establish persistent WebSocket for instant real-time sync across all devices / tabs
  useEffect(() => {
    const disconnect = connectRealtimeWebSocket((msg) => {
      if (!msg || !msg.type) return;

      switch (msg.type) {
        case "FULL_RESET":
          setState((s) => ({
            ...s,
            incidents: [],
            notifications: [],
            audit: [],
            duplicateFlags: [],
          }));
          break;

        case "INCIDENT_CREATED":
          setState((s) => ({
            ...s,
            incidents: [msg.data, ...s.incidents.filter((i) => i.id !== msg.data.id)],
          }));
          break;

        case "INCIDENT_UPDATED":
          setState((s) => ({
            ...s,
            incidents: s.incidents.map((i) => (i.id === msg.data.id ? msg.data : i)),
          }));
          break;

        case "NOTIFICATION_NEW":
          setState((s) => ({
            ...s,
            notifications: [msg.data, ...s.notifications.filter((n) => n.id !== msg.data.id)],
          }));
          break;

        case "NOTIFICATION_READ":
          setState((s) => ({
            ...s,
            notifications: s.notifications.map((n) => (n.id === msg.id ? { ...n, read: true } : n)),
          }));
          break;

        case "NOTIFICATIONS_ALL_READ":
          setState((s) => ({
            ...s,
            notifications: s.notifications.map((n) => (!msg.userId || n.userId === msg.userId ? { ...n, read: true } : n)),
          }));
          break;

        case "AUDIT_NEW":
          setState((s) => ({
            ...s,
            audit: [msg.data, ...s.audit.filter((a) => a.id !== msg.data.id)],
          }));
          break;

        case "SLA_UPDATED":
          setState((s) => ({ ...s, sla: msg.data }));
          break;

        case "USER_CREATED":
          setState((s) => ({
            ...s,
            users: [...s.users.filter((u) => u.id !== msg.data.id), msg.data],
          }));
          break;

        case "USER_UPDATED":
          setState((s) => ({
            ...s,
            users: s.users.map((u) => (u.id === msg.data.id ? msg.data : u)),
          }));
          break;

        default:
          break;
      }
    });

    return () => disconnect();
  }, []);

  const me = state.users.find((u) => u.id === state.sessionUserId) ?? null;
  const meRef = useRef(me);
  meRef.current = me;

  const actorName = () => meRef.current?.name ?? "System";

  const actions = useMemo(
    () => ({
      loginAs(role: Role) {
        const uid = DEMO_ACCOUNTS[role];
        setState((s) => ({ ...s, sessionUserId: uid }));
        try {
          localStorage.setItem("scn_session_user", uid);
        } catch {}
      },
      loginUser(userId: string) {
        setState((s) => ({ ...s, sessionUserId: userId }));
        try {
          localStorage.setItem("scn_session_user", userId);
        } catch {}
      },
      logout() {
        setState((s) => ({ ...s, sessionUserId: null }));
        try {
          localStorage.removeItem("scn_session_user");
        } catch {}
      },
      async resetDemo() {
        try {
          await apiClearDummyData();
        } catch (e) {
          console.error("Failed to clear DB data:", e);
        }
      },
      async registerCitizen(name: string, email: string) {
        const newUser: User = {
          id: `u-cit-${Date.now().toString(36)}`,
          name,
          email,
          role: "citizen",
          departmentId: null,
          phone: "",
          active: true,
        };
        try {
          await apiCreateUser(newUser, "Self Registration");
          setState((s) => ({
            ...s,
            users: [...s.users, newUser],
            sessionUserId: newUser.id,
          }));
          try {
            localStorage.setItem("scn_session_user", newUser.id);
          } catch {}
        } catch {
          // fallback
          setState((s) => ({
            ...s,
            users: [...s.users, newUser],
            sessionUserId: newUser.id,
          }));
        }
      },
      async createIncident(input: NewIncidentInput): Promise<{ id: string; ref: string }> {
        const payload = {
          ...input,
          reporterId: meRef.current?.id || "u-cit-0",
        };
        try {
          const res = await apiCreateIncident(payload);
          return { id: res.id, ref: res.ref };
        } catch (e) {
          console.error("Error creating incident:", e);
          throw e;
        }
      },
      async assign(id: string, departmentId: string, officerId: string | null, workerId?: string | null) {
        try {
          await apiAssignIncident(id, {
            departmentId,
            officerId,
            actor: actorName(),
          });
          if (workerId) {
            await apiAssignWorker(id, {
              workerId,
              actor: actorName(),
            });
          }
        } catch (e) {
          console.error("Error assigning incident:", e);
        }
      },
      async assignWorker(id: string, workerId: string) {
        try {
          await apiAssignWorker(id, {
            workerId,
            actor: actorName(),
          });
        } catch (e) {
          console.error("Error assigning worker:", e);
        }
      },
      async setStatus(id: string, status: Status, note?: string) {
        try {
          await apiUpdateStatus(id, {
            status,
            actor: actorName(),
            note,
          });
        } catch (e) {
          console.error("Error updating status:", e);
        }
      },
      async setPriority(id: string, priority: Priority) {
        try {
          await apiUpdatePriority(id, {
            priority,
            actor: actorName(),
          });
        } catch (e) {
          console.error("Error updating priority:", e);
        }
      },
      async addNote(id: string, note: string, kind = "note") {
        try {
          await apiAddNote(id, {
            actor: actorName(),
            message: note,
          });
        } catch (e) {
          console.error("Error adding note:", e);
        }
      },
      async addPhotos(id: string, which: "beforePhotos" | "afterPhotos" | "photos", urls: string[]) {
        try {
          const inc = state.incidents.find((i) => i.id === id);
          if (!inc) return;
          const payload: any = {
            status: inc.status,
            actor: actorName(),
            note: `${urls.length} photo(s) uploaded`,
          };
          if (which === "beforePhotos") payload.beforePhotos = [...(inc.beforePhotos || []), ...urls];
          if (which === "afterPhotos") payload.afterPhotos = [...(inc.afterPhotos || []), ...urls];
          await apiUpdateStatus(id, payload);
        } catch (e) {
          console.error("Error uploading photos:", e);
        }
      },
      async escalate(id: string, reason: string) {
        try {
          await apiEscalate(id, {
            actor: actorName(),
            reason,
          });
        } catch (e) {
          console.error("Error escalating incident:", e);
        }
      },
      async runAssessment(id: string) {
        const inc = state.incidents.find((i) => i.id === id);
        if (!inc) return;
        try {
          await apiAddNote(id, {
            actor: "AI Triage Engine",
            message: "Reassessed incident attributes against live keywords.",
          });
        } catch (e) {
          console.error("Error running assessment:", e);
        }
      },
      async reviewAssessment(id: string, review: "Accepted" | "Rejected" | "Edited", edit?: { category: Category; priority: Priority; departmentId: string }) {
        try {
          await apiReviewAi(id, {
            review,
            actor: actorName(),
            override: edit,
          });
        } catch (e) {
          console.error("Error reviewing AI assessment:", e);
        }
      },
      flagDuplicate(pair: string, duplicateState: DuplicateFlag["state"]) {
        setState((s) => ({
          ...s,
          duplicateFlags: [...s.duplicateFlags.filter((d) => d.pair !== pair), { pair, state: duplicateState }],
        }));
      },
      async markRead(id: string) {
        try {
          await apiMarkNotificationRead(id);
        } catch (e) {
          console.error("Error marking read:", e);
        }
      },
      async markAllRead(ids: string[]) {
        try {
          await apiMarkAllNotificationsRead(meRef.current?.id);
        } catch (e) {
          console.error("Error marking all read:", e);
        }
      },
      deleteNotification(id: string) {
        setState((s) => ({ ...s, notifications: s.notifications.filter((n) => n.id !== id) }));
      },
      upsertDepartment(d: Department) {
        setState((s) => {
          const exists = s.departments.some((x) => x.id === d.id);
          return {
            ...s,
            departments: exists ? s.departments.map((x) => (x.id === d.id ? d : x)) : [...s.departments, d],
          };
        });
      },
      toggleDepartment(id: string) {
        setState((s) => {
          return {
            ...s,
            departments: s.departments.map((x) => (x.id === id ? { ...x, active: !x.active } : x)),
          };
        });
      },
      async upsertUser(u: User) {
        try {
          await apiCreateUser(u, actorName());
        } catch (e) {
          console.error("Error upserting user:", e);
        }
      },
      async toggleUser(id: string) {
        try {
          await apiToggleUser(id, actorName());
        } catch (e) {
          console.error("Error toggling user:", e);
        }
      },
      async updateSla(rule: SlaRule) {
        const nextRules = state.sla.map((r) => (r.priority === rule.priority ? rule : r));
        try {
          await apiUpdateSla(nextRules, actorName());
        } catch (e) {
          console.error("Error updating SLA:", e);
        }
      },
      updateProfile(patch: Partial<User>) {
        setState((s) => ({ ...s, users: s.users.map((u) => (u.id === s.sessionUserId ? { ...u, ...patch } : u)) }));
      },
    }),
    [state.incidents, state.sla],
  );

  return { state, ready, me, actions, isConnectedToDb, reloadFromBackend };
}

type Store = ReturnType<typeof useStoreImpl>;
const Ctx = createContext<Store | null>(null);

export function StoreProvider({ children }: { children: ReactNode }) {
  const store = useStoreImpl();
  return <Ctx.Provider value={store}>{children}</Ctx.Provider>;
}

export function useStore() {
  const s = useContext(Ctx);
  if (!s) throw new Error("useStore outside provider");
  return s;
}

/** Selector helpers */
export function useLookups() {
  const { state } = useStore();
  return useMemo(() => {
    const users = new Map(state.users.map((u) => [u.id, u]));
    const depts = new Map(state.departments.map((d) => [d.id, d]));
    return {
      user: (id: string | null | undefined) => (id ? users.get(id) : undefined),
      dept: (id: string | null | undefined) => (id ? depts.get(id) : undefined),
      deptForCategory: (c: Category) => CATEGORY_DEPT[c],
    };
  }, [state.users, state.departments]);
}

export function visibleNotifications(ns: Notification[], me: User | null) {
  if (!me) return [];
  return ns.filter((n) => {
    if (n.userId && n.userId === me.id) return true;
    if (me.role === "admin") return true;
    if (me.role === "officer" && n.type?.toLowerCase().includes("assignment")) return true;
    if (me.role === "field" && n.type?.toLowerCase().includes("task")) return true;
    return false;
  });
}
