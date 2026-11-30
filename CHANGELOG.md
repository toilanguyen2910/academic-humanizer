# Changelog

## 1.1.0

- Added single-newline paragraph fallback in `stylometry_audit.py` for Word-pasted prose.
- Added `scan_hygiene_issues` to flag stuck dots (`a.B`, `word.1.6.`), missing colon spaces (`Hình 3.1:Biểu`), and unbalanced parentheses outside URLs and code.
- Extended Vietnamese academic AI tells with `§V9–§V12`.

## 1.0.0

- Initial release combining `blader/humanizer` v4.0.0 (26 patterns) with academic register overrides, Vietnamese academic tells (§V1–§V8), citation/protected-zone guards, voice anchoring, and `scripts/stylometry_audit.py`.
