# Turnitin AI Detection Calibration Notes

> **Read this first.** Everything below is a model of the target built from public vendor
> documentation, public research, and engineering inference. None of it is an internal
> Turnitin specification. No local tool can reproduce the vendor score. Labels used:
> **[DOC]** = vendor- or literature-documented, **[INF]** = inferred from documented
> behaviour plus standard classifier engineering, **[UNC]** = unverified.

## How Turnitin Evaluates Submissions

1. **It is a supervised classifier, not a perplexity formula.** The vendor describes detection of *patterns* of generative writing and reports **sentence-level highlighting**. A document-level perplexity threshold cannot produce per-sentence opinions, so the product sits above the perplexity layer. **[INF]**
2. **Qualifying prose scope:** long-form prose of roughly **300 to 30,000 words**. Bullet lists, tables, code blocks, equations, and reference sections are excluded or unsuitable. Below ~300 words of qualifying text no percentage is produced. **[DOC]**
3. **Two granularities:** a document percentage and paragraph/sentence-level judgements. The document percentage is an *aggregate*; the paragraph is the atom. **[DOC for existence; UNC for the aggregation rule]**
4. **The `< 20%` masking rule.** A numeric percentage is shown only at 20% or above; scores from 1–19% are masked with an asterisk (`*%`). **[DOC]**
5. **Language support:** released for **English**; the vendor advises against relying on the AI indicator for non-English submissions. Vietnamese submissions therefore receive Similarity reports only, and any AI judgement on Vietnamese text is outside the product's stated competence. **[DOC]**

### The asterisk is masking, not safety

`*%` means "under 20, withheld", not "clean". That band is where the vendor has decided its own
estimate is too unreliable to display — **including on false positives**. Aiming at 19% targets
the display layer, not the decision layer. Do not build a strategy around it.

## Why Naive Humanizers Fail

- Removing surface buzzwords leaves uniform 17–21 word sentences and high-probability academic
  transitions. `blader/humanizer` says in its own README that detectors still flag most of its
  output. **[DOC]**
- Synonym-spinning distorts technical terms and adds unnatural syntactic entropy — a signature
  that paraphrase-aware detectors are trained on. The catalogue warns against it for this reason.

## The Signal Underneath

```
perplexity  = exp( −(1/N) Σ log P(wᵢ | w_<i) )      mean predictability under a reference model
burstiness  = variance of that predictability      GPTZero's public framing
```

Machine text is low-perplexity under its own generator (it samples from its own distribution) and
low-variance. Human text is uneven: a plain sentence, then a strange one.

**The inverse is not true.** Several human populations occupy the same region — formulaic academic
register, translated text, and **second-language English**. That overlap is the section below.

## The Non-Native Writer Constraint

Liang et al. (2023), *GPT detectors are biased against non-native English writers*: **61.22%** of
TOEFL essays were classified as AI across seven detectors. **[DOC]**

The mechanism is structural, not a stereotype. A competent L2 academic writer optimises for
correctness under uncertainty: high-frequency vocabulary, conservative syntax, exam templates,
error-free regularity. Every one of those is *by definition* low perplexity and low burstiness.

**The intuitive fix is wrong.** "Write more like a native speaker" swaps one formulaic regime for
another — native academic register is equally templated, and its templates are exactly the
sequences LLMs emit most. Moving toward it can move the text *toward* the machine distribution.

### Direction of risk

Any pass that **increases regularity** — narrower vocabulary, uniform sentence length, standardised
paragraph shape — is a **risk-increasing pass** for a non-native author. This is the opposite of the
usual "polish it up" instinct, and it is why the engine gates on evidence density rather than on
cosmetic cleanup.

## What Moves a Real Classifier vs. What Only Moves a Toy

| Intervention | Moves a trained classifier? | Notes |
|---|---|---|
| Rewriting word choice per sentence toward the specific and idiomatic | **Yes, moderately** | Changes which tokens could have been chosen |
| **Adding low-probability, content-specific vocabulary** (real names, figures, domain terms used correctly) | **Yes** | The only intervention that also makes the essay better |
| Syntactic variance — mixing short verdicts with long subordinated clauses | Yes, modestly | Secondary |
| Human-origin drafting (model as critic only) | **Yes, strongly** | Most effective legitimate option |
| Edits that change the *reasoning shape*, not just wording | Yes, structurally | Residual evidence after editing is structural |
| Removing *Furthermore / Moreover / In conclusion* | **Effectively no** | A few tokens inside a noise floor |
| Removing em-dashes | **No** | Formatting at most |
| Removing buzzwords | Negligible | Blacklist detection is a student narrative |
| Diluting a long document so the percentage drops | **No effect on the classifier** | Fitting the display layer — an explicit anti-goal |
| Recursive paraphrasing | Yes, on non-hardened detectors | Corrodes content; not recommended |

**The rule:** interventions that change *which tokens could plausibly have been chosen* move the
classifier. Interventions that delete a handful of surface markers do not.

## Target Stylometric Profile

These are **local diagnostic proxies**. They are not Turnitin's numbers and their correlation with
the vendor score is **unmeasured**.

