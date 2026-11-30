from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(SCRIPTS_DIR))

import sync_upstream as su  # noqa: E402


def test_parse_upstream_patterns_extracts_version_and_26_patterns() -> None:
    text = (FIXTURES_DIR / "upstream_skill_v4.md").read_text(encoding="utf-8")
    version, patterns = su.parse_upstream_patterns(text)
    assert version == "4.0.0"
    assert len(patterns) == 26
    assert patterns[1] == "Not X but Y"
    assert patterns[26] == "Re-explaining what the reader knows"


def test_diff_patterns_detects_added_removed_and_renamed() -> None:
    local = {1: "Not X but Y", 12: "Overused AI words", 26: "Re-explaining what the reader knows"}
    upstream = {1: "Not X but Y", 12: "Stock AI vocabulary", 27: "New Tell"}
    diff = su.diff_patterns(upstream, local)
    assert diff["added"] == [(27, "New Tell")]
    assert diff["removed"] == [(26, "Re-explaining what the reader knows")]
    assert diff["renamed"] == [(12, "Overused AI words", "Stock AI vocabulary")]
    assert su.diff_patterns(local, local) == {"added": [], "removed": [], "renamed": []}
