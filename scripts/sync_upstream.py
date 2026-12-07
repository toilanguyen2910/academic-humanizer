#!/usr/bin/env python3
"""Compare local pattern rules against upstream blader/humanizer SKILL.md."""

from __future__ import annotations

import argparse
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_UPSTREAM_URL = "https://raw.githubusercontent.com/blader/humanizer/main/SKILL.md"
ROOT = Path(__file__).resolve().parent.parent


def parse_upstream_patterns(markdown_text: str) -> tuple[str | None, dict[int, str]]:
    """Extract metadata.version and numbered ### N. Title headings."""
    ver_match = re.search(
        r'(?m)^\s+version:\s*["\']?([0-9]+\.[0-9]+\.[0-9]+)["\']?\s*$',
        markdown_text,
    )
    version = ver_match.group(1) if ver_match else None
    patterns: dict[int, str] = {}
    for num_str, title in re.findall(r"(?m)^### ([0-9]+)\. (.+?)\r?$", markdown_text):
        patterns[int(num_str)] = title.strip()
    return version, patterns


def _extract_bodies(markdown_text: str) -> dict[int, str]:
    """Return the body text under each `### N.` heading, normalised for comparison.

    Comparing headings alone cannot detect an upstream rule whose *content* changed
    underneath an unchanged title, which is the most likely kind of drift.
    """
    bodies: dict[int, str] = {}
    current: int | None = None
    lines: list[str] = []
    for line in markdown_text.splitlines():
        m = re.match(r"^### ([0-9]+)\. ", line)
        if m:
            if current is not None:
                bodies[current] = _normalise_body("\n".join(lines))
            current = int(m.group(1))
            lines = []
            continue
        if current is not None and re.match(r"^#{1,3} ", line):
            bodies[current] = _normalise_body("\n".join(lines))
            current = None
            lines = []
            continue
        if current is not None:
            lines.append(line)
    if current is not None:
        bodies[current] = _normalise_body("\n".join(lines))
    return bodies


def _normalise_body(text: str) -> str:
    """Strip local academic-override additions so upstream comparison is like-for-like."""
    text = re.sub(r"(?ms)^\s*-\s+\*\*Academic Override:.*?(?=^\s*-\s+\*\*|\Z)", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def diff_patterns(
    upstream: dict[int, str],
    local: dict[int, str],
    upstream_bodies: dict[int, str] | None = None,
    local_bodies: dict[int, str] | None = None,
) -> dict[str, list[tuple]]:
    """Compute added, removed, renamed, and body-changed pattern headings."""
    added = [(k, upstream[k]) for k in sorted(upstream.keys() - local.keys())]
    removed = [(k, local[k]) for k in sorted(local.keys() - upstream.keys())]
    renamed = [
        (k, local[k], upstream[k])
        for k in sorted(upstream.keys() & local.keys())
        if local[k] != upstream[k]
    ]
    body_changed: list[tuple] = []
    if upstream_bodies and local_bodies:
        for k in sorted(upstream_bodies.keys() & local_bodies.keys()):
            up = upstream_bodies[k]
            lo = local_bodies[k]
            if not up or not lo:
                continue
            if up != lo:
                body_changed.append((k, up[:120], lo[:120]))
    return {
        "added": added,
        "removed": removed,
        "renamed": renamed,
        "body_changed": body_changed,
    }


def _load_source(source_file: Path | None, source_url: str) -> str:
    if source_file is not None:
        if not source_file.exists():
            raise OSError(f"Source file not found: {source_file}")
        return source_file.read_text(encoding="utf-8")
    with urllib.request.urlopen(source_url, timeout=15) as resp:
        return resp.read().decode("utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check sync against blader/humanizer.")
    parser.add_argument("--source-file", type=Path, default=None)
    parser.add_argument("--source-url", default=DEFAULT_UPSTREAM_URL)
    parser.add_argument(
        "--local-file", type=Path, default=ROOT / "references" / "humanizer-patterns.md"
    )
    parser.add_argument(
        "--check-bodies",
        action="store_true",
        help="Also compare normalised rule bodies verbatim (off by default because local patterns are concise summaries).",
    )
    args = parser.parse_args(argv)

    try:
        upstream_md = _load_source(args.source_file, args.source_url)
        local_md = args.local_file.read_text(encoding="utf-8")
    except (OSError, urllib.error.URLError) as exc:
        print(f"Error loading patterns: {exc}", file=sys.stderr)
        return 2

    version, upstream_patterns = parse_upstream_patterns(upstream_md)
    _, local_patterns = parse_upstream_patterns(local_md)
    diff = diff_patterns(
        upstream_patterns,
        local_patterns,
        _extract_bodies(upstream_md) if args.check_bodies else None,
        _extract_bodies(local_md) if args.check_bodies else None,
    )

    if not any(diff.values()):
        ver_label = f"v{version}" if version else "upstream"
        scope = "headings and bodies" if args.check_bodies else "headings"
        print(f"In sync with {ver_label} ({len(local_patterns)} patterns, {scope})")
        return 0

    print(f"Upstream pattern drift detected (upstream v{version or 'unknown'}):")
    for num, title in diff["added"]:
        print(f"  + Added §{num}: {title}")
    for num, title in diff["removed"]:
        print(f"  - Removed §{num}: {title}")
    for num, old_title, new_title in diff["renamed"]:
        print(f"  ~ Renamed §{num}: {old_title!r} -> {new_title!r}")
    for num, up, lo in diff["body_changed"]:
        print(f"  ! Body changed §{num}:")
        print(f"      upstream: {up}...")
        print(f"      local   : {lo}...")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
