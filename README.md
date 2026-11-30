# Academic Humanizer

An academic writing, editing, and stylometric auditing skill built on top of [`blader/humanizer`](https://github.com/blader/humanizer) (MIT). Designed for essays, literature reviews, IMRaD papers, and Vietnamese research reports (*tiểu luận*, *báo cáo NCKH*).

![Academic Humanizer Architecture](docs/architecture.svg)
*[Interactive HTML diagram](docs/architecture.html) built with bundled [`diagram-design`](skills/diagram-design/SKILL.md).*

## Why this exists

`blader/humanizer` removes 26 surface AI writing tells for general prose, and explicitly notes in its own README that AI detectors still flag most of its output. Academic essays and Turnitin's sentence-level classifier additionally look at:

- **Burstiness & rhythm uniformity** (flat 17–21 word sentences and symmetric 110-word paragraphs)
- **Predictable academic connectors** (*Furthermore*, *Moreover*, *Additionally*, *Bên cạnh đó*, *Hơn thế nữa*)
- **Formal register & citation integrity** (naive humanizers introduce casual contractions or mutate quotes, citations, and domain terminology)

`academic-humanizer` solves this with a 4-stage workflow, a **Protected Zones Lock** for citations/numbers/terms, optional personal **Voice Sample Anchoring**, Vietnamese academic tell coverage (`§V1–§V15`), and a zero-dependency Python audit loop (`scripts/stylometry_audit.py`).

> **Honest Turnitin calibration:** Turnitin hides numerical AI scores below `20%` behind an asterisk (`*%`), requires `>= 300` words of continuous prose, and currently runs AI Writing Detection on English (plus ES, JA, AR, DE, NL, TR) — Vietnamese submissions receive Similarity reports only. `scripts/stylometry_audit.py` measures verifiable local proxies (`burstiness_cv`, uniform streaks, paragraph CV, starter diversity, EN/VI tells) and does not call Turnitin's proprietary model.

## Installation

### Antigravity / Codex / Gemini CLI / Windsurf / Universal (`skills` CLI)

```bash
npx skills add toilanguyen2910/academic-humanizer --full-depth --skill '*' --global --agent '*'
```

> Installs both `academic-humanizer` (prose, citations, stylometry) and bundled `diagram-design` (`skills/diagram-design/`, 52 self-contained HTML/SVG diagram types from [`cathrynlavery/diagram-design`](https://github.com/cathrynlavery/diagram-design)). Omit `--full-depth --skill '*'` to install `academic-humanizer` alone.

### Claude Code

```text
/plugin marketplace add toilanguyen2910/academic-humanizer
/plugin install academic-humanizer@academic-humanizer
```

### Cursor / pi

```bash
pi install git:github.com/toilanguyen2910/academic-humanizer
```

## CLI Usage (`scripts/stylometry_audit.py`)

Works on `.md`, `.txt`, and `.docx` files using Python 3.11+ standard library only:

```bash
python scripts/stylometry_audit.py essay.docx --lang auto
python scripts/stylometry_audit.py draft.md --voice-sample my_previous_paper.md --verify-before original.md --json
```

Check pattern parity against upstream `blader/humanizer`:

```bash
python scripts/sync_upstream.py
```

## Patterns Covered

### Upstream Core (`blader/humanizer` v4.0.0 + Academic Overrides)

| # | Pattern | Academic Handling |
|---|---|---|
| 1 | **Not X but Y** | State claims directly unless correcting a cited misconception |
| 2 | **One-line closers and dramatic fragments** | Cut zingers; end paragraphs on evidence or consequence |
| 3 | **Sayings that sound deep** | Replace faux-profound phrases with concrete mechanisms |
| 4 | **Staged run-up before the point** | Open sections with the claim, method, or gap directly |
| 5 | **Arguing with no one** | Remove phantom objections unless citing a real study |
| 6 | **Forced triads** | Break reflexive rule-of-three noun strings |
| 7 | **Repeated sentence openings** | Ban consecutive *Furthermore/Moreover/Additionally* chains |
| 8 | **Dashes as the universal connector** | Replace AI em-dashes with commas, parentheses, or split sentences |
| 9 | **Stacked qualifiers** | Keep single evidence-backed hedges; strip stacked uncertainty |
| 10 | **Hyphenated pairs everywhere** | Hyphenate before noun only (`long-term study` vs `in the long term`) |
| 11 | **Passive voice and missing subjects** | Keep passive in Methods where standard; active in Analysis |
| 12 | **Overused AI words** | Purge *delve, pivotal, tapestry, underscore, showcase, leverage* |
| 13 | **Inflated significance** | Cut legacy claims and "challenges and opportunities" conclusions |
| 14 | **Vague connection or association** | Name the exact statistical, causal, or institutional link |
| 15 | **Shallow -ing phrases** | Cut dangling participial add-ons unsupported by citation |
| 16 | **Sales language** | Replace promotional adjectives with observable attributes |
| 17 | **Borrowed authority** | Replace "experts argue" with `(Author, Year)` or delete |
| 18 | **Avoiding is, are, and has** | Use plain *is*, *are*, *has* over *serves as* / *boasts* |
| 19 | **Bold as decoration** | Remove mid-paragraph bolding; retain only rubric headings |
| 20 | **Decorative headings** | Use plain rubric capitalization; strip emojis and arrows |
| 21 | **Curly quotation marks** | Enforce consistent format quotes; avoid contractions in formal papers |
| 22 | **Chatbot residue** | Remove conversational greetings, offers, and wrappers |
| 23 | **Knowledge-limit disclaimers and guesses** | Flag missing sources as `[CITE NEEDED]` instead of guessing |
| 24 | **A heading repeated in the first sentence** | Start directly with substance after headings |
| 25 | **Writing about the document instead of its subject** | Avoid self-referential filler unless formal dissertation roadmap |
| 26 | **Re-explaining what the reader knows** | Skip textbook definitions in upper-level papers |

### Vietnamese Academic Extensions (`§V1–§V15`)

| # | Pattern | Fix |
|---|---|---|
| V1 | **Mở đầu sáo rỗng theo bối cảnh** | Cut *"Trong bối cảnh hiện nay"*; open with the specific research gap |
| V2 | **Cấu trúc đối xứng giả** | Avoid repetitive *"Không chỉ... mà còn..."*; state causal facts directly |
| V3 | **Cụm từ thổi phồng vai trò** | Replace *"đóng vai trò then chốt"* with the measurable effect |
| V4 | **Kết đoạn công thức** | Cut *"Nhìn chung / Tổng kết lại"*; end on concrete findings |
| V5 | **Sáo ngữ hai chiều** | Replace *"mở ra nhiều cơ hội và thách thức"* with exact benefits/limits |
| V6 | **Chuỗi từ nối cơ học** | Break consecutive *"Bên cạnh đó / Thêm vào đó / Hơn thế nữa"* |
| V7 | **Danh hóa rỗng** | Replace *"mang tính chất..."* with direct verbs or concrete terms |
| V8 | **Khẳng định quy nạp sáo** | Replace *"là minh chứng rõ nét"* with direct table/source attribution |
| V9 | **Mở đầu tiến bộ công thức** | Cut *"Với sự phát triển không ngừng..."*; start at the technical gap |
| V10 | **Cụm từ suy diễn sáo** | Replace *"Từ đó có thể thấy / Điều này cho thấy rằng"* with evidence |
| V11 | **Đối lập hai vế máy móc** | Break forced *"Một mặt..., mặt khác..."* symmetry |
| V12 | **Khẳng định tất yếu rỗng** | Cut *"Không thể phủ nhận rằng / Cần thiết phải nhấn mạnh rằng"* |
| V13 | **Né động từ `là` và mượn uy tín không tên** | Replace *"được xem là"* with *là* and unnamed experts with `(Author, Year)` |
| V14 | **Khuôn cầm canh và tối thượng sáo** | Cut *"qua đó khẳng định"* and unsupported *"một trong những ... nhất"* |
| V15 | **Từ vựng thổi phồng sáo tiếng Việt** | Purge *"đánh dấu bước ngoặt / mở ra kỷ nguyên mới"*; keep tech terms |

## Attribution & License

MIT License. Incorporates pattern taxonomy and packaging structure from [`blader/humanizer`](https://github.com/blader/humanizer) (MIT), bundles [`cathrynlavery/diagram-design`](https://github.com/cathrynlavery/diagram-design) (MIT) under `skills/diagram-design/`, and draws stylometric verification and academic craft concepts from [`cuongducle/viet-humanize`](https://github.com/cuongducle/viet-humanize) (MIT), [`Master-cai/Research-Paper-Writing-Skills`](https://github.com/Master-cai/Research-Paper-Writing-Skills) (MIT), and [`Kiterlin/anti-defensive-writing`](https://github.com/Kiterlin/anti-defensive-writing) (MIT).
