---
layout: page
title: Candidate Sourcing & Outreach Platform
description: Desktop recruiting platform for discovering medical candidates, verifying contacts, and running outreach workflows
importance: 5
category: work
---

A desktop recruiting platform built for healthcare staffing teams to discover relevant candidates, verify their contact details, and manage outreach from a shared database. The system combines an embedded browser scraping engine, verification workflows, recruiter collaboration features, and messaging/export tooling in one Electron + Next.js application.

## Problem it solved

- Recruiters manually searched Google/LinkedIn for role + city combinations and copied profiles into spreadsheets.
- LinkedIn profiles rarely exposed reliable personal contact details, forcing slow manual lookup.
- Same-name candidates created high wrong-contact risk (wrong person = wasted outreach/compliance risk).
- Outreach, deduplication, and team visibility were fragmented across tools.

## Core capabilities

- **Candidate discovery (Google X-ray + LinkedIn)**
  - Role/city/area-based search planning with resume-able runs
  - LinkedIn profile extraction and US-location filtering
  - Open-to-work signal capture
- **Contact verification**
  - Spokeo-based verification flow that confirms identity by matching LinkedIn profile before storing contacts
  - Best-email/phone selection and reason tracking for "not found" cases
- **Shared candidate CRM**
  - Search/filter/sort candidates, dedupe by contact signals, merge records
  - Recruiter ownership/scoping and do-not-contact handling
- **Outreach workflows**
  - Email (Gmail/Outlook OAuth) + SMS (Twilio) sending
  - Templates, placeholders, queued delivery, retries, automations
- **Operations tooling**
  - Excel/CSV/PDF/JSON exports
  - API keys + HTTP endpoints for automation
  - Analytics/settings/admin management

## In-depth implementation

### 1) Desktop architecture (Electron + Next.js)
- Built as an **Electron desktop app** hosting a local Next.js (App Router) application.
- Main process responsibilities:
  - start/manage the Next.js server process
  - expose a loopback control channel for scrape operations
  - manage secure IPC handlers and PDF printing
- Preload bridge exposed a typed `window.desktop` API for browser control, scrape runs, history, and desktop-only actions.
- This gave a web-style UI with native desktop capabilities needed for scraping and local workflows.

### 2) Embedded browser scraping engine
- Implemented a custom scraping engine using Electron `WebContentsView` (separate persistent partition).
- Added a visible browser surface for user actions (sign-in/CAPTCHA) plus hidden windows for background extraction.
- Built a stateful scrape run pipeline:
  1. generate Google X-ray queries (role + place variants, open-to-work variants)
  2. scan Google results and extract candidate cards
  3. resolve/normalize LinkedIn profile URLs
  4. open LinkedIn profiles (hidden) when location is unclear
  5. verify contacts (Spokeo) and persist progress
- Included protections/safety behaviors:
  - detects Google bot-check / off-target results and stops safely
  - randomized pacing/delays and per-run progress persistence
  - resume behavior for repeated searches
  - avoids guessing ambiguous locations (marks unknown rather than wrong)

### 3) Candidate parsing and location intelligence
- Wrote dedicated parsing/matching helpers for:
  - LinkedIn URL normalization and person-name extraction
  - US location parsing and state/city matching
  - handling ambiguous cases (e.g., state/country name collisions, metro aliases, truncated snippets)
- Location verdict logic classified profiles as keep / foreign / elsewhere / unknown.
- “Unknown” profiles were handled conservatively to protect data quality.

### 4) Contact verification (identity-first)
- Implemented Spokeo verification as an identity-matching problem, not just name lookup.
- Verification flow:
  - derive searchable person name (including LinkedIn slug fallback when last name hidden)
  - query Spokeo by narrowing strategy (city+state → state → broad)
  - parse candidate profiles and compare against target LinkedIn URL
  - accept contact details only when profile evidence matches the same LinkedIn identity
- Captured structured “not found” reasons (no profiles, no match, throttled/unread pages, etc.) for transparency.
- Ranked/stored best emails/phones (including best-match signals) for outreach usability.

### 5) Data model and persistence (PostgreSQL)
- Used a **PostgreSQL**-backed schema (with local/embedded + shared DB support modes in the app architecture).
- Modeled core entities:
  - users/sessions/roles and permissions
  - candidates, candidate aliases, emails, phones, owners
  - message templates, automations, message outbox/history
  - OAuth states/mail accounts/integration settings/api keys
- Implemented dedupe/merge logic:
  - merge duplicate candidates while preserving emails/phones/owners/history
  - store merged LinkedIn aliases so future scrapes map to the canonical record
- Added recruiter ownership scoping so recruiters see/manage their own pipeline where required.

### 6) Messaging system (email/SMS) with outbox delivery
- Built unified outreach flows for email and SMS with template placeholders.
- Email:
  - OAuth-based Gmail/Microsoft account connection
  - token refresh/storage and send APIs (provider-specific handling)
- SMS:
  - Twilio integration with phone normalization/validation
- Delivery architecture:
  - queued messages (outbox) with send statuses (`queued/sending/sent/failed`)
  - retry support and background processing loop
  - idempotency-minded safeguards for automation-triggered sends
- Added automations to message newly verified candidates based on rules/templates.

### 7) API, exports, and admin tooling
- Exposed authenticated API endpoints (API key based) for starting scrape runs and pulling candidate/profile data.
- Built export system (CSV/Excel/PDF/JSON) for selected or filtered candidates/search results.
- Admin/settings features included role-based team management, integration configuration, key management, and operational visibility.

## Tech stack

- **Desktop:** Electron (main/preload/IPC), embedded browser (`WebContentsView`)
- **Frontend:** Next.js, React, TypeScript, Tailwind CSS
- **Backend:** Next.js server actions / API routes
- **Database:** PostgreSQL (shared/local modes), SQL migrations
- **Integrations:** Google/LinkedIn/Spokeo scraping flows, Gmail/Microsoft OAuth, Twilio
- **Auth/Security:** session auth, role permissions, encrypted secrets/tokens (app-level), API keys

## Engineering highlights

- Identity-safe enrichment: contacts are stored only after LinkedIn-profile-backed verification.
- Scraper resilience with conservative accuracy (fail/skip instead of guessing wrong person).
- End-to-end workflow in one system: discovery → verification → CRM → outreach → reporting.
- Desktop-native scraping + web-app UX in a single product architecture.
