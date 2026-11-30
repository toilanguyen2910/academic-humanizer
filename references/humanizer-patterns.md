# Humanizer Patterns & Academic Register Overrides

Adapted from `blader/humanizer` v4.0.0 (`§1–§26`) and extended with Vietnamese academic AI tells (`§V1–§V8`). Apply every pattern while preserving citations, exact data, quotes, and scholarly register.

---

## A. Staging instead of stating

### 1. Not X but Y
Cut empty rhetorical contrasts ("not only X, but also Y", "it is not X, it is Y", "X rather than Y", "This does not mean X. It means Y."). State the claim directly unless the negative half rejects an explicitly cited misconception.
- *Before:* It is not merely a technical upgrade, it is a fundamental transformation of institutional governance.
- *After:* The software changes how agencies route and audit case decisions.

### 2. One-line closers and dramatic fragments
Delete standalone summary zingers ("That distinction matters.", "Overall, this highlights...") and dramatic fragments. End paragraphs on evidence or analytical consequence.

### 3. Sayings that sound deep
Replace faux-profound framing ("at its core", "what really matters", "the real question is", "X is the architecture of Y") with the concrete mechanism.

### 4. Staged run-up before the point
Delete throat-clearing openers ("Let us explore", "Here is what you need to know", "The hard part is"). Open sections with the claim, question, or method directly.

### 5. Arguing with no one
Cut phantom strawmen ("Some might say... but", "This is not to say", "A tempting approach would be") unless replying to a named study you cite immediately.

---

## B. Rhythm by rule

### 6. Forced triads
Break automatic rule-of-three noun strings ("efficiency, transparency, and accountability") and triple-example runs. Use two sharp points or develop one concrete case in full.

### 7. Repeated sentence openings
Never open 3+ sentences in a row with the same subject or chained transitional adverbs (*Furthermore*, *Moreover*, *Additionally*, *Consequently*). Vary between subject-first, subordinate condition, prepositional anchor, and short verdict sentences.

### 8. Dashes as the universal connector
Strip em dashes (`—`), en dashes (`–`), and spaced hyphens (` -- `) used as clause connectors unless matched to the author's sample rate. Replace with commas, parentheses, colons, or split into two uneven sentences. Keep hyphens inside compound modifiers and numeric page/year ranges (`pp. 41–59`) intact.

### 9. Stacked qualifiers
- **Academic Override:** Keep single evidence-backed academic hedges (*suggests*, *appears consistent with*, *within this sample*). Strip stacked hedging ("could potentially arguably", "it is worth noting that", "it is important to note").

### 10. Hyphenated pairs everywhere
Hyphenate compound modifiers before a noun (`long-term effects`), drop the hyphen predicatively (`the effects are long term`). Keep standard dictionary hyphenations intact.

### 11. Passive voice and missing subjects
- **Academic Override:** Keep passive voice in **Methods / Experimental Setup** where standard discipline style omits the actor ("Samples were centrifuged at 3,000 rpm"). Use active voice in **Introduction, Analysis, and Discussion** whenever naming the actor or study clarifies agency.

---

## C. Inflation and borrowed authority

### 12. Overused AI words
Eliminate stock LLM words: *delve, tapestry, multifaceted, pivotal, paramount, interplay, intricate, intricacies, underscore, showcase, garner, testament, transformative, groundbreaking, evolving landscape, meticulous, foster, leverage, streamline, empower, vibrant, enduring, crucial*. Keep technical terms only when standard in the field (e.g., *gate* in logic circuits, *robust* in *robust regression*).

### 13. Inflated significance
Strip unearned legacy claims ("stands as a testament", "plays a pivotal role", "faces both challenges and opportunities", "enduring legacy", "in conclusion, X faces challenges and opportunities"). End conclusions on concrete findings, boundary conditions, or specific future tests.

### 14. Vague connection or association
Replace "is associated with", "in connection with", or "tied to" with the exact causal, statistical, or organizational link (correlation coefficient, funding role, policy mechanism).

### 15. Shallow -ing phrases
Cut dangling participial add-ons ("..., underscoring the importance of...", "..., highlighting how...", "..., fostering innovation") unless supported by cited evidence in the sentence.

### 16. Sales language
Remove promotional adjectives (*stunning, breathtaking, renowned, rich, profound, commitment to*). State observable attributes and counts instead.

### 17. Borrowed authority
Replace unnamed "experts argue", "observers note", or "industry reports suggest" with the exact cited author `(Author, Year)` or delete the unsupported claim.

### 18. Avoiding is, are, and has
Replace "serves as", "functions as", "stands as", "represents a", and "boasts/features" with plain *is*, *are*, or *has*.

---

## D. Formatting by rule

### 19. Bold as decoration
- **Academic Override:** Remove mid-paragraph decorative bolding and inline `**Label:** explanation` lists in essay prose. Retain bold strictly for formal structural headings or table headers required by the university rubric.

### 20. Decorative headings
Use plain sentence case (or exact rubric capitalization required by APA/VAA guidelines). Remove emojis, arrows, and repeated document-title H1 headers.

