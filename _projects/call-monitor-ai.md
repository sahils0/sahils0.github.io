---
layout: page
title: Call Monitor AI
description: Desktop call QA platform for transcription, compliance scoring, analytics, and transcript-synced audio editing
importance: 3
category: work
---

**Call Monitor AI** is a desktop QA workstation for call centers that automates the most time-consuming parts of call auditing. It ingests call recordings, transcribes them with speaker labels, evaluates calls against a compliance scorecard, and gives QA teams a transcript-driven audio editor for fast review and cleanup.

## Problem it solved

- Manual QA review required listening to full recordings and filling long compliance checklists by hand.
- Raw transcripts were noisy (speaker confusion, misheard brand/agent names, missing word timings).
- QA teams needed both **analysis** (scores/insights) and **editing** (trim/export clips) in one workflow.
- Managers needed aggregate visibility (scores, trends, agent performance) instead of scattered notes.

## Core capabilities

- **Batch upload and processing queue**
  - Drag/drop single files or folders of recordings
  - Parallel processing states, retry/backoff handling, cancel/pause controls
- **Multi-provider transcription pipeline**
  - Speaker-labeled transcripts with fallback providers
  - Word-level timestamps (or alignment pass when missing)
- **Compliance scoring (37-point QA rubric)**
  - Deterministic scoring engine around LLM judgments (pass/fail/NA + evidence)
  - Category breakdown, feedback, and coaching guidance
- **Transcript studio (editor)**
  - Waveform player + transcript view with word-level karaoke sync
  - Non-destructive audio editing from waveform or transcript actions
  - Export edited audio (WAV)
- **Analytics and reporting**
  - QA score trends, sentiment/category views, agent performance summaries
  - Call history/search/filter and review workflows
- **Desktop packaging**
  - Electron app with embedded local Next.js server for Windows use

## In-depth implementation

### 1) Ingestion and transcription orchestration
- Built an upload pipeline that decodes audio in the browser, computes waveform peaks, and sends files to a Next.js API for transcription.
- Implemented a **provider fallback chain** to maximize completion rate:
  1. AssemblyAI (primary, diarization + word timings)
  2. Groq Whisper (fallback when configured)
  3. Local faster-whisper (offline fallback)
  4. Gemini transcription fallback (last resort)
- Normalized provider output into a common transcript schema (turns, speakers, timestamps, words).
- Added domain-specific post-processing:
  - pseudo-name normalization / agent-name correction
  - brand-name cleanup
  - turn consolidation to merge fragmented same-speaker segments

### 2) Word timing alignment and playback accuracy
- Added a dedicated alignment step (`/api/align`) for transcripts lacking reliable word timings.
- Reconstructed word-level timing using alignment logic (anchor matching + interpolation) against provider word timestamps.
- Re-mapped timings through edit operations when a recording had already been modified, so highlights stayed accurate after cuts.
- Stored alignment metadata and backups before overwriting records for safety.

### 3) Transcript-synced audio editor (core engineering piece)
- Built a custom editor (not waveform-library based) using Web Audio API + Canvas.
- Used a **non-destructive segment timeline model**:
  - original audio remains intact
  - edits produce a segment list (cut/paste/skip regions) that is played back seamlessly
  - flattened PCM is generated only for export
- Implemented editing actions from both UI surfaces:
  - waveform selection cut/copy/paste/delete
  - transcript row deletion
  - transcript text edits that diff removed words and remove matching audio spans
- Added precision helpers:
  - silence snapping around cut boundaries to avoid clipped words
  - anti-click fade handling in playback scheduling
  - playhead sync with output latency compensation for karaoke highlighting
- Built undo/redo history with memory-aware snapshots (timeline/ops/peaks metadata, limited heavy buffers).
- Persisted edit operations and reconstructed state on reload.

### 4) QA evaluation engine (LLM + deterministic scoring)
- Created a 37-parameter compliance rubric tailored to the call script.
- LLM (Gemini) is used for judgment/explanations/evidence extraction, but **final scoring is computed in code** for consistency:
  - fixed weights totaling 100
  - fatal-rule handling
  - category-level score breakdown
- Added robust JSON parsing/repair for imperfect model outputs and retry/backoff for transient API failures.
- Stored evaluation artifacts (score, breakdown, feedback, checklist evidence) per call record for review/audit history.

### 5) Data/storage model and performance choices
- Used local JSON-file persistence for call records (`data/calls`) plus uploaded audio files (`public/uploads`) for a simple desktop-friendly deployment model.
- Implemented safe file writes and server-side ID allocation to avoid race issues during batch uploads.
- Cached waveform peaks in IndexedDB (binary) for fast reloads and lower browser storage overhead.
- Cached call summaries in localStorage (without heavy transcript payloads) for instant UI loads and background refresh.
- Streamed audio via range-enabled API routes to support seeking in the browser.

### 6) Desktop/runtime integration
- Wrapped the app in **Electron** and booted a local Next.js server process/window lifecycle.
- Added desktop-focused behaviors (reopen existing server port, app logging/error dialog, shortcuts/reload/devtools).
- Supported optional local Python transcription runtime (`faster-whisper`) for offline fallback.

## Tech stack

- **Frontend:** Next.js, React, TypeScript, CSS Modules, Canvas
- **Backend:** Next.js API routes (Node.js)
- **Desktop:** Electron
- **Audio:** Web Audio API, waveform peak generation, WAV export
- **AI/Transcription:** AssemblyAI, Gemini, Groq Whisper (optional), faster-whisper (local fallback)
- **Storage:** Local JSON files, local audio files, IndexedDB, localStorage

## Engineering highlights

- Hybrid AI system: LLM for judgment, deterministic code for scoring.
- Non-destructive transcript/audio editing model with replayable edit ops.
- Multi-provider transcription fallback strategy for reliability.
- Performance-aware UI for long recordings (chunked scheduling, cached peaks, lightweight list caching).
