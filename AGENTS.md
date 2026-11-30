# Guide for agents

Maintainer guide for `academic-humanizer`. Keep the skill portable across Antigravity, Claude Code, Codex, Cursor, and pi.

## Key files

- `SKILL.md`: Primary skill prompt (`<= 3,500` words). Uses progressive disclosure pointing to `references/` and `scripts/`.
- `references/humanizer-patterns.md`: Pattern catalog (`§1–§26` synced with `blader/humanizer`, plus `§V1–§V8` Vietnamese academic tells).
- `references/academic-formats.md`: Protected Zones and academic structure rules.
- `references/turnitin-calibration.md`: Turnitin AI detection behavior and stylometry proxy targets.
- `scripts/stylometry_audit.py`: Stdlib-only `.md`/`.txt`/`.docx` burstiness and AI-tell CLI.
- `scripts/sync_upstream.py`: Checks pattern parity against `blader/humanizer`.
- `scripts/validate-package.py`: Validates manifests, versions, descriptions, word budget, pattern tables, and relative references.
- `.claude-plugin/`, `.cursor-plugin/`, `package.json`, `agents/openai.yaml`: Multi-agent distribution manifests.

## Rules for changes

- Keep `metadata.version` in `SKILL.md`, the top heading of `CHANGELOG.md`, `.claude-plugin/plugin.json`, and `.cursor-plugin/plugin.json` identical.
- Keep the first sentence of `SKILL.md`'s `description` identical across `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, and `.cursor-plugin/plugin.json`.
- Keep `references/humanizer-patterns.md` pattern headings `### 1. ...` through `### 26. ...` matched 1:1 with `blader/humanizer` and with the pattern table in `README.md`.
- Keep `scripts/*.py` strictly Python 3.11+ stdlib only (no third-party runtime packages).
- Before pushing, run:
  - `python scripts/validate-package.py`
  - `pytest tests -v`
  - `npx --yes skills add . --list`
