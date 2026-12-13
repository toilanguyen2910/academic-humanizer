#!/usr/bin/env python3
"""Regenerate docs/architecture.svg from docs/architecture.html.

The HTML and the standalone SVG carry the same diagram. Maintaining two copies by
hand let them drift once already, so the SVG is derived from the HTML instead.

Usage:
    python scripts/build-architecture-diagram.py           # rewrite the SVG
    python scripts/build-architecture-diagram.py --check   # exit 1 if stale
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML_PATH = ROOT / "docs" / "architecture.html"
SVG_PATH = ROOT / "docs" / "architecture.svg"

_SVG_RE = re.compile(r"(<svg\b.*?</svg>)", re.DOTALL)
_STYLE_RE = re.compile(r"<style>(.*?)</style>", re.DOTALL)
_HEADER = '<?xml version="1.0" encoding="UTF-8"?>\n'

# Class rules that must be scoped to the SVG root when they leave the HTML document.
_SCOPED_CLASSES = (
    "eyebrow-text",
    "title-text",
    "node-title",
    "node-title-accent",
    "node-title-link",
    "sublabel",
    "arrow-label",
)


def _scoped_style() -> str:
    """Build the style block that replaces the HTML page CSS."""
    rules = [
        "#architecture-root { font-family: 'Geist', system-ui, -apple-system, sans-serif; "
        "color: #2d3142; }",
    ]
    specs = {
        "eyebrow-text": (
            "font-family: 'Geist Mono', ui-monospace, monospace; font-size: 9px; "
            "font-weight: 500; letter-spacing: 0.16em; fill: #5a6580;"
        ),
        "title-text": (
            "font-family: 'Instrument Serif', Georgia, serif; font-size: 22px; "
            "font-weight: 400; fill: #2d3142;"
        ),
        "node-title": (
            "font-family: 'Geist', system-ui, sans-serif; font-size: 13px; "
            "font-weight: 600; fill: #2d3142;"
        ),
        "node-title-accent": (
            "font-family: 'Geist', system-ui, sans-serif; font-size: 13px; "
            "font-weight: 600; fill: #bf4520;"
        ),
        "node-title-link": (
            "font-family: 'Geist', system-ui, sans-serif; font-size: 13px; "
            "font-weight: 600; fill: #2e5aa8;"
        ),
        "sublabel": (
            "font-family: 'Geist Mono', ui-monospace, monospace; font-size: 10px; "
            "font-weight: 400; fill: #4f5d75;"
        ),
        "arrow-label": (
            "font-family: 'Geist Mono', ui-monospace, monospace; font-size: 9px; "
            "font-weight: 500; fill: #bf4520;"
        ),
    }
    for name in _SCOPED_CLASSES:
        rules.append(f"#architecture-root .{name} {{ {specs[name]} }}")
    return "<style>\n      " + "\n      ".join(rules) + "\n    </style>"


def build_svg(html_text: str) -> str:
    """Derive the standalone SVG document from the HTML page."""
    match = _SVG_RE.search(html_text)
    if not match:
        raise ValueError("docs/architecture.html contains no <svg> element.")
    svg = match.group(1)

    # The page-level <style> block is not part of the diagram; the scoped one is.
    svg = _STYLE_RE.sub("", svg)
    svg = re.sub(r"\n{3,}", "\n\n", svg)

    if 'id="architecture-root"' not in svg:
        svg = svg.replace("<svg ", '<svg id="architecture-root" ', 1)

    # Insert the scoped style immediately after <defs> so class resolution works.
    if "<defs>" in svg:
        svg = svg.replace("<defs>", "<defs>\n    " + _scoped_style(), 1)
    else:
        svg = svg.replace(">", ">\n    " + _scoped_style(), 1)

    return _HEADER + svg + "\n"


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def is_in_sync() -> bool:
    """True when the committed SVG already matches what the HTML produces."""
    if not SVG_PATH.exists():
        return False
    expected = build_svg(HTML_PATH.read_text(encoding="utf-8"))
    actual = SVG_PATH.read_text(encoding="utf-8")
    return _normalise(expected) == _normalise(actual)


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    html_text = HTML_PATH.read_text(encoding="utf-8")
    svg_text = build_svg(html_text)

    if "--check" in args:
        if is_in_sync():
            print("docs/architecture.svg is in sync with docs/architecture.html")
            return 0
        print(
            "docs/architecture.svg is STALE — run "
            "python scripts/build-architecture-diagram.py",
            file=sys.stderr,
        )
        return 1

    SVG_PATH.write_text(svg_text, encoding="utf-8", newline="\n")
    print(f"wrote {SVG_PATH.relative_to(ROOT)} ({len(svg_text)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
