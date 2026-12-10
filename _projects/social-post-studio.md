---
layout: page
title: Social Post Studio
description: AI-powered social media design, scheduling, publishing, and engagement analytics platform
importance: 2
category: work
---

**Social Post Studio** is an internal social media operations platform built to help a marketing team create on-brand posts, schedule them across multiple networks, publish reliably, and track performance from one place. It combines AI-assisted creative generation with production workflow tooling (scheduling, account connections, retries/failures, and analytics sync).

## Problem it solved

- Designing hiring/festival posts manually took too long and required repetitive copy/layout work.
- Brand consistency (logo placement, wording, tone, colors) was easy to break across posts.
- Posting across multiple platforms required separate logins/tools and manual timing.
- Teams had poor visibility into publish status, failures, and post-level engagement.

## Core capabilities

- **AI post creation from references**
  - Create posts from a Pinterest search result, pasted Pinterest URL, or uploaded reference image.
  - Two creation modes: **Exact copy** (recreate/rebrand a reference) and **Inspired** (new composition based on reference style).
  - Supports hiring posts and festival/greeting posts with structured, reusable copy rules.
- **Multi-platform scheduling & publishing**
  - Schedule posts for Facebook, Instagram, LinkedIn, YouTube, and TikTok (with platform-specific constraints).
  - Per-platform captions, post formats, and media requirements.
  - "Post now", reschedule, cancel, and status tracking.
- **Engagement tracking**
  - Syncs likes/comments/shares/views and recent comments where platform APIs allow.
  - Dashboard summaries and per-post performance views.
- **Account connection management**
  - OAuth/connect flows per platform, token storage/refresh handling, reconnect prompts, and health/expiry visibility.

## In-depth implementation

### 1) AI creative generation pipeline (Gemini)
- Built a reference-based generation flow using **Google Gemini** image + text models.
- For **Inspired** mode:
  - Generated a structured design blueprint from the reference (layout/style direction) using a text model.
  - Produced the final image using the logo + reference + blueprint + strict brand/copy rules.
- For **Exact** mode:
  - Edited the reference while preserving composition and swapping in brand elements/copy.
- Requested high-resolution outputs (4K target) with aspect-ratio handling and fallback/retry logic when a model rejected a ratio.

### 2) Automated art-director review and correction loop
- Added a second-pass QA loop after generation to catch issues humans usually miss.
- A Gemini text-model review returned structured JSON findings (wording issues, logo issues, layout concerns, publish readiness/score).
- Implemented deterministic checks in code for things models judge poorly:
  - measured logo clear-space/placement and edge crowding (edge/detail analysis)
  - validated wording/copy constraints against required content
- If issues were found, ran up to **2 correction passes** with time/budget guards:
  - regenerated/fixed the creative
  - for logo problems, removed the bad logo placement and recomposited the real logo using **Sharp** in a clean region
- Kept the best candidate output and never blocked delivery on a review failure (fail-safe behavior).

### 3) Scheduling system and publisher architecture
- Designed a MySQL-backed scheduling model (`scheduled_posts`, accounts/tokens, engagement tables).
- Stored uploaded media on disk using **content-addressed filenames (SHA-256)** to dedupe files and support immutable caching.
- Implemented validation shared across UI/server for:
  - post timing rules (lead time / late handling)
  - per-platform format/media requirements
  - caption limits and per-platform payload shape
- Publisher ran on a cron loop (Node runtime) and used **atomic DB claims** to prevent double-posting:
  - claim due rows with conditional status update
  - process claimed rows only
  - mark published/failed with human-readable error reasons
- Added defensive behavior for interrupted sends (stuck publishing rows marked failed with guidance) and no blind retries (to avoid duplicate posts).

### 4) Platform integrations (publishing + auth)
- Integrated platform APIs with per-platform publishing modules:
  - **Meta Graph API** (Facebook Pages + Instagram publishing)
  - **LinkedIn** image posting
  - **YouTube** resumable upload flow
  - **TikTok** content posting flow (with environment-specific connection handling)
- Implemented OAuth/connect flows and callback handling for account linking.
- Stored account tokens securely (encrypted at rest when configured) and tracked expiry/reconnect state.
- Added account health checks and reconnect-required states surfaced in UI.

### 5) Engagement sync and analytics
- Built an engagement sync worker with platform-aware pacing.
- Used age-based refresh cadence (new posts sync more frequently than old posts).
- Added rate-limit-aware backoff/pausing and per-platform/account error classification.
- Persisted metrics and comments in DB tables and exposed dashboard summaries (30-day totals) and per-post detail panels.
- Manual refresh endpoint/UI with throttling to prevent API overuse.

### 6) Reliability and safety engineering
- Centralized platform/network/DB error classification into actionable categories (reconnect, permission, rate limit, unavailable, etc.).
- Idempotent-ish scheduling/publishing behavior via DB state transitions and atomic claims.
- Request-origin checks on mutating endpoints and in-memory limits on expensive AI endpoints.
- Media path validation and safe file serving to prevent traversal issues.

## Tech stack

- **Frontend:** Next.js, React, TypeScript, Tailwind CSS
- **Backend:** Next.js API routes (Node runtime), node-cron
- **Database/Storage:** MySQL, local media storage
- **AI:** Google Gemini (image/text), OpenRouter (hashtags)
- **Media/Image Processing:** Sharp
- **Integrations:** Meta Graph API, LinkedIn API, YouTube Data API, TikTok API, Pinterest source fetching

## Engineering highlights

- AI output quality improved with a measurable review/correction loop (not just one-shot generation).
- Publishing safety prioritized over naive retries to avoid duplicate social posts.
- Practical production-minded design: token lifecycle handling, rate-limit pacing, and clear operator-facing failure states.
