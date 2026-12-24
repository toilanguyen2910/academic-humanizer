# Academic Formats & Protected Zones

## Protected Zones Lock (Never Alter)

During any drafting, humanizing, or audit-rewrite pass, treat the following spans as immutable unless the user explicitly asks to fix formatting inside them:

1. **In-text citations & reference entries:** `(Author, Year, p. X)`, `[1]`, `[12, 14]`, footnotes, DOIs, URLs, and `## References` / `## Tài liệu tham khảo`.
2. **Direct quotations:** Any text enclosed in quotation marks or Markdown blockquotes (`> ...`).
3. **Quantitative & formal elements:** Measured values, p-values, sample sizes (`n = 124`), equations (`$...$`, `$$...$$`), code blocks, and Markdown tables.
4. **Verified domain terminology:** Proper technical terms (e.g., *heteroskedasticity*, *fly-by-wire*, *ANOVA*, *tỷ số truyền*, *mô-men xoắn*) must never be swapped for generic synonyms.

## Structure Anti-Templating by Document Type

| Format | Common AI Template Trap | Human Academic Counter-Move |
|---|---|---|
| **Argumentative Essay** | 5 symmetric paragraphs (100–120 words each) ending with "In conclusion, challenges and opportunities." | Vary paragraph length intentionally (60-word sharp rebuttal beside 180-word deep case analysis). Open with a concrete tension or data contradiction. |
| **IMRaD / NCKH Report** | Textbook background summary in Introduction; robotic bullet lists in Discussion. | Open Introduction at the specific empirical gap; use passive voice in Methods where standard; write Discussion as uneven interpretive prose linking back to specific figures/tables. |
| **Literature Review** | Sequential summaries ("Author A found X. Author B found Y. Author C found Z."). | Group studies around methodological disagreements, contradictory findings, or boundary conditions rather than one-paper-per-paragraph summaries. |

## Citation & Integrity Rules

### Three-Priority Editing Order

Fix drafts strictly in this order — polishing style before checking accuracy produces fluent errors:
1. **Scientific & Factual Accuracy:** Model names, release versions, dataset/feature ceilings, licenses, benchmark scope, and hardware protocols.
2. **Argument & Reasoning Architecture:** Causal mechanisms, why methods evolved, boundary conditions, and authorial synthesis.
3. **Prose & Style:** Sentence rhythm, breaking overloaded clauses, cutting formulaic pivots, and clean first-mention terminology.

### Source-Tier, Version & License Hygiene

- **Zero fabricated sources:** Never invent author names, DOIs, journal titles, page numbers, or statistics. If the user's outline lacks a citation for an empirical claim, insert `[CITE NEEDED: topic]` and flag it clearly.
- **Primary-source priority ladder:** Prefer sources in descending authority: (1) peer-reviewed paper, (2) technical report, (3) official documentation/repository, (4) author technical blog, (5) third-party summary. Never rely on a blog or summary as sole evidence for an empirical claim.
- **Fact-preservation check:** After rewriting any paragraph, verify every date, number, entity name, and causal direction matches the source notes.
- **Source-tier & benchmark hygiene:** Explicitly separate peer-reviewed empirical studies (e.g., NeurIPS, Nature) from vendor self-reported benchmarks, release notes, or unrefereed preprints. Keep hardware-confounded speed measurements (e.g., GPU vs. CPU) distinct from predictive accuracy findings rather than collapsing both into one caveat.
- **Version & limit provenance:** Distinguish paper-verified limits, software recommended ceilings, and experimental setups; never splice numbers from different model versions into one unattributed claim.
- **Open-source vs. commercial-use hygiene:** Public source code (e.g., Apache 2.0) does not automatically imply open model weights or unrestricted commercial rights. Verify both code and weight licenses before stating commercial usability.
- **Taxonomic precision:** Never collapse a specific model family into a broader parent term loosely (e.g., do not substitute *decision trees* / *cây quyết định* for *GBDT* across a technical comparison), and verify architectural mechanism descriptions against the cited paper.

## Authorial Trace Gate & Epistemic Separation

