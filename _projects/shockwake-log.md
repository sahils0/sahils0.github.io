---
layout: page
title: Shockwake Log (swl)
description: C++17 real-time log anomaly detection tool that captures incident context, writes reports, and sends webhook alerts
importance: 8
category: work
---

**Shockwake Log (`swl`)** is a Linux log monitoring and incident-capture tool written in C++17. It watches log files in real time (inotify), detects failure signals (keywords or regex), and when something goes wrong it saves the **context around the failure** (lines before + after) into an incident report. It can also send webhook alerts (Slack/Discord/etc.) with retry handling.

The core idea is: don't just capture the error line — capture enough surrounding evidence to debug *why* it happened.

## What problem it solves

- Production/app logs are noisy and failures are often only understandable with nearby context.
- Manually grepping logs after an incident is slow and error-prone.
- You need a lightweight monitor that works on a single Linux machine without a heavy observability stack.
- Alerts are useful, but alerts without context force extra SSH/log-hunting work.

## Core capabilities (feature-complete view)

### 1) Real-time log monitoring (inotify)
- Watches log files for live changes using Linux `inotify`.
- Poll-based event loop reads only new lines as files grow.
- Handles common log rotation cases (move/truncate patterns) via directory/file watch handling.
- Graceful shutdown on SIGINT/SIGTERM with buffer/cleanup handling.

### 2) Trigger detection (keywords + regex)
- Matches log lines against configurable **triggers**.
- Supports plain keyword matching and POSIX regex patterns.
- Converts common PCRE-style shorthands (`\s`, `\d`, `\w`) to POSIX-compatible equivalents for usability.
- Supports **exclude patterns** to skip noisy/known-benign lines (e.g. healthchecks, DEBUG noise).
- Per-trigger cooldown to avoid alert/report spam during incident storms.

### 3) Context capture (the main feature)
- Maintains a fixed-size **ring buffer** of recent log lines (pre-trigger context).
- On trigger match, captures:
  - pre-context snapshot (last N lines from ring buffer)
  - trigger line
  - trailing post-context lines (configurable)
- Writes a structured incident report file containing the full context window.
- This gives "what happened + what led up to it + what happened immediately after" in one artifact.

### 4) Incident report management
- Incident files are written locally for later inspection.
- `swl incidents` lists recent incident reports.
- `swl logs` follows the latest incident file for quick viewing.
- Configurable incident output directory.
- Timestamped/escaped output handling for safe report formatting.

### 5) Webhook alerting
- Optional webhook delivery when a trigger fires.
- Works with generic webhook endpoints (Slack/Discord/custom receivers).
- JSON payload includes incident/context details.
- Retry queue with configurable retry attempts and retry delay.
- SSL verification enabled by default (`--no-ssl-verify` available for trusted self-signed environments).

### 6) Config system (CLI + config file + auto-discovery)
- Works with zero config for quick start (`swl`, or `swl /path/to/log`).
- Generates starter config with `swl init` (`.swl.conf`).
- Config auto-loading order (first found wins):
  1. `./.swl.conf`
  2. `~/.config/swl/config`
  3. `/etc/swl/config`
- Supports config-file and CLI-driven operation (`--config`, per-option overrides).
- Auto-discovers logs when no explicit log path is provided.

### 7) Runtime operations / subcommands
- `swl` — monitor logs (default mode)
- `swl init` — generate config file
- `swl status` — live status/dashboard (config/runtime/uptime/incidents info)
- `swl incidents` — list recent incident reports
- `swl logs` — follow latest incident
- `swl stop` — stop running instance
- `swl clean` — stop and remove generated files

