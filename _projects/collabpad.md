---
layout: page
title: CollabPad
description: Real-time collaborative code editor with CRDT sync, live cursors, role-based access, and persistent rooms
importance: 7
category: work
---

**CollabPad** is a real-time collaborative code editor where multiple people can open the same room and edit a shared document together. Changes sync instantly, remote cursors show each participant's name/color, and the server enforces role-based permissions (owner/editor/viewer). Documents persist in SQLite so rooms survive restarts.

## Core capabilities

- **Real-time collaborative editing:** multiple users edit the same document with conflict-free convergence (Yjs CRDT).
- **Live presence:** remote cursors/selections and participant list with server-assigned names/colors.
- **Role-based access control:** owner/editor/viewer roles; viewers can read/presence but cannot modify the document.
- **Shareable room links:** edit link and view-only link per room (no signup required).
- **Persistent rooms:** room content and Yjs document state stored in SQLite; rooms survive backend restarts.
- **Session-based identity:** per-tab session (`sessionStorage`) so two tabs act as separate participants for realistic collaboration/testing.

## Architecture

- **Frontend:** Next.js 16 (App Router) + React 19 + CodeMirror 6
- **Backend:** Node.js + Express 5 + `ws` + Yjs/y-protocols
- **Storage:** SQLite via Node's built-in `node:sqlite` (WAL mode)
- **Sync protocol:** Yjs CRDT over WebSocket, wire-compatible with `y-websocket` 3.x

```text
Browser (Next.js + CodeMirror + Y.Doc/Awareness)
  <-> WebSocket (/ws/<room>?token=...&clientId=...)
Backend (Express + ws)
  - validates session/token/role on upgrade
  - hosts per-room Y.Doc + Awareness + sockets
  - persists room content + encoded Yjs state to SQLite
```

## Implementation details

### 1) Room/session flow
- REST API creates/joins rooms and returns session token, role, share links, and WS base URL.
- WebSocket upgrade is rejected before accept unless token is valid, unexpired, belongs to room, and clientId is valid.
- Yjs sync-step1/step2 exchanges full document state on connect.

### 2) CRDT sync and editor integration
- CodeMirror 6 bound to `Y.Text` via `y-codemirror.next`.
- Local edits become Yjs updates; server applies them to authoritative room doc and broadcasts to other sockets.
- Yjs guarantees convergence across concurrent edits.

### 3) Server-side access control (security/enforcement)
- Role is resolved from server-side session (not client-supplied).
- Viewers: document updates are dropped and client receives auth/permission message (empty handshake update still allowed for sync).
- Awareness updates are filtered to sender's own clientId (prevents spoofing another user's presence).
- Server rewrites awareness identity (`id,name,color,role`) so clients cannot impersonate or pick arbitrary colors.
- Malformed/unknown frames are ignored safely.

### 4) Identity and presence
- Display names sanitized (control chars stripped, whitespace collapsed, length capped).
- Duplicate names disambiguated ("Sam", "Sam 2"...).
- Colors assigned from fixed server palette (prefers unused colors).
- Presence/cursor state is ephemeral (not persisted).

### 5) Persistence model
- Every document change schedules a debounced save (~750ms).
- Saves both human-readable `content` snapshot and encoded Yjs `doc_state` (authoritative for restore).
- Last disconnect flushes immediately; SIGINT/SIGTERM flush all rooms before exit.
- Lazy room rehydration on first access after restart.
- Session tokens persisted with 12-hour TTL.

### 6) Data model (SQLite)
- `rooms(id, content, doc_state, created_at, updated_at)`
- `sessions(token, room_id, user_id, name, color, role, created_at, expires_at)`

## Tech stack

- **Frontend:** Next.js 16, React 19, TypeScript, CodeMirror 6, y-codemirror.next, y-websocket
- **Backend:** Node.js, Express 5, ws, Yjs, y-protocols
- **DB:** SQLite (`node:sqlite`, WAL)
- **Tooling:** npm workspaces, TypeScript, node:test

## Engineering highlights

- Correct CRDT-based collaboration instead of manual OT/conflict handling.
- Server-authoritative permissions and identity (not trusting client role/presence).
- Practical persistence strategy (debounced saves + immediate flush on shutdown/last leave).
- Simple, no-signup UX with secure-enough session-token room access model.