Even a paragraph with zero AI tells and high citation density reads as AI-synthesised when it lists papers chronologically (*Study A -> Study B -> Model C -> Model D*) without authorial judgement. Every survey or related-work section should carry explicit authorial trace:
1. **Selection rationale:** Why these studies or model generations were chosen over others.
2. **Comparison criterion:** Which exact axis (dataset size, evaluation protocol, hardware budget, latency vs. accuracy) anchors the comparison.
3. **Generalization boundary:** Where a cited benchmark stops applying (sample-size ceiling, feature cap, hardware mismatch).
4. **Operational takeaway:** What the synthesis implies for the author's own research design or method choice.

### Three Epistemic Layers (Never Flatten Into One Tone)

Keep three registers visibly distinct inside analytical prose:
- **Source-reported fact:** What a specific paper or vendor report measured, under what version, dataset, and hardware.
- **Mechanistic explanation:** Plain-language explanation of *why* a method works or hits a scaling/complexity constraint — explain every critical number instead of dropping unexplained "decorative precision".
- **Bounded authorial assessment:** The author's own qualified conclusion and explicit operating limits.

### Paragraph Synthesis Move & First-Mention Terms

- **Paragraph arc:** Prefer `Claim -> Evidence -> Mechanism -> Boundary -> Link` over flat chronological paper listings.
- **First-mention term rule (EN/VI):** In Vietnamese technical prose, define a key English term once on first mention (e.g., *Học trong ngữ cảnh (In-Context Learning – ICL)*), then reuse the concise form instead of packing `>= 4` parenthetical English translations into one paragraph (`gloss_overload`).

## Reverse Outlining & Paragraph Craft

Before finalizing any section, test each paragraph as an independent unit:

1. **One message per paragraph:** State the paragraph's core claim in its opening sentence and link each following sentence via cause, contrast, evidence, or boundary condition.
2. **Reverse outline check:** Extract `(Thesis) <- (Paragraph Topic Sentence) <- (Concrete Evidence)` for the section. Cut or merge any paragraph whose topic sentence does not advance the section's core argument.

## Claim-Evidence & Spec Verification Ledger

Verify major claims, version ceilings, and benchmark numbers before drafting or delivery:

| Claim / Spec | Primary Source & Version | Scope (Paper / Recommended / Hardware) | Status |
|---|---|---|---|
| Exact empirical claim or model limit | `(Author, Year)` or versioned technical report | Exact dataset/hardware/license condition | `verified` / `needs check` |

Never ship an unverified spec or unsupported claim in Abstract or Conclusion — verify against the primary source or narrow the claim's scope.

## 6-Dimension Self-Review Gate

Scan the finished draft as a skeptical reviewer across six axes:
1. **Contribution:** Is the specific problem gap or deliverable clear without inflated significance?
2. **Writing clarity:** Are technical terms defined once on first mention, mechanisms explained in plain prose, and transitions explicit?
3. **Empirical strength:** Do verified primary sources, tables, or citations back every quantitative assertion?
4. **Completeness:** Are limitations, scope bounds, license terms, and hardware caveats stated honestly?
5. **Method soundness:** Can the implementation or methodology steps be followed reproducibly?
6. **Author accountability (oral defense test):** Could the author explain every mechanism, scaling trade-off, and benchmark caveat in this draft orally without reopening AI?

## Anti-Defensive Academic Prose

Cut apologetic disclaimers that weaken claims without adding analytical scope (*"merely a preliminary attempt"*, *"cannot generalize to all contexts"*, *"we do not claim superiority in every case"*). State exact operating bounds and empirical trade-offs directly:
- *Defensive:* Although accuracy was slightly lower, the method still offers limited usefulness.
- *Direct:* Latency dropped from 100 ms to 60 ms at 89% accuracy versus 90% for the baseline under the same split.

Keep evidence-based uncertainty (`may`, `suggests`, `within this sample`) when causal proof is absent.

## Editorial Figures & Diagrams

When a report or paper needs an architecture diagram, ERD, flowchart, sequence diagram, or chart (`bar`, `line`, `box-plot`, `heatmap`, `scatter`), invoke `skills/diagram-design/SKILL.md` to emit clean self-contained HTML/SVG figures (verified with `python skills/diagram-design/scripts/self_check.py`) instead of default Mermaid output.
