# Academic Humanizer

An academic writing, editing, and stylometric auditing skill built on top of [`blader/humanizer`](https://github.com/blader/humanizer) (MIT). Designed for essays, literature reviews, IMRaD papers, and Vietnamese research reports (*tiểu luận*, *báo cáo NCKH*).

![Academic Humanizer Architecture](docs/architecture.svg)
*[Interactive HTML diagram](docs/architecture.html) built with bundled [`diagram-design`](skills/diagram-design/SKILL.md).*

## What this skill actually optimises for

`blader/humanizer` removes 26 surface AI-writing tells for general prose, and says in its own README that detectors still flag most of its output. This skill does not try to beat that by removing more tells. It optimises for the one property that both a trained classifier and a human marker respond to:

> **Prose that could only have been written by this author about this material.**

Concretely: verified specifics, asymmetric argument structure, reasoning-contingent transitions, and an evidence density that a generic model under a generic prompt does not produce. Everything else in the catalogue — em-dashes, buzzwords, connectors — is prose-quality hygiene, and is labelled as such.

> **Honest measurement.** Turnitin's AI Writing Detection is a supervised classifier that scores at sentence granularity, requires `>= 300` words of qualifying prose, and masks any percentage below `20%` behind an asterisk (`*%`). It scores English reliably; Vietnamese submissions receive Similarity reports only. `scripts/stylometry_audit.py` reports local proxies in four independent bands and **cannot** reproduce the vendor score. Read [`references/turnitin-calibration.md`](references/turnitin-calibration.md) before planning around any number.

> **Second-language risk.** Detectors systematically over-flag non-native English writers (Liang et al., 2023 report 61.22% of TOEFL essays misclassified). Any editing pass that makes prose *more regular* — narrower vocabulary, even sentence length, uniform paragraphs — **increases** that risk. This skill forbids such passes.

## Installation

### Antigravity / Codex / Gemini CLI / Windsurf / Universal (`skills` CLI)

```bash
npx skills add toilanguyen2910/academic-humanizer --full-depth --skill '*' --global --agent '*'
```

> Installs both `academic-humanizer` (prose, citations, stylometry) and bundled `diagram-design` (`skills/diagram-design/`, 52 self-contained HTML/SVG diagram types from [`cathrynlavery/diagram-design`](https://github.com/cathrynlavery/diagram-design)). Omit `--full-depth --skill '*'` to install `academic-humanizer` alone.
>
> Note: `diagram-design`'s PNG/PDF export scripts import Playwright. It is declared as an optional extra in `pyproject.toml`; the diagram skill degrades gracefully when it is absent.

### Claude Code

```text
/plugin marketplace add toilanguyen2910/academic-humanizer
/plugin install academic-humanizer@academic-humanizer
```

### Cursor / pi

Cursor reads `.cursor-plugin/plugin.json` directly. For pi:

```bash
pi install git:github.com/toilanguyen2910/academic-humanizer
```

## CLI Usage (`scripts/stylometry_audit.py`)

Works on `.md`, `.txt`, and `.docx` files using Python 3.11+ standard library only:

```bash
python scripts/stylometry_audit.py essay.docx --lang auto
python scripts/stylometry_audit.py draft.md --voice-sample my_previous_paper.md --verify-before original.md --json
python scripts/stylometry_audit.py draft.md --baseline earlier_version.md
```

Flags: `--voice-sample` (compare against an author sample), `--baseline` (compare against a prior draft of the same document), `--verify-before` (protected-zone diff), `--lang {auto,en,vi}`, `--json`.

### Output: four bands, not one number

The engine reports `rhythm`, `lexicon`, `esl_template`, and `evidence` independently, plus per-paragraph `evidence_density`. The previous single 0–100 score saturated at its cap on the repository's own fixture, which made every improvement invisible; the overall level is now the **worst** axis instead.

Check pattern parity against upstream `blader/humanizer`:

```bash
python scripts/sync_upstream.py
```

## Patterns Covered

### Upstream Core (`blader/humanizer` v4.0.0 + Academic Overrides)

| # | Pattern | Academic Handling |
|---|---|---|
| 1 | **Not X but Y** | State claims directly unless correcting a cited misconception |
| 2 | **One-line closers and dramatic fragments** | Cut zingers; end paragraphs on evidence or consequence (manual review) |
| 3 | **Sayings that sound deep** | Replace faux-profound phrases with concrete mechanisms |
| 4 | **Staged run-up before the point** | Open sections with the claim, method, or gap directly |
| 5 | **Arguing with no one** | Remove phantom objections unless citing a real study |
| 6 | **Forced triads** | Break reflexive rule-of-three noun strings (manual review) |
| 7 | **Repeated sentence openings** | Ban consecutive identical subjects and *Furthermore/Moreover/Additionally* chains |
| 8 | **Dashes as the universal connector** | Replace AI em-dashes with commas, parentheses, or split sentences |
| 9 | **Stacked qualifiers** | Keep single evidence-backed hedges; strip stacked uncertainty |
| 10 | **Hyphenated pairs everywhere** | Hyphenate before noun only (`long-term study` vs `in the long term`) (manual review) |
| 11 | **Passive voice and missing subjects** | Keep passive in Methods where standard; active in Analysis (manual review) |
| 12 | **Overused AI words** | Purge *delve, pivotal, tapestry, underscore, showcase, leverage* |
| 13 | **Inflated significance** | Cut legacy claims and "challenges and opportunities" conclusions |
| 14 | **Vague connection or association** | Name the exact statistical, causal, or institutional link |
| 15 | **Shallow -ing phrases** | Cut dangling participial add-ons unsupported by citation |
| 16 | **Sales language** | Replace promotional adjectives with observable attributes |
| 17 | **Borrowed authority** | Replace "experts argue" with `(Author, Year)` or delete |
| 18 | **Avoiding is, are, and has** | Use plain *is*, *are*, *has* over *serves as* / *boasts* |
| 19 | **Bold as decoration** | Remove mid-paragraph bolding; retain only rubric headings (manual review) |
| 20 | **Decorative headings** | Use plain rubric capitalization; strip emojis and arrows (manual review) |
| 21 | **Curly quotation marks** | Enforce consistent format quotes; avoid contractions in formal papers |
| 22 | **Chatbot residue** | Remove conversational greetings, offers, and wrappers |
| 23 | **Knowledge-limit disclaimers and guesses** | Flag missing sources as `[CITE NEEDED]` instead of guessing |
| 24 | **A heading repeated in the first sentence** | Start directly with substance after headings (manual review) |
| 25 | **Writing about the document instead of its subject** | Avoid self-referential filler unless formal dissertation roadmap |
| 26 | **Re-explaining what the reader knows** | Skip textbook definitions in upper-level papers (manual review) |

### Vietnamese Academic Extensions (`§V1–§V17`)

| # | Pattern | Fix |
|---|---|---|
| V1 | **Mở đầu sáo rỗng theo bối cảnh** | Cut *"Trong bối cảnh hiện nay / toàn cầu hóa / kỷ nguyên số"*; open with the specific research gap |
| V2 | **Cấu trúc đối xứng giả** | Avoid repeating *"Không chỉ... mà còn..."*; state causal facts directly |
| V3 | **Cụm từ thổi phồng vai trò** | Replace *"đóng vai trò then chốt"* with the measurable effect |
| V4 | **Kết đoạn công thức** | Cut *"Nhìn chung / Tổng kết lại / Tóm lại"*; end on concrete findings |
| V5 | **Sáo ngữ hai chiều** | Replace *"mở ra nhiều cơ hội và thách thức"* with exact benefits/limits |
| V6 | **Chuỗi từ nối cơ học** | Break consecutive *"Bên cạnh đó / Thêm vào đó / Hơn thế nữa / Ngoài ra"* |
| V7 | **Danh hóa rỗng** | Replace *"mang tính chất..."* with direct verbs or concrete terms |
| V8 | **Khẳng định quy nạp sáo** | Replace *"là minh chứng rõ nét"* with direct table/source attribution |
| V9 | **Mở đầu tiến bộ công thức** | Cut *"Với sự phát triển không ngừng..."*; start at the technical gap |
| V10 | **Cụm từ suy diễn sáo** | Replace *"Từ đó có thể thấy / Điều này cho thấy rằng"* with evidence |
| V11 | **Đối lập hai vế máy móc** | **KEEP** when both sides carry measured trade-offs; rewrite only when one side is empty |
| V12 | **Khẳng định tất yếu rỗng** | Cut *"Không thể phủ nhận rằng / Cần thiết phải nhấn mạnh rằng"* |
| V13 | **Né động từ `là` và mượn uy tín không tên** | Split: fix unnamed authority; fix *"được coi là một"*; **keep** *"được coi là"* as a legitimate hedge |
| V14 | **Khuôn cầm canh** | Cut *"qua đó khẳng định"*; **no longer bans** *"một trong những … nhất"* (correct Vietnamese) |
| V15 | **Từ vựng thổi phồng sáo tiếng Việt** | Purge *"đánh dấu bước ngoặt / mở ra kỷ nguyên mới"*; keep tech terms |
| V16 | **Dấu tiếng Việt không chuẩn hóa (NFC)** | Normalise NFC; decomposed text previously disabled the whole Vietnamese layer silently |
| V17 | **Chuyển ý tổng hợp khuôn mẫu và mở đầu khái quát** | Cut sweeping time openers (*"Trong nhiều năm,..."*) and formulaic synthesis pivots (*"khắc phục nút thắt này"*, *"về phía..."*); scope the claim and link via author reasoning |

## Quality Gates

```bash
python scripts/validate-package.py   # manifests, versions, links, docs↔code parity, stdlib, CLI flags
python -m pytest tests -v            # full test suite
```

Both run in CI on every push.

## Attribution & License

MIT License. Incorporates pattern taxonomy and packaging structure from [`blader/humanizer`](https://github.com/blader/humanizer) (MIT), bundles [`cathrynlavery/diagram-design`](https://github.com/cathrynlavery/diagram-design) (MIT) under `skills/diagram-design/`, and draws stylometric verification and academic craft concepts from [`cuongducle/viet-humanize`](https://github.com/cuongducle/viet-humanize) (MIT), [`Master-cai/Research-Paper-Writing-Skills`](https://github.com/Master-cai/Research-Paper-Writing-Skills) (MIT), and [`Kiterlin/anti-defensive-writing`](https://github.com/Kiterlin/anti-defensive-writing) (MIT).
