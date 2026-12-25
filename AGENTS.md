# Guide for agents

Maintainer guide for `academic-humanizer`. Keep the skill portable across Antigravity, Claude Code, Codex, Cursor, and pi.

## Key files

- `SKILL.md`: Primary skill prompt (`<= 3,500` words). Uses progressive disclosure pointing to `references/` and `scripts/`.
- `references/humanizer-patterns.md`: Pattern catalog (`§1–§26` synced with `blader/humanizer`, plus `§V1–§V17` Vietnamese academic tells).
- `references/academic-formats.md`: Protected Zones and academic structure rules.
- `references/turnitin-calibration.md`: Turnitin AI detection behaviour, the non-native-writer constraint, and stylometry proxy targets.
- `scripts/stylometry_audit.py`: Stdlib-only `.md`/`.txt`/`.docx` audit CLI. Emits **four independent bands** (`rhythm`, `lexicon`, `esl_template`, `evidence`) plus per-paragraph evidence density. There is deliberately no single 0–100 score: it saturated and hid improvements.
- `scripts/sync_upstream.py`: Checks pattern parity against `blader/humanizer`.
- `scripts/validate-package.py`: Validates manifests, versions, descriptions, word budget, links, docs↔code pattern parity, VI range strings, stdlib-only imports, documented CLI flags, `agents/openai.yaml`, and architecture-diagram freshness.
- `scripts/build-architecture-diagram.py`: Generates `docs/architecture.svg` from `docs/architecture.html`. Edit the HTML, then run it; `--check` reports staleness. `validate-package.py` fails if the two drift apart.
- `.claude-plugin/`, `.cursor-plugin/`, `package.json`, `agents/openai.yaml`: Multi-agent distribution manifests.
- `.github/workflows/ci.yml`, `pyproject.toml`: Continuous integration and the declared Python/dependency contract.

## Rules for changes

- **Never add a pass that increases regularity.** Narrower vocabulary, uniform sentence length, and standardised paragraph shape all *raise* false-positive risk for a non-native author. A "normalise the prose" pass is a defect, not an improvement.
- Keep `metadata.version` in `SKILL.md`, the top heading of `CHANGELOG.md`, `.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json`, `package.json`, and `pyproject.toml` identical.
- Keep the first sentence of `SKILL.md`'s `description` identical across `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.cursor-plugin/plugin.json`, `package.json`, and `agents/openai.yaml`.
- Keep `references/humanizer-patterns.md` pattern headings `### 1. ...` through `### 26. ...` matched 1:1 with `blader/humanizer` and with the pattern table in `README.md`.
- **Every documented pattern must be either implemented in `_TELL_RULES` or listed in `MANUAL_REVIEW_IDS`.** The validator enforces this partition; do not let a pattern be silently skipped.
- Keep `scripts/*.py` strictly Python 3.11+ stdlib only (no third-party runtime packages). Third-party imports are allowed only under `skills/diagram-design/` and only when declared in `pyproject.toml` extras.
- Never chase a Turnitin percentage. See `references/turnitin-calibration.md`.
- Before pushing, run:
  - `python scripts/validate-package.py`
  - `python -m pytest tests -v`
  - `npx --yes skills add . --list`
  
  CI runs the first two on every push; the third stays manual because it pulls an unpinned remote package.
