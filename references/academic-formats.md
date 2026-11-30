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
