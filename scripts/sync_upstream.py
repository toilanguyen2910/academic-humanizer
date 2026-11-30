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


def diff_patterns(
    upstream: dict[int, str], local: dict[int, str]
) -> dict[str, list[tuple]]:
    """Compute added, removed, and renamed pattern headings."""
    added = [(k, upstream[k]) for k in sorted(upstream.keys() - local.keys())]
    removed = [(k, local[k]) for k in sorted(local.keys() - upstream.keys())]
    renamed = [
        (k, local[k], upstream[k])
        for k in sorted(upstream.keys() & local.keys())
        if local[k] != upstream[k]
    ]
    return {"added": added, "removed": removed, "renamed": renamed}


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
    args = parser.parse_args(argv)

    try:
        upstream_md = _load_source(args.source_file, args.source_url)
        local_md = args.local_file.read_text(encoding="utf-8")
    except (OSError, urllib.error.URLError) as exc:
        print(f"Error loading patterns: {exc}", file=sys.stderr)
        return 2

    version, upstream_patterns = parse_upstream_patterns(upstream_md)
    _, local_patterns = parse_upstream_patterns(local_md)
    diff = diff_patterns(upstream_patterns, local_patterns)

    if not any(diff.values()):
        ver_label = f"v{version}" if version else "upstream"
        print(f"In sync with {ver_label} ({len(local_patterns)} patterns)")
        return 0

    print(f"Upstream pattern drift detected (upstream v{version or 'unknown'}):")
    for num, title in diff["added"]:
        print(f"  + Added §{num}: {title}")
    for num, title in diff["removed"]:
        print(f"  - Removed §{num}: {title}")
    for num, old_title, new_title in diff["renamed"]:
        print(f"  ~ Renamed §{num}: {old_title!r} -> {new_title!r}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
