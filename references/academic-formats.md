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

- **Zero fabricated sources:** Never invent author names, DOIs, journal titles, page numbers, or statistics. If the user's outline lacks a citation for an empirical claim, insert `[CITE NEEDED: topic]` and flag it clearly.
- **Fact-preservation check:** After rewriting any paragraph, verify every date, number, entity name, and causal direction matches the source notes.

## Reverse Outlining & Paragraph Craft

Before finalizing any section, test each paragraph as an independent unit:

1. **One message per paragraph:** State the paragraph's core claim in its opening sentence and link each following sentence via cause, contrast, evidence, or boundary condition.
2. **Reverse outline check:** Extract `(Thesis) <- (Paragraph Topic Sentence) <- (Concrete Evidence)` for the section. Cut or merge any paragraph whose topic sentence does not advance the section's core argument.

## Claim-Evidence Alignment Map

Verify major Introduction, Abstract, and Discussion claims before delivery:

| Claim | Supporting Evidence / Citation | Status |
|---|---|---|
| Exact empirical or analytical claim | Specific figure, table, dataset, or `(Author, Year)` | `supported` / `needs evidence` |

Never ship an unsupported `needs evidence` claim in Abstract or Conclusion—either add verified user evidence or narrow the claim's scope.

## 5-Dimension Self-Review Gate

Scan the finished draft as a skeptical reviewer across five axes:
1. **Contribution:** Is the specific problem gap or deliverable clear without inflated significance?
2. **Writing clarity:** Are technical terms defined before reuse and transitions explicit?
3. **Empirical strength:** Do numbers, tables, or citations back every quantitative assertion?
4. **Completeness:** Are limitations, scope bounds, and edge conditions stated honestly?
5. **Method soundness:** Can the implementation or methodology steps be followed reproducibly?

## Anti-Defensive Academic Prose

Cut apologetic disclaimers that weaken claims without adding analytical scope (*"merely a preliminary attempt"*, *"cannot generalize to all contexts"*, *"we do not claim superiority in every case"*). State exact operating bounds and empirical trade-offs directly:
- *Defensive:* Although accuracy was slightly lower, the method still offers limited usefulness.
- *Direct:* Latency dropped from 100 ms to 60 ms at 89% accuracy versus 90% for the baseline under the same split.

Keep evidence-based uncertainty (`may`, `suggests`, `within this sample`) when causal proof is absent.

## Editorial Figures & Diagrams

When a report or paper needs an architecture diagram, ERD, flowchart, sequence diagram, or chart (`bar`, `line`, `box-plot`, `heatmap`, `scatter`), invoke `skills/diagram-design/SKILL.md` to emit clean self-contained HTML/SVG figures (verified with `python skills/diagram-design/scripts/self_check.py`) instead of default Mermaid output.
