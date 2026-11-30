# Turnitin AI Detection Calibration Notes

## How Turnitin Evaluates Submissions

1. **Qualifying prose scope:** Turnitin isolates long-form prose of **300 to 30,000 words**. Bullet lists, tables, code blocks, equations, and reference sections are excluded or unsuitable.
2. **Sentence-level statistical scoring:** Turnitin evaluates token predictability (perplexity) and structural/rhythm uniformity (burstiness) across local sentence windows rather than matching exact strings like Similarity checking.
3. **The `< 20%` and `*%` rule:** Turnitin only reports a numerical percentage and highlights passages when predicted AI writing reaches **20% or higher**. Scores from **1% to 19%** are masked with an asterisk (`*%`) to minimize false positives. Targeting `< 15%` means keeping both sentence-level uniformity and tell density well below that 20% floor.
4. **Language support:** Turnitin AI Writing Detection currently scores **English** (including Turnitin's AI-paraphraser/bypasser model), Spanish, Japanese, Arabic, German, Dutch, and Turkish. **Vietnamese submissions currently receive Similarity reports only**, though external detectors and future updates still evaluate Vietnamese prose patterns.

## Why Naive Humanizers Fail

- Removing surface buzzwords alone leaves uniform 17–21 word sentences (**low burstiness**) and high-probability academic transitions (**low perplexity**), so `blader/humanizer` explicitly notes detectors still flag most of its output.
- Automated synonym-spinners distort technical terms and create unnatural syntactic entropy that Turnitin's English AI-paraphraser detector specifically targets.

## Target Stylometric Profile (`scripts/stylometry_audit.py`)

Use these quantitative targets as **local diagnostic proxies** (never as a substitute for Turnitin's proprietary server):

| Metric | Typical Raw LLM | Target Human Academic Range |
|---|---|---|
| **Burstiness CV (`SD / mean`)** | `< 0.30` | `>= 0.45` (mix 6–11 word verdicts with 24–38 word multi-clause arguments) |
| **Uniform-length streaks** | `>= 4` consecutive sentences within `+-5` words | `0` streaks |
| **Paragraph length CV** | `< 0.15` (symmetric blocks) | `>= 0.25` (purposeful short pivots + deep analytical paragraphs) |
| **Starter diversity** | `< 0.65` + chained *Furthermore/Moreover* | `>= 0.75`, `<= 1` formal sentence-initial connector per 300 words |
| **AI tells (`§1–§26`, `§V1–§V8`)** | `5+` per 300 words | `0` high-signal tells |
| **Voice alignment** | Generic neutral voice | Grounded in author notes + matched to `--voice-sample` rhythm |
