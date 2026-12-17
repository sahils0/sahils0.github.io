#!/usr/bin/env python3
"""Sync Medium stories from an RSS feed into Jekyll posts in `_posts`.

The feed is configured under `medium_sync` in `_config.yml`. One markdown file
is written per story, including a small button that links back to the original
article. Existing files are refreshed when the story changes on Medium; stories
that fall out of the feed are left alone.

Only the Python standard library is used so this runs on a bare GitHub runner.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "_config.yml"
POSTS_DIR = ROOT / "_posts"

DEFAULT_RSS_URL = "https://medium.com/feed/@sahils0"
DEFAULT_SOURCE = "Medium"
DEFAULT_CATEGORIES = ["medium"]
DEFAULT_TAGS = ["medium"]

CONTENT_NS = "http://purl.org/rss/1.0/modules/content/"
DC_NS = "http://purl.org/dc/elements/1.1/"

CDATA_RE = re.compile(r"<!\[CDATA\[|\]\]>")
TAG_RE = re.compile(r"<[^>]*>")
SPACE_RE = re.compile(r"\s+")
NON_WORD_RE = re.compile(r"[^a-z0-9]+")
HEX_SUFFIX_RE = re.compile(r"-[0-9a-f]{12}$", re.IGNORECASE)
TRACKING_PIXEL_RE = re.compile(r'<img\b[^>]*medium\.com/_/stat[^>]*>', re.IGNORECASE)

BUTTON_HTML = (
    '<p class="medium-source">'
    '<a class="btn btn-sm btn-outline-primary" href="{url}" '
    'target="_blank" rel="noopener noreferrer">'
    '<i class="fa-brands fa-medium" aria-hidden="true"></i> Read the original on Medium'
    "</a>"
    "</p>"
)


def config_block(key: str) -> list[str]:
    """Return the lines of a top-level YAML block without needing PyYAML.

    Handles the small scalar/inline-list subset used by `medium_sync` so the
    script has no third-party dependencies.
    """
    lines = CONFIG_PATH.read_text(encoding="utf-8").splitlines()
    collected: list[str] = []
    in_block = False
    block_indent = 0

    for line in lines:
        stripped = line.strip()
        if not in_block:
            if stripped.startswith(f"{key}:"):
                in_block = True
                block_indent = len(line) - len(line.lstrip())
            continue
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        if indent <= block_indent:
            break
        collected.append(stripped)
    return collected


def config_scalar(key: str, default: str) -> str:
    for line in config_block("medium_sync"):
        if line.startswith(f"{key}:"):
            value = line.split(":", 1)[1].strip().strip("'\"")
            if value:
                return value
    return default


def config_list(key: str, default: list[str]) -> list[str]:
    for line in config_block("medium_sync"):
        if line.startswith(f"{key}:"):
            value = line.split(":", 1)[1].strip().strip("[]")
            return [item.strip().strip("'\"") for item in value.split(",") if item.strip()]
    return default


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    text = CDATA_RE.sub("", value)
    text = TAG_RE.sub(" ", text)
    return SPACE_RE.sub(" ", html.unescape(text)).strip()


def canonical_url(raw: str | None) -> str:
    """Drop tracking query strings while keeping the real article URL."""
    parts = urlsplit((raw or "").strip())
    if not parts.scheme or not parts.netloc:
        return ""
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def url_segment(url: str) -> str:
    return urlsplit(url).path.rstrip("/").split("/")[-1]


def file_slug(url: str) -> str:
    slug = NON_WORD_RE.sub("-", url_segment(url).lower()).strip("-")
    return slug or "post"


def post_slug(url: str) -> str:
    """Clean permalink slug: drop Medium's trailing 12-character post id."""
    slug = file_slug(url)
    return HEX_SUFFIX_RE.sub("", slug) or slug


