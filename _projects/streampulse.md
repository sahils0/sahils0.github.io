---
layout: page
title: StreamPulse
description: Real-time URL and API health monitoring platform with async pipelines, time-series analytics, and live alerts
importance: 1
category: work
---

**StreamPulse** is a production-style monitoring platform for tracking the health of URLs and APIs in real time. You register endpoints to watch; the system continuously pings them on a schedule, records latency/status/uptime metrics, detects incidents with noise-reduction logic, and pushes live status updates to a dashboard.

It is built as a scalable backend-architecture project: ingestion is decoupled from storage using Kafka, time-series metrics are stored in TimescaleDB, Redis is used for rate limiting/caching/pub-sub, and workers are designed to scale horizontally (Kubernetes HPA).

## What the system does

- **Monitor management:** create/update/delete monitors with URL, HTTP method, check interval, timeout, expected status code, and SLA target.
- **Scheduled health checks:** a checker/dispatcher runs on schedule and executes HTTP checks (Axios) with timeout handling.
- **Metrics history:** stores every check result (status, response time, error, timestamp) for trend charts and uptime calculations.
- **Incident detection:** opens an incident only after consecutive failures (debounce), resolves it on recovery.
- **Live dashboard updates:** status changes are pushed to connected clients via SSE (Redis pub/sub fanout) instead of aggressive polling.
- **Operational visibility:** job/worker-oriented design with clear separation between API, producer, and consumers.

## Architecture

### Monorepo structure (pnpm workspaces)

- `apps/api` — Node.js + Express + TypeScript backend (auth, monitor CRUD, check scheduling/dispatch, metrics/alert APIs)
- `apps/web` — Next.js frontend dashboard (monitor list, detail charts, alert settings)
- `db/migrations` — SQL migrations for PostgreSQL + TimescaleDB schema
- `infra/docker` — local infrastructure (Postgres/TimescaleDB, Redis, Kafka/ZooKeeper/KRaft setup)
- `infra/k8s` — Kubernetes manifests and HPA-oriented scaling setup

### End-to-end data flow

1. **User/API config** is stored in PostgreSQL (`users`, `monitors`, alert config/incidents).
2. **Scheduler/check runner** picks active monitors and executes HTTP checks on their configured interval.
3. **Producer publishes results to Kafka** (`check-results`) immediately (fast write path) instead of blocking on DB writes.
4. **Metrics Worker (consumer group)** consumes `check-results`, batches records, and inserts into TimescaleDB.
5. **Alert Worker (consumer group)** consumes `check-results`, applies debounce logic, opens/resolves incidents, and publishes to `alert-events`.
6. **SSE/notification path** subscribes to Redis pub/sub (`monitor-updates`) and fans out live updates to browser clients.
7. **Dashboard/API reads** use TimescaleDB aggregates for charts and Redis-cached summaries for low-latency monitor cards.

### Why this architecture

- **Kafka decouples spikes:** check execution does not wait on DB insert latency; consumers process at their own pace.
- **TimescaleDB fits metrics:** hypertables + continuous aggregates make time-window queries (last 24h, uptime %, p95 latency) efficient.
- **Redis handles hot paths:** rate limiting, cached dashboard summaries, and real-time pub/sub are O(1)/low-latency operations.
- **Workers scale independently:** monitor producers, metrics writers, and alert processors can be scaled based on load/lag.

## Data model

- **`users`** — id (UUID), email, password_hash, created_at
- **`monitors`** — owner, name, URL, method, interval, timeout, expected_status, SLA target, active flag
- **`check_results` (TimescaleDB hypertable, partitioned by `checked_at`)** — monitor_id, checked_at, status_code, response_ms, status_ok, error_msg
- **`alerts/incidents`** — monitor_id, triggered_at, resolved_at, reason/state
- **Indexes:** monitor ownership/active lookups, and `(monitor_id, checked_at DESC)` for recent-history queries

## Implementation details

### 1) Auth and monitor API
- Express + TypeScript API with route/controller/service structure.
- Password hashing with `bcrypt` and JWT-based auth (RS256 flow).
- Request validation with Zod for monitor/config payloads.
- Monitor CRUD endpoints with ownership scoping.
- Environment-driven config (`.env`) for DB/Redis/Kafka/service settings.

