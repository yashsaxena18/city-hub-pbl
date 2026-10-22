# 🏙️ CityPulse — Smart City Incident Management System

> **PBL (Project-Based Learning) Project** — A full-stack, real-time civic incident management platform built to streamline how citizens report, and municipal authorities manage, urban infrastructure issues.

---

## 📌 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [System Architecture](#-system-architecture)
- [Roles & Access Control](#-roles--access-control)
- [Incident Lifecycle](#-incident-lifecycle)
- [SLA Management](#-sla-management)
- [AI Triage Engine](#-ai-triage-engine)
- [Project Structure](#-project-structure)
- [Getting Started](#-getting-started)
- [API Reference](#-api-reference)
- [Demo Credentials](#-demo-credentials)
- [Contributing](#-contributing)

---

## 🌐 Overview

**CityPulse** is a real-time Smart City Nexus platform that connects citizens, government officers, field workers, and city administrators through a unified incident management dashboard. Citizens can report civic issues (potholes, water leaks, garbage, etc.), while officials can triage, assign, track, and resolve them — all with live WebSocket updates and AI-assisted routing.

**Live App:** [https://city-hub-nexus.lovable.app](https://city-hub-nexus.lovable.app)

**Built with:** [Lovable](https://lovable.dev/projects/6a4903a1-e11a-4320-aec1-fb11524a13a0) · [FastAPI](https://fastapi.tiangolo.com/) · [MongoDB](https://www.mongodb.com/) · [React + TanStack](https://tanstack.com/)

---

## ✨ Features

### 🧑‍💻 Citizen Portal
- Submit civic incident reports with GPS coordinates, photos, category & priority
- Track real-time status of your own reports
- Receive push notifications on status updates

### 🏛️ Admin Dashboard
- Full city-wide incident overview with analytics & KPIs
- Assign incidents to departments and officers
- Manage users (create, activate/deactivate)
- Configure SLA policies per priority level
- View complete audit log trail
- AI intelligence review & override

### 👮 Officer Console
- View department-specific incident queue
- Acknowledge, progress, and resolve assigned incidents
- Assign field workers & add timeline notes
- Escalate incidents with reason tracking

### 🔧 Field Worker View
- Personal task list with active assignments
- Mark tasks as in-progress or completed

### 🗺️ Live Incident Map
- Interactive Leaflet map showing all active incidents
- Color-coded pins by priority (Critical / High / Medium / Low)
- Click-through to full incident detail panel

### 📊 Analytics
- City-wide statistics (resolution rate, SLA compliance, average resolution time)
- Charts: incidents by category, priority distribution, department load
- Trend analysis over time

### 🔔 Real-time Notifications
- WebSocket-powered live updates across all clients
- Per-user notification bell with unread count

### 🔍 Audit Logs
- Every action (create, assign, status change, escalation, AI review) is logged
- Immutable audit trail with actor, action, target, timestamp

---

## 🛠️ Tech Stack

### Frontend

| Technology | Purpose |
|---|---|
| **React 19** | UI framework |
| **TanStack Router** | File-based routing with type safety |
| **TanStack Query** | Server state & data fetching |
| **TailwindCSS v4** | Utility-first styling |
| **Radix UI** | Accessible headless UI primitives |
| **Framer Motion** | Animations & transitions |
| **Leaflet.js** | Interactive incident map |
| **Recharts** | Analytics charts |
| **Lucide React** | Icon system |
| **Zod + React Hook Form** | Form validation |
| **Vite** | Build tool & dev server |
| **TypeScript** | Static typing |

### Backend

| Technology | Purpose |
|---|---|
| **FastAPI** | High-performance async REST API |
| **Motor** | Async MongoDB driver |
| **MongoDB** | Primary database |
| **WebSocket** | Real-time broadcast to all connected clients |
| **Pydantic v2** | Request/response data validation & models |
| **Python 3.11+** | Runtime |

---

## 🏗️ System Architecture

```
┌──────────────────────────────────────────────────┐
│               CityPulse Frontend                 │
│           (React + TanStack + Vite)              │
│                                                  │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌───────┐  │
│  │ Citizen │ │  Admin  │ │ Officer │ │ Field │  │
│  │ Portal  │ │  Dash   │ │ Console │ │Worker │  │
│  └─────────┘ └─────────┘ └─────────┘ └───────┘  │
│                   REST + WebSocket               │
└───────────────────────┬──────────────────────────┘
                        │
┌───────────────────────▼──────────────────────────┐
│            FastAPI Backend (Python)              │
│                                                  │
│  ┌──────────┐ ┌─────────────┐ ┌───────────────┐  │
│  │ REST API │ │  WebSocket  │ │  AI Triage    │  │
│  │ /api/... │ │     /ws     │ │    Engine     │  │
│  └──────────┘ └─────────────┘ └───────────────┘  │
│                   Motor ODM                      │
└───────────────────────┬──────────────────────────┘
                        │
              ┌─────────▼──────────┐
              │      MongoDB       │
              │  smartcity_nexus   │
              │  - incidents       │
              │  - departments     │
              │  - users           │
              │  - notifications   │
              │  - audit_logs      │
              │  - sla_rules       │
              └────────────────────┘
```

---

## 👥 Roles & Access Control

| Role | Access |
|---|---|
| **`admin`** | Full system access — incidents, users, SLA, audit logs, AI intelligence, analytics |
| **`officer`** | Department-scoped incidents — assign workers, update status, escalate |
| **`field`** | Personal task list — view & progress assigned field tasks |
| **`citizen`** | Submit reports, track own incidents, receive notifications |

Role-gating is enforced in the `_console` layout via `src/lib/nav.ts`.

---

## 🔄 Incident Lifecycle

```
Citizen Submits
      │
      ▼
 [Submitted] ──► AI Triage (auto category, priority, dept suggestion)
      │
      ▼
[Under Review] ──► Admin assigns department + officer
      │
      ▼
  [Assigned] ──► Officer acknowledges
      │
      ▼
[Acknowledged] ──► Officer assigns field worker
      │
      ▼
 [In Progress] ──► Field worker works on-site
      │
      ▼
  [Resolved] ──► With before/after photos + resolution notes
      │
      ▼
   [Closed]
      │
  (or alternatively)
      ▼
 [Escalated] / [Reopened] / [Rejected]
```

Every state transition is appended to the incident's **timeline** and broadcast via WebSocket.

---

## ⏱️ SLA Management

Service Level Agreements are enforced per priority:

| Priority | Acknowledgement | Resolution | Escalates To |
|---|---|---|---|
| **Critical** | 1 hour | 8 hours | Commissioner's Office |
| **High** | 4 hours | 24 hours | Department Head |
| **Medium** | 8 hours | 72 hours | Department Head |
| **Low** | 24 hours | 168 hours (7 days) | Ward Officer |

SLA deadlines are calculated at incident creation and stored as `ackDeadline` and `slaDeadline`. Admins can update SLA rules live via the Settings → SLA page.

---

## 🤖 AI Triage Engine

On every new incident submission, the AI Triage Engine (`backend/ai_service.py`) runs keyword-based NLP to automatically suggest:

- **Category** (e.g., Road Damage, Water Supply)
- **Priority** (Critical / High / Medium / Low)
- **Responsible Department** (e.g., road, water, drainage)
- **Detected Signals** (matched keywords from the report text)

Officers can then **Accept**, **Edit**, or **Reject** the AI suggestion, with all decisions logged to the audit trail.

**Example signals:**
- `"pothole"`, `"asphalt"` → Road Damage · High
- `"sewage"`, `"manhole"` → Drainage & Sewage · Critical
- `"streetlight"`, `"dark stretch"` → Streetlight · Medium

---

## 📁 Project Structure

```
CityPulse---PBL-Project/
├── backend/                     # Python FastAPI backend
│   ├── main.py                  # All API routes & WebSocket endpoint
│   ├── models.py                # Pydantic models (IncidentModel, UserModel…)
│   ├── database.py              # MongoDB connection (Motor async client)
│   ├── ai_service.py            # Keyword-based AI triage engine
│   ├── seeds.py                 # Demo users, departments & SLA seed data
│   └── websocket.py             # WebSocket connection manager
│
├── src/                         # React frontend (TanStack Start)
│   ├── routes/                  # File-based routing
│   │   ├── index.tsx            # Landing page
│   │   ├── login.tsx            # Authentication
│   │   ├── register.tsx         # Citizen registration
│   │   ├── _console.tsx         # Auth-gated layout wrapper
│   │   ├── _console.admin.*     # Admin-only pages (dashboard, AI, SLA, audit)
│   │   ├── _console.citizen.*   # Citizen portal (home + report form)
│   │   ├── _console.incidents.* # Incident list & detail view
│   │   ├── _console.analytics.tsx
│   │   ├── _console.map.tsx     # Live incident map
│   │   ├── _console.officer.tsx
│   │   ├── _console.field.tsx
│   │   ├── _console.workforce.tsx
│   │   └── _console.notifications.tsx
│   │
│   ├── components/
│   │   ├── app/                 # Feature-specific components
│   │   │   ├── AppShell.tsx     # Main nav sidebar + shell
│   │   │   ├── IncidentMap.tsx  # Leaflet map component (lazy-loaded)
│   │   │   ├── IncidentDialogs.tsx
│   │   │   ├── charts.tsx       # Recharts analytics
│   │   │   └── ...
│   │   └── ui/                  # Radix UI primitives (shadcn-style)
│   │
│   ├── lib/
│   │   ├── store.tsx            # Global React context + localStorage state
│   │   └── nav.ts               # Role-based navigation config
│   │
│   └── styles.css               # Global styles (Tailwind + custom)
│
├── package.json                 # Node dependencies & scripts
├── vite.config.ts               # Vite build configuration
├── tsconfig.json                # TypeScript configuration
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

- **Node.js** ≥ 18 + npm (or bun)
- **Python** ≥ 3.11
- **MongoDB** running locally on port `27017` (or a MongoDB Atlas URI)

---

### Frontend Setup

```bash
# 1. Clone the repository
git clone <this-repository-url>
cd CityPulse---PBL-Project

# 2. Install dependencies
npm install

# 3. Start the development server
npm run dev
```

The app will be available at **http://localhost:5173**

Other useful scripts:
```bash
npm run build        # Production build
npm run preview      # Preview production build
npm run lint         # ESLint check
npm run format       # Prettier format
npm run test         # Run Vitest unit tests
```

---

### Backend Setup

```bash
# 1. Navigate to backend
cd backend

# 2. Create & activate a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux

# 3. Install Python dependencies
pip install fastapi uvicorn motor pydantic

# 4. (Optional) Configure environment variables
# MONGODB_URL defaults to mongodb://localhost:27017
# DATABASE_NAME defaults to smartcity_nexus
set MONGODB_URL=mongodb://localhost:27017
set DATABASE_NAME=smartcity_nexus

# 5. Start the FastAPI server
uvicorn main:app --reload --port 8000
```

The API will be live at **http://localhost:8000**  
Interactive Swagger docs: **http://localhost:8000/docs**

> **Note:** On first startup, the backend auto-seeds demo departments, SLA rules, and user accounts if the collections are empty.

---

## 📡 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/state` | Fetch full app state (incidents, users, departments, etc.) |
| `POST` | `/api/incidents` | Submit a new incident report |
| `PATCH` | `/api/incidents/{id}/assign` | Assign incident to department/officer |
| `PATCH` | `/api/incidents/{id}/assign-worker` | Assign a field worker |
| `PATCH` | `/api/incidents/{id}/status` | Update incident status |
| `PATCH` | `/api/incidents/{id}/priority` | Change priority (recalculates SLA deadlines) |
| `POST` | `/api/incidents/{id}/timeline-note` | Add a note to the incident timeline |
| `POST` | `/api/incidents/{id}/escalate` | Escalate incident with a reason |
| `POST` | `/api/incidents/{id}/ai-review` | Accept / Edit / Reject AI suggestion |
| `POST` | `/api/notifications/{id}/read` | Mark notification as read |
| `POST` | `/api/notifications/read-all` | Mark all notifications as read |
| `PUT` | `/api/sla` | Update SLA policy rules |
| `POST` | `/api/users` | Create a new user |
| `PATCH` | `/api/users/{id}/toggle-active` | Activate / deactivate a user |
| `POST` | `/api/reset-demo-data` | Clear all incidents (keep users & departments) |
| `WS` | `/ws` | WebSocket for real-time broadcasts |

---

## 🔑 Demo Credentials

| Role | Email | Password |
|---|---|---|
| **Admin** | `admin@nexus.demo` | `demo123` |
| **Officer (Road Dept.)** | `rohan@nexus.demo` | `demo123` |
| **Field Worker** | `suresh@nexus.demo` | `demo123` |
| **Citizen** | `aarav@citizen.demo` | `demo123` |

---

## 🤝 Contributing

This is a **PBL (Project-Based Learning)** academic project. Contributions, feedback, and suggestions are welcome!

1. Fork this repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m "feat: add your feature"`
4. Push to the branch: `git push origin feature/your-feature`
5. Open a Pull Request

> ⚠️ **Important:** Do **not** force-push, rebase, or amend commits that are already pushed. This project is connected to [Lovable](https://lovable.dev) and rewriting published history breaks the sync.

---

## 📄 License

This project was created as part of a **Project-Based Learning (PBL)** curriculum. All rights reserved by the project authors.

---

<div align="center">
  <strong>Built with ❤️ for smarter cities</strong><br/>
  <sub>CityPulse — PBL Project | Powered by FastAPI + React + MongoDB</sub>
</div>
