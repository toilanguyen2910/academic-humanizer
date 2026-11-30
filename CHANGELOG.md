# Changelog

## 2.1.0

- Bundled [`cathrynlavery/diagram-design`](https://github.com/cathrynlavery/diagram-design) (MIT) under `skills/diagram-design/` for publication-grade HTML/SVG architecture diagrams, ERDs, and charts.
- Refined burstiness scoring bands and prevented `-0.0` float serialization in `punct_entropy_bits` while keeping punctuation entropy diagnostic rather than penalizing encyclopedic formal prose.
- Added Anti-Defensive Academic Prose guidance inspired by [`Kiterlin/anti-defensive-writing`](https://github.com/Kiterlin/anti-defensive-writing) (MIT).

## 2.0.0

- Added `--verify-before` protected-zone diffing (`verify_preserved_zones`) to guard numbers, dates, URLs, code blocks, and YAML frontmatter across rewrites.
- Added `audit_citations` cross-checking numeric (`[1]`, `[1-3]`) and APA `(Author, Year)` citations against reference lists, plus `punct_entropy_bits`.
- Extended Vietnamese AI patterns with `§V13–§V15` (preserving technical terminology) and added Reverse Outlining, Claim-Evidence Map, 5-Dimension Self-Review, and Outline Confirmation gates.

## 1.1.0

- Added single-newline paragraph fallback in `stylometry_audit.py` for Word-pasted prose.
- Added `scan_hygiene_issues` to flag stuck dots (`a.B`, `word.1.6.`), missing colon spaces (`Hình 3.1:Biểu`), and unbalanced parentheses outside URLs and code.
- Extended Vietnamese academic AI tells with `§V9–§V12`.

## 1.0.0

- Initial release combining `blader/humanizer` v4.0.0 (26 patterns) with academic register overrides, Vietnamese academic tells (§V1–§V8), citation/protected-zone guards, voice anchoring, and `scripts/stylometry_audit.py`.