### 2) Check execution pipeline (producer)
- Scheduler (`node-cron`) triggers due checks for active monitors.
- Each check captures response status, latency, success/failure, and error message.
- Results are normalized into a structured event payload and published to Kafka topic `check-results`.
- This keeps the checker responsive under high monitor counts because DB persistence is async.

### 3) Kafka topics and workers
- **Topics:** `check-results`, `alert-events`, `metrics-raw`
- **Metrics Worker:**
  - consumes `check-results`
  - batches rows for insert into `check_results` hypertable
  - reduces write amplification / DB pressure
  - updates downstream cache/materialized summaries
- **Alert Worker:**
  - consumes `check-results`
  - maintains per-monitor failure streak in Redis (`monitor:streak:{id}`)
  - increments on failure, resets on success/recovery
  - triggers alert/incident only after **3 consecutive failures** (debounce)
  - publishes incident lifecycle events to `alert-events`
- **Cache warmer/summary path:** refreshes Redis dashboard summaries after metrics batches for fast reads.

### 4) Alerting and incident lifecycle (noise control)
- Transient failures do not page immediately; debounce prevents alert storms.
- On threshold breach: create/open incident + emit alert event.
- On recovery: reset streak, resolve incident, emit recovery event.
- Alert config supports per-monitor settings (e.g., email/webhook toggles) in the design.

### 5) Real-time updates (SSE)
- SSE endpoint (`/events`) streams `text/event-stream` responses.
- Server subscribes to Redis pub/sub channel (e.g., `monitor-updates`) and forwards events to connected clients.
- Heartbeat pings keep connections alive through proxies/load balancers.
- Browser uses `EventSource` to update monitor badges/status live without polling loops.

### 6) Dashboard and analytics
- Next.js dashboard pages: login, monitors list, monitor detail.
- React Query for API data fetching/caching on the client.
- Recharts sparkline/latency charts for monitor detail views.
- Metrics API reads time-bucketed data (Timescale continuous aggregates, e.g. 1-minute buckets) for fast charts.
- Dashboard cards combine cached summary metrics (uptime/avg latency/recent status) with live SSE updates.

### 7) Redis usage (three roles)
- **Rate limiting:** sliding-window style counters (sorted-set/pipeline pattern) returning 429 on abuse.
- **Caching:** monitor summary/dashboard cache with TTL (e.g., ~30s) to avoid repeated heavy queries.
- **Pub/Sub:** fanout channel for status-change events consumed by SSE service.

### 8) Reliability, performance, and scaling
- **Batch inserts** for metrics ingestion.
- **Hypertable partitioning** for high-volume time-series writes.
- **Pre-aggregated reads** (continuous aggregates) for dashboard latency.
- **Debounced alerting** for signal quality.
- **Dockerized local infra** for reproducible dev (Postgres/TimescaleDB, Redis, Kafka).
- **Kubernetes + HPA plan:** scale worker replicas based on Kafka consumer lag (KEDA/external metrics pattern), not just CPU.

## API / modules (representative)

- `POST /auth/register`, `POST /auth/login`
- `GET/POST /monitors`, `GET/PATCH/DELETE /monitors/:id`
- `GET /monitors/:id/metrics?range=24h` (time-window metrics/aggregates)
- `GET /events` (SSE live updates)
- Internal workers: checker producer, metrics consumer, alert consumer, cache warmer

## Tech stack

- **Frontend:** Next.js, TypeScript, React Query, Recharts
- **Backend:** Node.js, Express, TypeScript, Zod, JWT, bcrypt, Axios, node-cron
- **Data/Infra:** PostgreSQL, TimescaleDB, Redis, Kafka, Docker, Kubernetes (HPA/KEDA-oriented)
- **Tooling:** pnpm workspaces, SQL migrations, multi-stage Docker builds

## Engineering focus

- Decoupled async architecture (producer/queue/consumers)
- Time-series data modeling and fast windowed queries
- Low-latency reads via caching + aggregates
- Alert correctness (debounce + incident lifecycle)
- Horizontal scalability path for workers and real-time delivery
