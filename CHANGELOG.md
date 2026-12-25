# Changelog

## 3.3.1

Bug-fix and precision release hardening v3.2.0 / v3.3.0 checks and package validation.

- **`§V17` precision:** anchored `"về phía"` to sentence start with case-sensitive proper-noun matching (`(?-i:[A-ZÀ-Ỹ]\w*)`) and dropped redundant `|\.\s+`, eliminating false positives on ordinary directional Vietnamese prose (*"về phía cổng"*, *"về phía trái"*).
- **`gloss_overload` Protected Zones & math hygiene:** `_count_vi_bilingual_glosses` now masks quotations and URLs via `_mask_for_tells`, removes `+`/`/` from the gloss pattern, requires an alphabetic token `>= 3` letters (`[A-Za-z]{3,}`) so formulas like `(x + b)` and `(a / b)` are ignored, and removes the dead `et al.` exclusion branch.
- **`catalog_dump` calibration & length invariance:** requires at least 2 literature references or parenthetical publication years (`_LIT_REF_RE`) so empirical field-measurement paragraphs with 0 citations are not misclassified as literature dumps, and scores `catalog_dumps` proportionally (`weak_paragraphs * 100 / paragraph_count`) instead of an unnormalised absolute count.
- **Tokenizer, hygiene & VI dash parity:** eliminated 4× per-sentence re-tokenization in `_compute_core_metrics`, fixed `Ph.D.` skipping in `scan_hygiene_issues`, and aligned `em_dash_per_100w` with `_DASH_RE_VI` for Vietnamese prose.
- **Validator & diagram sync:** `validate-package.py` now checks `pyproject.toml` version parity (catching the drift since `3.1.1`), rebuilt `docs/architecture.svg` for `v3.3.1` (`6-Dim Self-Review`), and added 6 regression tests (94 total).

## 3.3.0

Editorial accuracy, epistemic-layer separation, and syntactic readability guards.

- **Overloaded sentence detector (`overloaded_sentences`):** flags syntactically
  compressed sentences (`>= 65` words, or `>= 50` words packed with `>= 2` parentheticals
  or semicolons) in `metrics` and Markdown reports without penalising natural long
  analytical sentences that carry burstiness.
- **Vietnamese bilingual gloss overload (`bilingual_glosses` / `gloss_overload`):**
  detects Vietnamese paragraphs stuffing `>= 4` inline English parenthetical translations
  (excluding citations and short acronyms), nudging authors toward clean first-mention
  term definitions.
- **Expanded Vietnamese filler coverage:** added *"có thể thấy rằng"* to `§V10`,
  *"đặc biệt đáng chú ý là"* to `§V14`, and removed rhetorical *"đáng chú ý là"* from
  `_REASONING_CONNECTIVE_VI_RE` so filler does not inflate reasoning counts.
- **Three-Priority Rule & Epistemic Separation (`SKILL.md`, `references/academic-formats.md`):**
  codified editing priority (**Accuracy -> Argument -> Style**), the Primary-Source
  Priority Ladder, Version/Limit Provenance, Open-Source vs. Commercial-Use/Open-Weight
  license hygiene, Three Epistemic Layers (source fact vs. mechanistic explanation vs.
  bounded assessment), `Claim -> Evidence -> Mechanism -> Boundary -> Link` synthesis arc,
  and the **6-Dimension Self-Review Gate** with Author Accountability (oral defense test).
- **Architecture diagram & tests:** rebuilt `docs/architecture.svg` for v3.3.0 and added
  unit tests for overloaded sentences, Vietnamese gloss overload, and `§V10`/`§V14`
  updates.

## 3.2.0

Authorial reasoning & literature-synthesis guard — closing the blind spot where
chronological paper/model dumps passed every surface metric with `LOW` risk.

- **Vietnamese reasoning connectives (`_REASONING_CONNECTIVE_VI_RE`):** `reasoning_connectives`
  now matches Vietnamese analytical, causal, and boundary-condition markers instead of
  returning `0` on every Vietnamese paragraph.
- **Literature Catalog Dump detector (`catalog_dump`):** flags long paragraphs (`>= 100`
  words) packed with entity names, numbers, and citations (`>= 12` distinct specifics,
  `>= 8/100w`) but almost no authorial reasoning connectives (`0` or `specifics / connectives >= 12`).
  Reported in `evidence_density`, `paragraph_risks`, `bands.evidence.catalog_dumps`, and a
  dedicated `## Literature Catalog Dumps` Markdown section.