| Metric | Typical raw LLM | Target human academic range | Machine-checked? |
|---|---|---|---|
| **Burstiness CV (`SD / mean`)** | `< 0.30` | `>= 0.45` | yes — `rhythm` band |
| **Uniform-length streaks** | `>= 4` consecutive sentences within ±5 words | 0 | yes — `uniform_runs` |
| **Repeated sentence openers (§7)** | run of 3+ same subject | 0 | yes — `repeated_openers` |
| **Paragraph length CV** | `< 0.15` | `>= 0.25` | yes — flags below `0.18` (the gate is deliberately looser than the target) |
| **Starter diversity** | `< 0.65` | `>= 0.75` | yes — flags below `0.65` |
| **AI tells, length-normalised** | `5+` per 300 words | 0 high-signal tells | yes — `lexicon` band, normalised per 300 words |
| **ESL template density** | n/a (separate risk channel) | 0 per 300 words | yes — `esl_template` band |
| **Evidence density** | paragraphs with 0 figures/names/citations | every paragraph >= 1.5 specific tokens per 100 words | yes — `evidence` band |
| **MTLD lexical diversity** | 300–320 | 380+ | yes, for documents >= 100 tokens; `null` below that |
| **Mean clause depth** | 1.2–1.3 | 1.4+ | reported; not scored |
| **Nominalisation / 100w** | 7–8 | 2–4 (technical prose varies) | reported; not scored |
| **Voice alignment** | generic neutral voice | matched to `--voice-sample` rhythm and function-word profile | yes, with `--voice-sample` or `--baseline` |

### Why the score is three bands, not one number

The previous engine emitted a single 0–100 `risk_score`. It saturated at 100 on the repository's own
fixture, so every subsequent improvement was invisible — a gauge stuck at full scale. The engine now
reports **four independent bands** (`rhythm`, `lexicon`, `esl_template`, `evidence`), each
length-normalised and each stating its own evidence. Overall level is the **worst axis**, because a
passage can be rhythmically human and still be evidence-starved — and evidence starvation is the
failure mode that survives paraphrase.

## Paragraph-Level Triage (`<= 15%` local buffer) & Vietnamese Submissions

Because detectors evaluate prose at the paragraph/sentence atom before aggregating to a document share, `stylometry_audit.py` scores each paragraph individually (`paragraph_risks`) and reports **`flagged_word_pct`**: the percentage of qualifying words inside `HIGH`-risk paragraphs (paragraphs combining evidence starvation, EN/VI boilerplate templates, AI tells, or flat sentence rhythm).

- **Why `<= 15%` (ideally `0%`):** Keeping `flagged_word_pct <= 15%` provides a local triage buffer below Turnitin's `< 20%` (`*%`) masking boundary without chasing a display-layer percentage. It is a **local diagnostic proxy only**, not a Turnitin score. Fix the longest `HIGH`-risk paragraphs first so every edit yields maximum risk reduction per rewrite.
- **English vs. Vietnamese submissions:** Turnitin's AI indicator is officially released for **English** **[DOC]**; Vietnamese submissions primarily receive **Turnitin Similarity** reports. However, Vietnamese universities and instructors frequently combine Turnitin Similarity with multilingual AI detectors (e.g., Copyleaks, GPTZero, ZeroGPT) or manual stylistic review, and students may also submit English/bilingual drafts. Fixing `HIGH`-risk paragraphs by grounding them in real figures, primary citations, and author-written rough drafts reduces both multilingual AI-style signals and textbook-definition Similarity overlap.
- **Do not use synonym-spinners or AI paraphrasers:** Running a draft through paraphrasing tools (QuillBot, spinbots, or recursive LLM rewrites) distorts domain terminology and leaves unnatural token-substitution entropy — the exact signal Turnitin's AI-paraphrasing classifier (2024+) is trained to flag **[DOC]**. Surgical, evidence-anchored edits on `HIGH`-risk paragraphs are safer and produce better prose.

## Hard Limits

1. **No local proxy equals the vendor score.** Different reference model, different feature set,
   different aggregation, different training data. Correlation is unknown.
2. **The vendor model is versioned** and retrained. A strategy fitted to one version degrades.
3. **The same text can score differently across weeks.**
4. **Model-written text that is lightly edited remains structurally model-like.** The residual
   evidence is in the reasoning shape, not the wording. This is the single most important limit.
5. **False positives cost the author far more than they cost the vendor.** Prefer interventions
   defensible on their own merits — specificity, evidence, authorship — over interventions that are
   only defensible as detector manipulation.

## Research Base

| Paper | Authors | Year | Relevance |
|---|---|---|---|
| DetectGPT: Zero-Shot Machine-Generated Text Detection using Probability Curvature | Mitchell, Lee, Khazatsky, Manning, Finn | 2023 | Curvature/perturbation detection; the feature space is not a single threshold |
| Paraphrasing evades detectors of AI-generated text | Krishna, Song, Karpinska, Wieting, Iyyer | 2023 | Content survives paraphrase; token fingerprints do not |
| Can AI-Generated Text be Reliably Detected? | Sadasivan, Kumar, Balasubramanian, Wang, Feizi | 2023 | Impossibility framing; recursive paraphrase; replicates ESL misclassification |
| GPT detectors are biased against non-native English writers | Liang, Yuksekgonul, Mao, Wu, Zou | 2023 | 61.22% TOEFL misclassification — the load-bearing constraint here |
| A Watermark for Large Language Models | Kirchenbauer, Geiping, Wen, Katz, Miers, Goldstein | 2023 | Token-sampling evidence is removable by resampling |

**Not verified; do not cite until checked:** any specific accuracy number for Turnitin itself;
per-detector breakdown of the 61.22% figure; any claim about chunk sizes, aggregation formulae, or
feature sets; sentence-highlight thresholds; later non-English support details.