### 21. Curly quotation marks
- **Academic Override:** Follow the target journal/document quote style consistently (straight ASCII `"` in Markdown/LaTeX source; typographic quotes inside `.docx` if uniform). Forbid casual contractions (`it's`, `don't`, `won't`) in formal academic papers unless quoting speech or writing a personal reflection.

---

## E. Leftovers from the chat and the draft

### 22. Chatbot residue
Delete any conversational framing ("Great question", "Certainly", "I hope this helps", "Here is the essay").

### 23. Knowledge-limit disclaimers and guesses
Remove model training cutoffs and hedge-guesses ("based on available information", "while exact details remain scarce"). State only verified facts from user sources or mark explicit `[VERIFY SOURCE]` placeholders.

### 24. A heading repeated in the first sentence
If `## Methodology` opens with "Methodology is essential...", cut that sentence and start directly with the design or sample.

### 25. Writing about the document instead of its subject
Replace meta-narration ("this section is organized by", "as mentioned above in this paper") with direct analytical transitions, unless a formal dissertation roadmap is required in Chapter 1.

---

## F. Writing for the wrong reader

### 26. Re-explaining what the reader knows
Do not re-define foundational textbook terms (`machine learning`, `supply and demand`) in upper-level papers unless defining an operational threshold for your study. Lead with the paper's specific variable or gap.

---

## G. Vietnamese Academic Tells (§V1–§V15)

> **Synonym-spinning warning:** Do not mechanically rotate technical terms or ordinary verbs (`tối ưu hóa`, `nâng cao`, `triển khai`) with rare synonyms to boost lexical diversity; artificial synonym rotation increases AI-paraphraser signatures (`MATTR` inflation) and hurts domain precision.

### V1. Mở đầu sáo rỗng theo bối cảnh
Cut *"Trong bối cảnh hiện nay / toàn cầu hóa / kỷ nguyên số"*. Open with the specific research problem, policy, or dataset.

### V2. Cấu trúc đối xứng giả
Avoid repeating *"Không chỉ A mà còn B"* across paragraphs. State A and B directly with explicit causal or empirical links.

### V3. Cụm từ thổi phồng vai trò
Replace *"đóng vai trò quan trọng/then chốt"* with the measurable effect or concrete function in the system.

### V4. Kết đoạn công thức
Cut *"Nhìn chung"*, *"Tổng kết lại"*, *"Tóm lại"*. End paragraphs on a concrete implication, boundary condition, or data result.

### V5. Sáo ngữ hai chiều
Replace *"mở ra nhiều cơ hội và thách thức"* with the exact benefit and exact constraint supported by evidence.

### V6. Chuỗi từ nối cơ học
Never chain *"Bên cạnh đó"*, *"Thêm vào đó"*, *"Hơn thế nữa"*, *"Ngoài ra"* at the start of consecutive sentences or paragraphs. Connect paragraphs through shared concepts or contrast instead.

### V7. Danh hóa rỗng
Replace *"mang tính chất đột phá/cấp thiết"* with direct verbs or concrete adjectives backed by evidence.

### V8. Khẳng định quy nạp sáo
Replace *"là minh chứng rõ nét cho..."* with *"kết quả từ [nguồn/bảng] cho thấy..."*.

### V9. Mở đầu tiến bộ công thức
Cut *"Với sự phát triển không ngừng / vượt bậc / nhanh chóng"*. Start directly with the technical constraint or empirical problem.

### V10. Cụm từ suy diễn sáo
Replace *"Từ đó có thể thấy"*, *"Từ đó cho thấy"*, *"Điều này cho thấy rằng"* with the specific mechanism or measured result.

### V11. Đối lập hai vế máy móc
Break forced *"Một mặt..., mặt khác..."* symmetry unless weighing two genuinely balanced empirical trade-offs.

### V12. Khẳng định tất yếu rỗng
Remove *"Không thể phủ nhận rằng"* and *"Cần thiết phải nhấn mạnh rằng"*; state the claim directly with supporting evidence.

### V13. Né động từ `là` và mượn uy tín không tên
Replace *"được xem là"*, *"được coi là"*, *"hiện diện như một"* with direct *là* or specific functional verbs; replace *"chuyên gia cho rằng"*, *"các nhà nghiên cứu chỉ ra"*, *"báo cáo ngành chỉ ra"* with exact cited sources `(Author, Year)`.

### V14. Khuôn cầm canh và tối thượng sáo
Cut dangling filler clauses (*"qua đó khẳng định..."*, *"nhằm mục đích nâng cao..."*) and unsupported superlatives (*"một trong những ... nhất"*). State the concrete result or comparative benchmark instead.

### V15. Từ vựng thổi phồng sáo tiếng Việt
Purge unmistakable clichés (*"đánh dấu bước ngoặt"*, *"mở ra kỷ nguyên mới"*, *"tương lai tươi sáng"*, *"hướng đi đúng đắn"*, *"di sản bền vững"*, *"tiềm năng to lớn"*, *"ấn tượng khó quên"*, *"in đậm dấu ấn"*). Keep ordinary technical verbs (`tối ưu hóa`, `nâng cao`, `triển khai`, `ứng dụng`) untouched when used accurately.