### 8) Security and process-hardening features
- **Privilege dropping:** can start as root to open protected logs, then drop to a target user (`--user`) via `setuid`/`setgid`.
- **FD safety:** opens descriptors with `O_CLOEXEC` / `IN_CLOEXEC` to avoid leaking into child processes.
- **Signal-safe shutdown:** handlers use async-signal-safe `_exit()` path.
- **Secure defaults:** webhook SSL verification on by default.
- **PID file support:** PID file handling for stop/clean lifecycle management.
- **Operational guidance:** config/incident permission recommendations and systemd hardening example (docs).

## Configuration options (detailed)

- `--log <path>`: log file to monitor (or auto-discover)
- `--webhook <url>`: webhook endpoint for alerts
- `--config <file>`: explicit config file path
- `--triggers <k1,k2,...>`: trigger keywords/regex patterns (default `FATAL,ERROR`)
- `--exclude <e1,e2,...>`: exclude patterns to suppress noisy matches
- `--window <n>`: number of pre-context lines kept/captured (default `100`)
- `--trailing <n>`: number of post-trigger lines captured (default `20`)
- `--cooldown <sec>`: minimum seconds between same-alert emissions (default `60`)
- `--retries <n>`: webhook retry attempts (default `3`)
- `--retry-delay <ms>`: delay between webhook retries (default `1000`)
- `--no-ssl-verify`: disable webhook SSL cert verification
- `--max-line-length <n>`: max chars per log line (default `8192`)
- `--user <user>`: drop privileges after opening log file
- `--pid-file <path>`: PID file path used by stop/clean/status workflows

### Example config (`.swl.conf`)

```ini
log = /var/log/app.log
webhook = https://hooks.slack.com/services/xxx
triggers = FATAL,ERROR,WARN
excludes = DEBUG,healthcheck
window = 100
trailing = 20
cooldown = 60
```

## Architecture (internal modules)

### Core components
- **`inotify_watcher`** — watches file changes/rotation using Linux inotify; exposes FD for polling; thread-safe shutdown via atomics.
- **`log_scanner`** — trigger matching engine (keyword/regex) + exclude filtering + PCRE-shorthand normalization.
- **`ring_buffer`** — fixed-size circular buffer for pre-context; O(1) push, O(n) snapshot.
- **`webhook_alert`** — curl-based webhook POST, JSON payload, retry queue/delay/attempt handling.
- **`config`** — CLI/config parsing, defaults, auto-discovery, config-file loading.
- **`utilities`** — timestamps, JSON escaping, incident writing, privilege drop helpers.
- **`subcommands` / `status_dashboard`** — init/status/incidents/logs/stop/clean command implementations.
- **`main`** — wiring/orchestration and monitor loop entry.

### Data flow
1. inotify detects file change
2. monitor reads appended lines
3. scanner checks triggers/excludes
4. ring buffer keeps rolling pre-context
5. on match: snapshot pre-context + collect trailing lines
6. write incident report
7. optionally send webhook (with retries/cooldown)
8. continue watching

## Build, test, and performance

### Build
- **CMake (primary):** `cmake -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build -j$(nproc)`
- **g++ fallback:** single-command compile (no CMake required)

### Tests
- 7 suites / 165 tests (raw `assert()` + stdout), run via CTest
- Covers config, scanner, ring buffer, watcher, webhook, utilities, etc.

### Performance characteristics (from project docs)
- ~111KB binary
- ~2ms startup
- ~1.4M lines/sec (plain) / ~1.3M lines/sec (regex)
- ~9MB idle / ~10MB under load
- low FD footprint (no leaks)

## Tech stack

- **Language:** C++17
- **Platform:** Linux (inotify)
- **Networking:** libcurl (webhooks)
- **Build/Test:** CMake, Makefile wrappers, CTest
- **Packaging/ops:** systemd/init assets, man page, sample configs

## Engineering highlights

- Context-first incident capture (not just single-line alerts)
- Low-dependency, single-binary-friendly Linux tool
- Practical production features (cooldown, retries, exclude rules, privilege drop, rotation handling)
- Clear operational CLI (`status/incidents/logs/stop/clean`) for real usage
