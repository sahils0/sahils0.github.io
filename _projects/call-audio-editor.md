---
layout: page
title: Call Audio Editor
description: Desktop-style waveform audio editor for call recordings with timestamp-safe edits, fast exports, and QA tracking
importance: 4
category: work
---

**Call Audio Editor** is a browser/Electron audio editor built for QA teams working with call recordings. It focuses on fast review and cleanup of long calls while preserving timestamp meaning during edits. The editor combines waveform + transcript-assisted workflows with practical export/compression options and lightweight team usage tracking.

## Problem it solved

- Teams needed a simple call-editing tool that felt familiar (classic desktop-editor workflow) but ran in a modern web/desktop stack.
- Editing long recordings is memory-heavy and error-prone, especially when timestamps must remain meaningful.
- Exported files were often too large for sharing (email/chat workflows).
- QA teams needed basic visibility into daily editing output without a heavy backend.

## Core capabilities

- **Waveform editing for long recordings**
  - Open/play/seek/zoom/select audio with waveform visualization
  - Cut, copy, paste, delete, trim, silence, fade, amplify, normalize, reverse
- **Timestamp-safe editing model**
  - Non-destructive cut regions (visual gray blocks) instead of destructive timeline shifts
  - Pinned pasted clips that play inline without moving the original timeline markers
- **Audio enhancement and utilities**
  - Gain/volume adjustments, fades, EQ/filtering, echo, speed regions
  - Selection-based operations and clip-level gain editing
- **Export/compression workflows**
  - Save/export in practical formats and sizes for sharing
  - MP3 export pipeline and compression presets (quality/size tradeoffs)
- **Desktop + browser delivery**
  - Runs in browser and packaged Electron desktop mode
- **QA productivity tracking**
  - Tracks completed call edits per user/day (Firebase-backed)

## In-depth implementation

### 1) Audio engine and waveform rendering
- Built a custom editor UI using plain JavaScript modules (no frontend framework) with Canvas rendering for waveform/overlays.
- Decoded audio using Web Audio APIs and kept editing operations on in-memory channel buffers.
- Implemented efficient waveform summaries (min/max block summaries) for responsive rendering/zooming on long recordings.
- Rendered interactive overlays for:
  - selections/cursor/playhead
  - cut regions (skipped during playback/export)
  - pinned clips/inserts
  - speed/volume markers and region badges

### 2) Non-destructive timeline model (timestamp-safe)
- Designed edits around overlay metadata instead of constantly rewriting the full source buffer.
- **Cuts** are stored as ranges and skipped in playback/export, while preserving original timeline context.
- **Pasted clips** are stored as pinned inserts at positions (with gain metadata) and mixed into effective playback/export output.
- This approach makes common edit operations fast and avoids destructive timeline drift.

### 3) Playback architecture for long files
- Implemented a segment-based playback scheduler using Web Audio API.
- Playback skips cut regions and inserts pinned clips at the correct moments.
- Added chunked/scheduled buffering to keep memory stable for long-duration audio.
- Supported transport controls (play/pause/stop/seek/loop behaviors) and live meters.

### 4) Export and compression pipeline
- Implemented multiple output strategies depending on edit type:
  - original-bytes passthrough when unchanged
  - MP3 frame-splicing path for cut-only edits (lossless relative to re-encode)
  - encoded export path for processed audio (MP3/WAV paths)
- Added compression dialog/workflow with size-vs-quality presets and A/B comparison flow for user review before saving.
- Included guardrails for email-friendly output sizes and practical defaults for call recordings.

### 5) Editing tools and DSP operations
- Implemented core DSP/effects in modular utilities:
  - gain/amplify/normalize/silence/fade/invert/reverse
  - filtering (biquad-based EQ/filter options)
  - echo and time/speed-related processing
- Supported selection-based processing (apply to range) and full-wave operations.
- Added undo/redo stacks and state snapshots for editing safety.

### 6) Desktop packaging and team workflow support
- Packaged the app with Electron for Windows desktop use.
- Added local file handling UX and desktop-friendly behaviors.
- Integrated Firebase-based tracking for per-user daily completed call edits (lightweight productivity reporting).
- Implemented login/session gating and basic account-aware UI state for team usage.

## Tech stack

- **Frontend/Core:** JavaScript (ES modules), HTML, CSS, Canvas
- **Audio:** Web Audio API, custom DSP utilities, waveform summarization
- **Encoding/Export:** WAV/MP3 pipelines, MP3 frame splicing, compression utilities
- **Desktop:** Electron
- **Backend services (lightweight):** Firebase (auth/session usage + edit tracking)

## Engineering highlights

- Timestamp-safe edit model (cuts/skips/inserts) designed for call-review workflows.
- Memory-conscious playback/rendering choices for long recordings.
- Practical export strategy that avoids unnecessary recompression when possible.
- Familiar editor UX with modern web-tech implementation.
