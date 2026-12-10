---
layout: page
title: SEO Platform
description: All-in-one SEO platform for technical audits, rank tracking, keyword research, content optimization, and reporting
importance: 6
category: work
---

An all-in-one SEO platform that consolidates technical SEO, rank tracking, keyword research, competitor analysis, and reporting into a single product. The system is built around real data sources (Google APIs, SERP providers, crawled site data, imports) and a background job architecture for long-running SEO workflows.

## Problem it solved

- SEO work is usually split across multiple tools (crawler, rank tracker, GSC/GA dashboards, spreadsheets, exports).
- Agencies/teams need repeatable workflows and historical tracking without relying on expensive all-in-one subscriptions for every workflow.
- Long-running tasks (crawls, syncs, checks) need reliable execution, retries, and progress visibility.
- Data from different tools/formats must be normalized into one usable system.

## Core capabilities

- **Project-based SEO workspace** (one project per domain/site)
- **Technical Site Audit** (crawler + issue detection + scoring + history)
- **Position Tracking** (daily keyword rankings, competitors, SERP features, visibility trends)
- **Page Speed / Core Web Vitals** (PageSpeed Insights + Lighthouse metrics)
- **Search Console & GA4 integrations** (traffic/query/page/performance insights)
- **Backlink analytics & gap analysis** (imports + link checks + comparisons)
- **Keyword research suite** (keyword ideas, overview, clustering/lists, gap analysis)
- **Content tools** (topic research, SEO briefs, content optimizer, on-page checks)
- **Reporting / exports / imports**
- **Operations dashboards** (jobs, errors, settings/system health)

## In-depth implementation

### 1) Application architecture (Next.js full-stack + worker)
- Built with **Next.js App Router** (server-rendered UI) and TypeScript.
- Feature modules organized by domain (`site-audit`, `position-tracking`, `search-console`, etc.) with:
  - service layer (DB/business logic)
  - server actions (mutations)
  - UI components
  - job specs/handlers where async work is needed
- Used a **shared SQL database** (SQLite/libSQL via Drizzle ORM; Turso-compatible) as the source of truth for both web app and worker.
- Added a separate **Node worker** process for long-running jobs (crawl, sync, checks) with polling, heartbeats, retries, and recovery.

### 2) Background jobs and scheduling
- Implemented a DB-backed job queue (`jobs` table) with atomic claiming and status tracking.
- Worker runtime supports:
  - job handlers by type
  - retries/backoff
  - heartbeats and orphan recovery
  - scheduler ticks for recurring tasks
- Added cron-route execution paths for short jobs in hosted environments (Vercel Cron) while keeping the same core job logic.
- Built operational visibility pages:
  - Jobs queue/history
  - Error log
  - system health/status checks

### 3) Site Audit crawler and analysis engine
- Built a custom crawler (BFS-style) with:
  - robots.txt and sitemap handling
  - redirect chain capture
  - URL normalization/deduping
  - metadata/content extraction (headings, links, canonicals, etc.)
  - throttling/rate limiting and SSRF-safe network guards
- Stored crawl pages/links/assets and audit findings in normalized tables.
- Implemented a rule-based audit engine (95 checks across crawlability/content/links/performance/security/markup/i18n/AI-search readiness).
- Generated issue reports with severity grouping, affected URLs, and “points to gain” prioritization.
- Added audit comparison/history and retention/pruning to control storage growth.

### 4) Position tracking (SERP data pipeline)
- Built daily keyword rank tracking per project/country/device with historical snapshots.
- Implemented provider abstraction/chain for SERP sources (HasData/Serper/Bing fallback strategy) with health/failure handling.
- Stored SERP pages/snapshots and normalized ranking rows for:
  - position changes
  - visibility / top-3 / top-10 metrics
  - competitor comparisons and share-of-voice
  - SERP feature detection
- Added keyword-level history pages and export/sync tooling (including Google Sheets sync workflows).

### 5) Google integrations (Search Console / GA4 / PageSpeed)
- **Search Console**
  - OAuth connection flow (token storage + refresh handling)
  - property sync and query/page/country/device dimension storage
  - inspection/index-status workflows
- **GA4**
  - organic traffic/session/engagement landing-page reporting
  - merge/join logic with Search Console page data for richer insights
- **PageSpeed Insights**
  - Lighthouse and Core Web Vitals collection (mobile/desktop)
  - history and recommendation/opportunity surfacing

### 6) Keyword/content research workflows
- Built keyword research features on top of multiple data sources:
  - autocomplete expansion (topic/question clustering)
  - stored SERP-derived insights
  - keyword difficulty/volume enrichment (where available) and imports
- Implemented keyword lists, clustering, and gap analysis across domains.
- Added content workflows:
  - topic research
  - SEO brief generation (SERP/page analysis inputs)
  - content optimizer scoring/checks
  - on-page SEO checker combining audit + page/brief context

### 7) Data model, imports, and reporting
- Designed a normalized relational schema for projects, audits, crawl data, rankings, SERP snapshots, backlinks, keywords, content artifacts, jobs, and errors.
- Built import pipelines for CSV/XLSX (tool exports) with column mapping/normalization.
- Added exports (CSV/Excel/PDF/printable reports) for audits, rankings, backlinks, and project reports.
- Used server-side rendering + streamed UI sections for data-heavy dashboards.

## Tech stack

- **Frontend:** Next.js, React, TypeScript, Tailwind CSS, Radix UI, Recharts
- **Backend:** Next.js Server Actions / Route Handlers, Node.js worker
- **Database:** Drizzle ORM + SQLite/libSQL (Turso-compatible)
- **Jobs/Infra:** DB-backed queue, cron routes, Docker/Vercel deployment setup
- **Data sources/APIs:** Google Search Console, GA4, PageSpeed Insights, SERP providers (HasData/Serper), Bing/OpenPageRank/other free sources
- **Parsing/Crawling:** undici/cheerio/XML parsing/custom crawler utilities

## Engineering highlights

- Real background-job system (not just synchronous API calls) for SEO workloads.
- Modular domain architecture across many SEO tools with shared infrastructure.
- Strong focus on data provenance and “honest metrics” (no fake/mock values).
- Crawler + audit + rank-tracking pipelines designed for scale, retries, and observability.