def parse_date(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        parsed = parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def strip_tracking_pixel(content: str | None) -> str:
    return TRACKING_PIXEL_RE.sub("", content or "").strip()


def summary_from_content(content: str) -> str:
    """Medium's RSS omits <description>, so use the first paragraph instead."""
    for paragraph in re.findall(r"<p[^>]*>(.*?)</p>", content, re.DOTALL | re.IGNORECASE):
        text = clean_text(paragraph)
        if text:
            return truncate(text)
    return ""


def truncate(text: str, limit: int = 280) -> str:
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"


def fetch_feed(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "al-folio-medium-sync/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = response.read()
    if not payload:
        raise RuntimeError("the RSS response was empty")
    return payload


def parse_entries(payload: bytes) -> list[dict]:
    root = ET.fromstring(payload)
    channel = root.find("channel")
    if channel is None:
        raise RuntimeError("the RSS feed has no <channel> element")

    entries = []
    for item in channel.findall("item"):
        title = clean_text(item.findtext("title"))
        url = canonical_url(item.findtext("link") or item.findtext(f"{{{DC_NS}}}identifier"))
        published = parse_date(item.findtext("pubDate"))
        if not title or not url or published is None:
            print(f"Skipping story with missing title, URL, or date: {url or title or 'unknown'}", file=sys.stderr)
            continue
        content = strip_tracking_pixel(item.findtext(f"{{{CONTENT_NS}}}encoded"))
        entries.append(
            {
                "title": title,
                "url": url,
                "date": published,
                "summary": clean_text(item.findtext("description")) or summary_from_content(content),
                "content": content,
            }
        )
    return entries


def markdown_for(entry: dict, source: str, categories: list[str], tags: list[str]) -> str:
    date = entry["date"]
    frontmatter = [
        "---",
        "layout: post",
        f"title: {json.dumps(entry['title'], ensure_ascii=False)}",
        f"date: {date:%Y-%m-%d %H:%M:%S} +0000",
        f"slug: {json.dumps(post_slug(entry['url']), ensure_ascii=False)}",
        f"description: {json.dumps(entry['summary'][:300], ensure_ascii=False)}",
        f"medium_url: {json.dumps(entry['url'], ensure_ascii=False)}",
        f"external_source: {json.dumps(source, ensure_ascii=False)}",
        f"categories: [{', '.join(categories)}]",
        f"tags: [{', '.join(tags)}]",
        "---",
        "",
    ]
    button = BUTTON_HTML.format(url=html.escape(entry["url"], quote=True))
    body = f"{button}\n\n{entry['content']}".rstrip()
    return "\n".join(frontmatter) + body + "\n"


def write_posts(entries: list[dict], source: str, categories: list[str], tags: list[str]) -> tuple[int, int]:
    POSTS_DIR.mkdir(parents=True, exist_ok=True)
    used_names: set[str] = set()
    created = updated = 0

    for entry in entries:
        name = f"{entry['date']:%Y-%m-%d}-{file_slug(entry['url'])}"
        slug = url_segment(entry["url"])
        hex_id = slug[-12:] if HEX_SUFFIX_RE.search(slug) else ""
        if name in used_names:
            name = f"{name}-{hex_id or 'duplicate'}"
        used_names.add(name)

        path = POSTS_DIR / f"{name}.md"
        content = markdown_for(entry, source, categories, tags)
        if path.exists() and path.read_text(encoding="utf-8") == content:
            continue

        action = "Updated" if path.exists() else "Wrote"
        path.write_text(content, encoding="utf-8")
        print(f"{action} {path.relative_to(ROOT)}")
        if action == "Wrote":
            created += 1
        else:
            updated += 1

    return created, updated


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rss-url", default=config_scalar("rss_url", DEFAULT_RSS_URL), help="Medium RSS feed URL")
    parser.add_argument("--source-name", default=config_scalar("name", DEFAULT_SOURCE), help="Label shown as the post source")
    parser.add_argument("--feed-file", type=Path, help="Read RSS from a local file instead of fetching")
    args = parser.parse_args()

    try:
        payload = args.feed_file.read_bytes() if args.feed_file else fetch_feed(args.rss_url)
        entries = parse_entries(payload)
    except (OSError, ValueError, ET.ParseError, RuntimeError) as exc:
        print(f"Failed to sync Medium stories: {exc}", file=sys.stderr)
        return 1

    if not entries:
        print("No stories found in the Medium feed; nothing to sync.")
        return 0

    categories = config_list("categories", DEFAULT_CATEGORIES)
    tags = config_list("tags", DEFAULT_TAGS)
    created, updated = write_posts(entries, args.source_name, categories, tags)
    print(f"Synced {len(entries)} Medium stories: {created} new, {updated} updated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