- **New Vietnamese pattern `§V17` (Formulaic synthesis pivots & sweeping time openers):**
  flags unanchored sweeping openers (*"Trong nhiều năm,..."*, *"Từ lâu,..."*) and formulaic
  literature-stitching pivots (*"khắc phục nút thắt này"*, *"trước hạn chế này/đó"*,
  *"về phía ..."*), plus *"bước ngoặt thực sự"* under `§V15`.
- **Prompt & format rules:** Added **Authorial Trace Gate** (selection rationale,
  comparison criterion, generalization boundary, operational takeaway) and **Source-Tier &
  Benchmark Hygiene** (separating peer-reviewed studies from vendor self-reported
  benchmarks, hardware-confounded speed vs. accuracy, and taxonomic precision) to
  `references/academic-formats.md` and `SKILL.md`.
- **Architecture diagram & tests:** Rebuilt `docs/architecture.svg` for v3.2.0 / `§V1–§V17`
  and added regression tests for `§V17`, Vietnamese reasoning connectives, and catalog-dump
  detection.

## 3.1.1

Correctness pass on the audit engine, plus an architecture diagram that matches the
shipped pipeline.

- **Word style awareness when reading `.docx`:** `read_document_text` now inspects each
  paragraph's `w:pStyle`. Table-of-contents paragraphs (`toc*`) are skipped, so a contents
  line such as *"Tài liệu tham khảo .... 27"* no longer truncates the body at the wrong
  place, and `Heading`/`Title` paragraphs are emitted as Markdown headings so they are
  excluded from prose exactly as they are for `.md` input.
- **References header detection:** anchored to a whole line and tolerant of a trailing
  parenthetical or contents page number. When several candidates match, the **last** one is
  used, so an early mention of the heading cannot slice the document in half.
- **Vietnamese nominalisation is no longer scored:** the English `-tion/-ment/-ness`
  suffix rate was being computed against Vietnamese prose and reported a meaningless
  number. It is `None` for `vi` and renders as `N/A`.
- **Rule 8 (dashes) is Vietnamese-safe:** en-dashes inside compound names are not flagged;
  em-dashes and spaced hyphens still are.
- **`_compute_mtld`** no longer clamps a fractional factor sum below 1.0.
- **Protected Zones respected by paragraph triage:** ESL templates are counted on masked
  prose, so a quoted phrase is not also counted as the author's own template, and a
  paragraph that is both a template hit and a tell is not double-counted.
- **Architecture diagram rewritten for the shipped pipeline:** six stages (not four),
  `§V1–§V16`, the four audit bands with an explicit *no aggregate score* label, and the
  rewrite loop labelled as *never normalise*. `docs/architecture.svg` is now generated from
  `docs/architecture.html` by `scripts/build-architecture-diagram.py`, and
  `validate-package.py` fails if the two drift apart.
- Six new tests (79 total).

## 3.1.0

Paragraph-level triage and fuller Vietnamese stylometric coverage.

- **Vietnamese template detection (`_ESL_TEMPLATES_VI`):** `stylometry_audit.py` now checks Vietnamese academic boilerplate templates (e.g., *"trong bối cảnh hiện nay"*, *"đóng vai trò then chốt"*) when `resolved_lang == "vi"`, matching English `_ESL_TEMPLATES_EN`.
- **Paragraph Risk Map & `flagged_word_pct`:** Added `_paragraph_risks()` scoring each paragraph (`HIGH` / `MODERATE` / `LOW`) on evidence starvation, template density, AI tells, and local burstiness CV, plus `flagged_word_pct` (share of qualifying words in `HIGH`-risk paragraphs) with a `<= 15%` local triage buffer in Markdown and JSON output.
- **Vietnamese stylometry coverage:** Expanded `_FUNCTION_WORDS` with ~30 common Vietnamese function words for `--voice-sample` / `--baseline` cosine accuracy, and added Vietnamese subordinating conjunctions to `mean_clause_depth`.
- **Docs & workflow:** Updated `SKILL.md` (Stage 1 EN/VI templates, Stage 5 Paragraph-Level Triage and Human-First drafting guidance) and `references/turnitin-calibration.md` (local `<= 15%` buffer, Vietnamese Turnitin Similarity vs. multilingual detectors, and AI-paraphrasing warning).

## 3.0.0

A rebuild around what the detector actually measures, plus the debt that let
documentation drift away from the code.

**Breaking**

- **`risk_score` is gone.** It saturated at 100 on the repository's own fixture, so every
  improvement was invisible. The engine now reports four independent, length-normalised
  bands: `rhythm`, `lexicon`, `esl_template`, `evidence`. `risk_level` is the worst axis.
  If a consumer read `risk_score`, read `bands` instead.
- **`INSUFFICIENT_DATA` no longer carries a score.** Previously a document under 300 words
  reported the level "insufficient data" alongside a fully populated number.
- **`V13` split into `V13a` (unnamed authority) and `V13b` (evasive classification copula).**
- `_compute_mtld` returns `None` below 100 tokens rather than a value that read as perfect
  diversity.

**Engine**

- Added machine checks for `§14`, `§15`, `§16`, `§17`, `§21`, `§25` and structural §7
  (`repeated_openers`). The remaining nine patterns are reported under
  `manual_review_patterns` instead of being silently skipped.
- AI tells are deduplicated by family: "stands as a testament" was scored three times by
  `§12` + `§13` + `§18` for four words.
- AI tells are normalised per 300 words, matching what the calibration document promised.
- Quotations and URLs are masked before tell scanning: the Protected Zone now wins over the
  detector instead of the other way round.
- Fixed `_compute_mtld`, which reset its type set per token and degenerated into the token
  count.
- Fixed APA narrative citations (`Tran and Le (2024)`) being reported as orphaned.
- Fixed `**References**` (bold) not ending the reference section, and YAML closed with
  `...` leaking front matter into the prose.
- Added `mean_clause_depth`, `nominalisation_per_100w`, `zipf_slope`,
  `function_word_share`/`entropy`, per-paragraph `evidence_density`, and
  `esl_template` density.
- Added `--baseline` for delta comparison against a prior draft of the same document.

**Vietnamese**

- **NFC normalisation.** A decomposed (NFD) Vietnamese file previously fell below the
  diacritic threshold, was classified as English, and scored zero Vietnamese tells — a
  silent total failure of the VI layer. It now normalises and warns `non_nfc_text`.
- Language detection falls back to function-word share, so unaccented Vietnamese is
  detected instead of being read as English.
- Added Vietnamese multi-syllable segmentation: "trí tuệ nhân tạo" counted as four words,
  inflating word counts and sentence length against English-calibrated thresholds.
- **V11** no longer tells editors to break *"Một mặt…, mặt khác…"* by default; a balanced
  two-sided analysis with measured trade-offs is correct Vietnamese.
- **V13** no longer forces `là` over `được coi là` when reporting a contested label — that
  contradicted `academic-formats.md`'s own hedge rule.
- **V14** no longer bans *"một trong những … nhất"*, which is correct Vietnamese for a
  ranked comparison.
- V1 gained `toàn cầu hóa` / `kỷ nguyên số`, V4 gained `Tóm lại`, V6 gained `Ngoài ra`.
- New rule **V16** documents the NFC requirement.
- Added `tests/fixtures/vi_human_sample.md`, a negative fixture: legitimate Vietnamese
  academic prose that must raise zero tells.

**Docs**

- `references/humanizer-patterns.md`, `references/turnitin-calibration.md`, and `AGENTS.md`
  said `§V1–§V8` while the catalogue defined `§V1–§V15`. The stale range is fixed and the
  validator now catches it.
- Calibration targets no longer disagree with the code: 100 vs 300 words, "5+ per 300
  words", paragraph CV 0.25 vs 0.18, starter diversity 0.75 vs 0.65.
- Rewrote `SKILL.md` around evidence density and the second-language trap, and added an
  explicit prohibition on passes that increase regularity.
- README no longer claims the whole package is zero-dependency; Playwright is declared.

**Packaging & CI**

- Added `.github/workflows/ci.yml`, `pyproject.toml`, and a golden-file fixture. The
  three "before pushing" gates were previously memory, not contract.
- `validate-package.py` now checks docs↔code pattern parity, VI range strings, stdlib-only
  imports, documented CLI flags, link resolution, and `agents/openai.yaml` parity — every
  class of drift found in the 2026-11 audit.
- `package.json` now carries a version so it participates in the version contract.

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
