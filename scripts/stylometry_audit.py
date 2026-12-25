#!/usr/bin/env python3
"""Deterministic stylometry and AI-tell audit engine (Python stdlib only)."""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

DISCLAIMER = (
    "Heuristic stylometric risk proxy (not Turnitin's proprietary detector)."
)
MIN_PROSE_WORDS = 300
_MTLD_MIN_TOKENS = 100
DOT_PLACEHOLDER = "\x00"

# Turnitin reports paragraph- and sentence-level judgements, so the paragraph is the
# unit that actually moves a document percentage. Everything downstream is per-paragraph.
_ABBREV_RE = re.compile(
    r"\b(?:et al|Fig|Eq|Dr|Prof|Mr|Ms|Mrs|e\.g|i\.e|vs|No|Vol|Ch|pp|p|St|[A-Z])\.",
    re.UNICODE,
)
_DECIMAL_RE = re.compile(r"(?<=\d)\.(?=\d)")
_REF_HEADER_RE = re.compile(
    r"(?im)^(?:#{1,6}\s*|\*\*)?\s*(?:references|bibliography|works cited|tài liệu tham khảo)"
    r"(?:\s*\([^)\n]*\))?\s*(?:\*\*)?\s*$"
)
_WORD_RE = re.compile(r"[^\W_]+(?:['’\-][^\W_]+)*", re.UNICODE)
_DASH_RE = re.compile(r"—|(?<!\d)–|–(?!\d)| -- ")
_DASH_RE_VI = re.compile(r"—| -- ")

# ---------------------------------------------------------------------------
# Tell rules.
#
# The `implemented` set is deliberately explicit. The catalogue in
# references/humanizer-patterns.md defines 43 patterns; those without a regex here are
# surfaced to the caller as `manual_review_patterns` instead of being silently ignored.
# `validate-package.py` enforces that the two sets partition the catalogue exactly.
# ---------------------------------------------------------------------------
_TELL_RULES: tuple[tuple[str, str, str, re.Pattern[str]], ...] = (
    (
        "1",
        "Not X but Y",
        "en",
        re.compile(
            r"\b(?:not only\b.{1,90}?\bbut\s+also|not just\b.{1,90}?\b(?:but|it[’']?s)|"
            r"not merely\b.{1,90}?\b(?:but|it[’']?s|they)|does not mean\b.{1,80}?\bit means)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "3",
        "Sayings that sound deep",
        "en",
        re.compile(
            r"\b(?:at its core|what really matters|the real question is|the deeper issue|"
            r"heart of the matter)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "4",
        "Staged run-up before the point",
        "en",
        re.compile(
            r"\b(?:let[’']?s dive into|let[’']?s explore|here[’']?s what you need to know|"
            r"here[’']?s the thing|without further ado)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "5",
        "Arguing with no one",
        "en",
        re.compile(
            r"\b(?:this is not to say|a tempting approach|one might be tempted to)\b",
            re.IGNORECASE,
        ),
    ),
    ("8", "Dashes as universal connector", "all", _DASH_RE),
    (
        "9",
        "Stacked qualifiers",
        "en",
        re.compile(
            r"\b(?:could potentially|might arguably|it is worth noting|"
            r"it is important to note)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "12",
        "Overused AI words",
        "en",
        re.compile(
            r"\b(?:delve|delving|tapestry|multifaceted|pivotal|paramount|interplay|"
            r"intricate|intricacies|underscore[sd]?|showcase[sd]?|garner(?:ed|s)?|"
            r"testament|transformative|groundbreaking|meticulous(?:ly)?|"
            r"evolving landscape|foster(?:ing|ed|s)?|leverage[sd]?|streamline[sd]?|"
            r"empower(?:ing|ed|s)?|crucial|vibrant|enduring|quietly)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "13",
        "Inflated significance",
        "en",
        re.compile(
            r"\b(?:stands as a testament|plays a (?:crucial|key|pivotal) role|"
            r"faces both challenges and opportunities|enduring legacy|"
            r"marking a pivotal)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "14",
        "Vague connection or association",
        "en",
        re.compile(
            r"\bis (?:associated|linked|tied) (?:with|to)\b|\bin connection with\b",
            re.IGNORECASE,
        ),
    ),
    (
        "15",
        "Shallow -ing phrases",
        "en",
        re.compile(
            r",\s+(?:underscoring|highlighting|fostering|emphasizing|reflecting|"
            r"showcasing|demonstrating|illustrating)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "16",
        "Sales language",
        "en",
        re.compile(
            r"\b(?:stunning|breathtaking|renowned|profound|world-class|"
            r"cutting-edge|unparalleled|state-of-the-art)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "17",
        "Borrowed authority",
        "en",
        re.compile(
            r"\b(?:experts|observers|analysts|industry reports|researchers)\s+"
            r"(?:argue|note|suggest|say|believe|agree)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "18",
        "Avoiding is/are/has",
        "en",
        re.compile(
            r"\b(?:serves|functions) as (?:an?|the)\b|\bstands as (?:an?|the)\b|"
            r"\brepresents a\b.{0,30}\bshift\b|\b(?:boasts|features) a\b",
            re.IGNORECASE,
        ),
    ),
    (
        "21",
        "Casual contractions in formal prose",
        "en",
        re.compile(
            r"\b(?:it’s|it's|don’t|don't|won’t|won't|can’t|can't|isn’t|isn't|"
            r"aren’t|aren't|doesn’t|doesn't|didn’t|didn't)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "22",
        "Chatbot residue",
        "en",
        re.compile(
            r"\b(?:great question|i hope this helps|certainly!|let me know if)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "23",
        "Knowledge-limit disclaimers",
        "en",
        re.compile(
            r"\b(?:based on available information|up to my last training)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "25",
        "Writing about the document",
        "en",
        re.compile(
            r"\b(?:this (?:section|paper|chapter) is organized|as mentioned (?:above|earlier)|"
            r"as (?:we )?(?:have )?seen (?:above|earlier))\b",
            re.IGNORECASE,
        ),
    ),
    ("V1", "VI staged context opener", "vi", re.compile(r"\btrong bối cảnh (?:hiện nay|toàn cầu hóa|kỷ nguyên số)\b", re.IGNORECASE)),
    (
        "V2",
        "VI not-only-but-also template",
        "vi",
        re.compile(r"\bkhông chỉ\b.{1,100}?\bmà còn\b", re.IGNORECASE),
    ),
    (
        "V3",
        "VI inflated role phrase",
        "vi",
        re.compile(r"\bđóng vai trò (?:quan trọng|then chốt|chủ chốt)\b", re.IGNORECASE),
    ),
    (
        "V4",
        "VI stock academic summary",
        "vi",
        re.compile(r"\b(?:nhìn chung|tổng kết lại|tóm lại)\b", re.IGNORECASE),
    ),
    (
        "V5",
        "VI cliché opportunities-challenges",
        "vi",
        re.compile(r"\bmở ra (?:nhiều )?cơ hội và thách thức\b", re.IGNORECASE),
    ),
    (
        "V6",
        "VI chained transitional adverbs",
        "vi",
        re.compile(r"\b(?:bên cạnh đó|thêm vào đó|hơn thế nữa|ngoài ra)\b", re.IGNORECASE),
    ),
    ("V7", "VI filler nominalization", "vi", re.compile(r"\bmang tính chất\b", re.IGNORECASE)),
    ("V8", "VI inflated evidence claim", "vi", re.compile(r"\blà minh chứng rõ nét\b", re.IGNORECASE)),
    (
        "V9",
        "VI cliché progress opener",
        "vi",
        re.compile(r"\bvới sự phát triển (?:không ngừng|vượt bậc|nhanh chóng|mạnh mẽ)\b", re.IGNORECASE),
    ),
    (
        "V10",
        "VI deductive filler",
        "vi",
        re.compile(
            r"\b(?:từ đó (?:có thể )?thấy|có thể thấy rằng|điều này (?:cho thấy rằng|khẳng định))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "V11",
        "VI mechanical two-side contrast",
        "vi",
        re.compile(r"\bmột mặt\b.{1,120}?\bmặt khác\b", re.IGNORECASE),
    ),
    (
        "V12",
        "VI empty necessity modal",
        "vi",
        re.compile(r"\b(?:cần thiết phải nhấn mạnh rằng|không thể phủ nhận rằng)\b", re.IGNORECASE),
    ),
    (
        "V13a",
        "VI unnamed authority",
        "vi",
        re.compile(
            r"\b(?:chuyên gia cho rằng|các nhà nghiên cứu chỉ ra|báo cáo ngành chỉ ra)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "V13b",
        "VI evasive classification copula",
        "vi",
        re.compile(r"\b(?:được (?:xem|coi) là một|hiện diện như một)\b", re.IGNORECASE),
    ),
    (
        "V14",
        "VI filler transition",
        "vi",
        re.compile(
            r"\b(?:qua đó (?:khẳng định|góp phần|nhấn mạnh|đề cao)|"
            r"nhằm mục đích (?:nâng cao|khẳng định)|đặc biệt đáng chú ý là)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "V15",
        "VI inflated cliché lexicon",
        "vi",
        re.compile(
            r"\b(?:đánh dấu bước ngoặt|bước ngoặt thực sự|mở ra kỷ nguyên|kỷ nguyên mới|tương lai tươi sáng|"
            r"hướng đi đúng đắn|di sản bền vững|tiềm năng to lớn|ấn tượng khó quên|in đậm dấu ấn)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "V17",
        "VI formulaic synthesis pivot or sweeping opener",
        "vi",
        re.compile(
            r"^(?:(?:trong nhiều năm(?: qua)?|trong suốt nhiều (?:năm|thập kỷ)|từ lâu)\s*,|"
            r"về phía\s+(?-i:[A-ZÀ-Ỹ]\w*)\b)|"
            r"\b(?:khắc phục nút thắt này|giải quyết nút thắt này|trước hạn chế (?:này|đó)|"
            r"nhìn từ góc độ này)\b",
            re.IGNORECASE,
        ),
    ),
)

# Regex-metadata per rule, used for dedup grouping and for the catalogue cross-check.
IMPLEMENTED_TELL_IDS: frozenset[str] = frozenset(rule[0] for rule in _TELL_RULES)
MANUAL_REVIEW_IDS: tuple[str, ...] = (
    "2", "6", "7", "10", "11", "19", "20", "24", "26",
)

# Substitutional spellings that all express the same underlying tell. Without this map a
# single phrase such as "stands as a testament" is scored three times (§12 testament,
# §13 stands as a testament, §18 stands as a) — 18 points for four words.
_TELL_FAMILIES: dict[str, str] = {
    "3": "inflated-significance",
    "12": "inflated-significance",
    "13": "inflated-significance",
    "16": "inflated-significance",
    "18": "inflated-significance",
}

_EN_CONNECTOR_RE = re.compile(
    r"^(?:furthermore|moreover|additionally|consequently)\b", re.IGNORECASE
)
_VI_CONNECTOR_RE = re.compile(
    r"^(?:bên cạnh đó|thêm vào đó|hơn thế nữa|ngoài ra)\b", re.IGNORECASE
)
_CONTRACTION_RE = re.compile(
    r"\b[A-Za-z]+[’'](?:t|s|re|ve|ll|d|m)\b", re.IGNORECASE
)

# Two-part Vietnamese function words are single lexical units, not two. Splitting on
# whitespace ("trí tuệ nhân tạo" -> 4 words) inflates qualifying_words and sentence
# length, which are then compared against English-calibrated thresholds.
_VI_MULTISYLLABLE = {
    "ăn uống", "bàn ghế", "báo cáo", "bản chất", "bản đồ", "bàn luận", "bảo vệ", "bằng cấp",
    "biện pháp", "biến đổi", "biểu hiện", "bình đẳng", "buổi sáng", "cách mạng", "cải cách",
    "cảm biến", "căn cứ", "cấu trúc", "cần thiết", "câu hỏi", "chăm sóc", "chính sách",
    "chính phủ", "chi phí", "chỉ số", "chủ đạo", "chủ nghĩa", "chủ thể", "chuyển đổi",
    "chuyển giao", "chứng cứ", "cơ sở", "cơ chế", "công cụ", "công nghệ", "công nhân",
    "cơ hội", "cơ quan", "cư dân", "cứu trợ", "dân số", "dân trí", "dịch bệnh", "dịch vụ",
    "doanh nghiệp", "doanh thu", "đặc điểm", "đặc trưng", "đại diện", "đại học", "đánh giá",
    "đảm bảo", "đơn vị", "đô thị", "đối tượng", "độ chính xác", "độc lập", "đồng bằng",
    "đồng nghiệp", "động lực", "đầu tư", "đề xuất", "dự án", "điều kiện", "điều tra",
    "định hướng", "đời sống", "đường lối", "gia đình", "gia tăng", "giải pháp", "giải thích",
    "giáo dục", "giáo viên", "giới tính", "giới thiệu", "giao dịch", "hàng hóa", "hệ thống",
    "hiệu quả", "hiệu suất", "hiện đại", "hình thức", "hợp tác", "học sinh", "học thuyết",
    "hoạt động", "hội đồng", "hôn nhân", "khách hàng", "kế hoạch", "kết cấu", "kết quả",
    "kết luận", "kết nối", "khoa học", "khó khăn", "khu vực", "khủng hoảng", "kinh doanh",
    "kinh nghiệm", "kinh tế", "lao động", "lãnh đạo", "liên kết", "liên quan", "lợi ích",
    "luật pháp", "lực lượng", "lý luận", "mã hóa", "máy móc", "máy tính", "mặt khác",
    "mặt trời", "mô hình", "mô-men", "mục tiêu", "mức độ", "ngành nghề", "ngân hàng",
    "ngân sách", "nghiên cứu", "nguyên nhân", "nguồn lực", "nguyện vọng", "nhân khẩu",
    "nhân lực", "nhân viên", "nhận thức", "nhân tố", "nhân văn", "nhiệm vụ", "nhóm tuổi",
    "nhịp độ", "niềm tin", "nông nghiệp", "phân tích", "phân phối", "pháp luật", "phát triển",
    "phát hiện", "phương pháp", "phương thức", "phương tiện", "quan hệ", "quản lý", "quản trị",
    "quần chúng", "quốc gia", "quốc tế", "quy định", "quy trình", "quy mô", "quyền lực",
    "sáng kiến", "sản phẩm", "sản xuất", "so sánh", "song song", "số liệu", "sở hữu",
    "suy luận", "tác động", "tài chính", "tài liệu", "tài nguyên", "tâm lý", "tập đoàn",
    "tập thể", "tế bào", "thanh niên", "thành phần", "thị trường", "thể chế", "thể loại",
    "thiết bị", "thiết kế", "thiết lập", "thí nghiệm", "thời gian", "thông tin", "thống kê",
    "thương mại", "thực hiện", "thực tế", "thực trạng", "tiếp cận", "tiếp theo", "tiêu chuẩn",
    "tiêu dùng", "tín dụng", "tính chất", "tính toán", "tình hình", "tổ chức", "tối ưu",
    "tổng quan", "tranh luận", "trách nhiệm", "triển khai", "trí tuệ nhân tạo",
    "trung bình", "trung tâm", "trung học", "truyền thông", "tương lai", "tỷ lệ", "tỷ số",
    "ủy ban", "ứng dụng", "văn hóa", "văn bản", "vấn đề", "vận động", "vật liệu", "vật thể",
    "việc làm", "vị thế", "vốn đầu tư", "xã hội", "xử lý", "y tế", "yếu tố",
}

# ESL academic templates. These look like machine text on surface statistics, but they
# are the hallmark of a second-language writer — a different risk channel from a
# generic-AI tell and therefore reported separately.
_ESL_TEMPLATES_EN = re.compile(
    r"\b(?:it is (?:widely|generally|commonly) (?:believed|agreed|known)|"
    r"there are (?:both )?(?:advantages|benefits) and (?:disadvantages|drawbacks)|"
    r"in today['’]?s (?:society|world)|with the (?:rapid )?development of|"
    r"(?:plays|play) an important role|has (?:drawn|attracted) (?:increasing|growing) attention|"
    r"of (?:great|utmost) importance|becomes increasingly important|"
    r"it is (?:undeniable|obvious|clear) that|last but not least|"
    r"in the field of|from the perspective of)\b",
    re.IGNORECASE,
)
_ESL_TEMPLATES_VI = re.compile(
    r"\b(?:trong bối cảnh (?:hiện nay|toàn cầu hóa|cách mạng công nghiệp|phát triển)|"
    r"(?:đóng|giữ) vai trò (?:vô cùng )?(?:quan trọng|then chốt|thiết yếu|không thể thiếu)|"
    r"không thể phủ nhận rằng|"
    r"mở ra nhiều cơ hội (?:cũng như|và) thách thức|"
    r"mang lại nhiều (?:lợi ích|giá trị) thiết thực|"
    r"góp phần (?:quan trọng )?(?:vào việc )?nâng cao|"
    r"một trong những (?:yếu tố|vấn đề|giải pháp) (?:quan trọng|then chốt|hàng đầu)|"
    r"(?:từ những phân tích trên|qua đó)[,\s]+(?:có thể thấy|cho thấy)|"
    r"(?:nhìn chung|tóm lại|tổng kết lại)[,\s]+(?:có thể khẳng định|việc|chúng ta))\b",
    re.IGNORECASE,
)
_CLAUSE_SUBORDINATORS_EN = re.compile(
    r"\b(?:that|which|because|although|whereas|while|if|unless|when|since)\b",
    re.IGNORECASE,
)
_CLAUSE_SUBORDINATORS_VI = re.compile(
    r"\b(?:bởi vì|vì|mặc dù|dù|tuy nhiên|trong khi|nếu|trừ khi|khiến|nên|do đó|mà)\b",
    re.IGNORECASE,
)

# Reasoning-contingent connectives: a sentence that exists because of the argument rather
# than because a rhetorical slot needed filling.
_REASONING_CONNECTIVE_RE = re.compile(
    r"\b(?:because|since|given that|which is why|only if|unless|whereas|as a result of|"
    r"the reason|explains why|consistent with|contradicts|conditional on)\b",
    re.IGNORECASE,
)
_REASONING_CONNECTIVE_VI_RE = re.compile(
    r"\b(?:bởi vì|do đó|vì vậy|cho nên|chỉ khi|trừ khi|mặc dù|tuy nhiên|ngược lại|"
    r"trái lại|trong khi|giới hạn ở|phụ thuộc vào|không đồng nghĩa|chưa đủ để|"
    r"nguyên nhân|lý do|phù hợp với|mâu thuẫn với|không ngang bằng)\b",
    re.IGNORECASE,
)
# Parenthetical English technical glosses in Vietnamese prose, e.g. "(tree ensembles)",
# "(sparsity-aware)". Excludes years, math expressions, short acronyms, and quoted spans.
_VI_BILINGUAL_GLOSS_RE = re.compile(r"\([A-Za-z][A-Za-z0-9\-\s]{2,55}\)")
_LIT_REF_RE = re.compile(r"\([^)]*\b(?:19|20)\d{2}\b[^)]*\)|\[\d+(?:[-,–]\s*\d+)*\]")


def _count_vi_bilingual_glosses(para: str) -> int:
    """Count inline English technical glosses inside a Vietnamese paragraph."""
    count = 0
    for m in _VI_BILINGUAL_GLOSS_RE.finditer(_mask_for_tells(para)):
        inner = m.group(0)[1:-1].strip()
        if re.search(r"\b(?:19|20)\d{2}\b", inner):
            continue
        if not re.search(r"[A-Za-z]{3,}", inner):
            continue
        if len(inner) <= 4 and inner.isupper():
            continue
        count += 1
    return count


def _find_overloaded_sentences(
    sentences: list[str],
    lang: str,
    sent_lengths: list[int] | None = None,
) -> list[dict[str, object]]:
    """Flag syntactically overloaded sentences (>=65w, or >=50w packed with >=2 parens/semicolons)."""
    hits: list[dict[str, object]] = []
    for idx, sent in enumerate(sentences, start=1):
        wc = sent_lengths[idx - 1] if sent_lengths is not None else len(_tokenize_words(sent, lang))
        if wc < 50:
            continue
        clause_breaks = sent.count("(") + sent.count(";")
        if wc >= 65 or clause_breaks >= 2:
            hits.append(
                {
                    "sentence_index": idx,
                    "words": wc,
                    "parens_and_semicolons": clause_breaks,
                    "excerpt": sent[:120] + ("..." if len(sent) > 120 else ""),
                }
            )
    return hits
_NUMERIC_TOKEN_RE = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)*(?![\w])")
# A paragraph that reasons about a measurement references one without restating it.
# Counting only fresh figures marked every interpretive paragraph as "starved", which
# is a false signal: the failure mode we care about is a paragraph that is generically
# true and unanchored, not one that cites a figure established two paragraphs earlier.
_MEASURE_REFERENCE_RE = re.compile(
    r"\b(?:per cent|percent|percentage|share|rate|ratio|median|mean|average|"
    r"standard deviation|percentile|confidence interval|sample|baseline|threshold|"
    r"trung vị|trung bình|tỉ lệ|tỷ lệ|phần trăm|độ lệch|phân vị|khoảng tin cậy|"
    r"mẫu|ngưỡng|trung bình cộng|số liệu|kết quả đo)\b",
    re.IGNORECASE,
)

# Words that make a clause a *claim about quantity or mechanism* rather than filler.
# Cited together with a measurement reference, they distinguish "reasons over the data"
# from "says something generically true".
_QUANT_CLAIM_RE = re.compile(
    r"\b(?:increased|decreased|fell|rose|higher|lower|more|less|fewer|greater|smaller|"
    r"double|doubled|triple|half|third|quarter|quarter of|majority|minority|"
    r"concentrated|concentrates|persisted|held|survived|held constant|controlled|"
    r"tăng|giảm|cao hơn|thấp hơn|nhiều hơn|ít hơn|lớn hơn|nhỏ hơn|gấp đôi|gấp ba|"
    r"cao nhất|thấp nhất|lớn nhất|nhỏ nhất|"
    r"một nửa|một phần ba|phần tư|chiếm|tập trung|không đổi|giữ nguyên|kiểm soát|"
    r"kéo lên|làm tăng|làm giảm)\b",
    re.IGNORECASE,
)
_CITATION_TOKEN_RE = re.compile(
    r"\([A-ZÀ-Ỹ][A-Za-zÀ-Ỹ'’\-]+(?:\s+(?:et al\.?|&\s+[A-ZÀ-Ỹ][A-Za-zÀ-Ỹ'’\-]+))?,"
    r"\s*\d{4}[a-z]?\)|\[\d+(?:[-,–]\s*\d+)*\]"
)


def read_document_text(path: Path) -> str:
    """Read UTF-8 text from .md, .txt, or .docx files cleanly."""
    if not path.exists() or not path.is_file():
        raise ValueError(f"File not found: {path}")
    suffix = path.suffix.lower()
    if suffix in {".md", ".markdown", ".txt"}:
        return path.read_text(encoding="utf-8")
    if suffix == ".docx":
        try:
            with zipfile.ZipFile(path, "r") as zf:
                xml_bytes = zf.read("word/document.xml")
        except (zipfile.BadZipFile, KeyError, OSError) as exc:
            raise ValueError(f"Cannot read .docx archive '{path.name}': {exc}") from exc
        try:
            root = ET.fromstring(xml_bytes)
        except ET.ParseError as exc:
            raise ValueError(f"Malformed XML inside .docx '{path.name}': {exc}") from exc
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        body = root.find("w:body", ns)
        container = body if body is not None else root
        paragraphs: list[str] = []
        # Skip <w:tbl> cells so data tables do not skew prose burstiness metrics.
        for child in container:
            if child.tag.endswith("}tbl"):
                continue
            for para in [child] if child.tag.endswith("}p") else child.findall(".//w:p", ns):
                p_style_el = para.find("./w:pPr/w:pStyle", ns)
                p_style = (
                    p_style_el.attrib.get(f"{{{ns['w']}}}val", "")
                    if p_style_el is not None
                    else ""
                )
                style_lower = p_style.lower()
                if style_lower.startswith("toc"):
                    continue
                runs = [node.text for node in para.findall(".//w:t", ns) if node.text]
                joined = "".join(runs).strip()
                if not joined:
                    continue
                if style_lower.startswith("heading") or style_lower in {"title", "subtitle"}:
                    paragraphs.append(f"# {joined}")
                else:
                    paragraphs.append(joined)
        return "\n\n".join(paragraphs)
    raise ValueError(f"Unsupported file extension '{suffix}'. Expected .md, .txt, or .docx.")


def normalize_unicode(text: str) -> tuple[str, bool]:
    """Return NFC text plus a flag that says whether the input was decomposed."""
    if unicodedata.is_normalized("NFC", text):
        return text, False
    return unicodedata.normalize("NFC", text), True


def extract_qualifying_prose(text: str) -> tuple[str, dict[str, int]]:
    """Strip frontmatter, code blocks, headings, lists, tables, blockquotes, and references."""
    excluded = {
        "code_lines": 0,
        "list_lines": 0,
        "table_lines": 0,
        "blockquote_lines": 0,
        "references_lines": 0,
    }
    cleaned = re.sub(r"\A\ufeff", "", text)
    # YAML frontmatter, including documents closed with an explicit `...` line.
    cleaned = re.sub(
        r"\A---\r?\n.*?\r?\n(?:---|\.\.\.)\s*(?:\r?\n|\Z)", "", cleaned, flags=re.DOTALL
    )

    # Find the references header outside fenced code by blanking fences first; a run of
    # prose that merely mentions "references" must not truncate the document.
    fence_blanked = re.sub(
        r"```.*?```", lambda m: "\n" * m.group(0).count("\n"), cleaned, flags=re.DOTALL
    )
    ref_matches = list(_REF_HEADER_RE.finditer(fence_blanked))
    if ref_matches:
        ref_match = ref_matches[-1]
        tail = cleaned[ref_match.start():]
        excluded["references_lines"] = len([ln for ln in tail.splitlines() if ln.strip()])
        cleaned = cleaned[: ref_match.start()]

    kept_lines: list[str] = []
    in_code = False
    for raw_line in cleaned.splitlines():
        stripped = raw_line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            excluded["code_lines"] += 1
            continue
        if in_code:
            excluded["code_lines"] += 1
            continue
        if not stripped:
            kept_lines.append("")
            continue
        if stripped.startswith("#") or re.fullmatch(r"[-*_]{3,}", stripped):
            continue
        if stripped.startswith("|") and "|" in stripped[1:]:
            excluded["table_lines"] += 1
            continue
        if re.match(r"^(?:[-*+]\s+|\d+[.)]\s+)", stripped):
            excluded["list_lines"] += 1
            continue
        if stripped.startswith(">"):
            excluded["blockquote_lines"] += 1
            continue
        kept_lines.append(stripped)

    prose = re.sub(r"\n{3,}", "\n\n", "\n".join(kept_lines)).strip()
    return prose, excluded


def split_sentences(prose: str) -> list[str]:
    """Split prose into sentences per paragraph while preserving abbreviations and decimals."""
    if not prose.strip():
        return []
    blocks = [b.strip() for b in re.split(r"\n\s*\n", prose) if b.strip()]
    sentences: list[str] = []
    for block in blocks:
        masked = _ABBREV_RE.sub(lambda m: m.group(0).replace(".", DOT_PLACEHOLDER), block)
        masked = _DECIMAL_RE.sub(DOT_PLACEHOLDER, masked)
        masked = re.sub(r"\s+", " ", masked).strip()
        raw_parts = re.findall(r".+?(?:[.!?。！？]+[\"'”’\)\]]*(?=\s|$)|$)", masked)
        sentences.extend(
            part.replace(DOT_PLACEHOLDER, ".").strip()
            for part in raw_parts
            if part.strip()
        )
    return sentences


def _tokenize_words(text: str, lang: str = "en") -> list[str]:
    """Tokenise into words, joining known Vietnamese multi-syllable units when lang == 'vi'."""
    raw = _WORD_RE.findall(text)
    if lang != "vi" or not raw:
        return raw
    merged: list[str] = []
    i = 0
    lower = [unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode() or t.lower()
             for t in raw]
    while i < len(raw):
        matched = 1
        # Longest-match first: "trí tuệ nhân tạo" is one unit, not "trí tuệ" + leftovers.
        for span in (4, 3, 2):
            if i + span > len(raw):
                continue
            folded = " ".join(lower[i: i + span])
            accented = " ".join(t.lower() for t in raw[i: i + span])
            if folded in _VI_MULTISYLLABLE_FOLDED or accented in _VI_MULTISYLLABLE:
                matched = span
                break
        if matched > 1:
            merged.append(" ".join(raw[i: i + matched]))
            i += matched
        else:
            merged.append(raw[i])
            i += 1
    return merged


def _fold(text: str) -> str:
    """Strip Vietnamese diacritics so accented and accented-stripped forms compare equal."""
    return unicodedata.normalize("NFD", text.lower()).encode("ascii", "ignore").decode() or text.lower()


_VI_MULTISYLLABLE_FOLDED = frozenset(
    f for f in (_fold(w) for w in _VI_MULTISYLLABLE) if f
)


def _compute_mtld(words: list[str], threshold: float = 0.72) -> float:
    """Compute bi-directional Measure of Textual Lexical Diversity (MTLD).

    MTLD is unreliable below ~100 tokens: the first segment absorbs almost the whole
    text and the measure collapses onto the token count. Returning the token count for
    short inputs is worse than useless — it reads as perfect diversity — so `None`
    reports "not measurable" to the caller instead.
    """
    if len(words) < _MTLD_MIN_TOKENS:
        return None

    def _one_pass(seq: list[str]) -> float:
        factors = 0.0
        types: set[str] = set()
        segment_len = 0
        for word in seq:
            segment_len += 1
            types.add(word.lower())
            if segment_len and len(types) / segment_len <= threshold:
                factors += 1.0
                types = set()
                segment_len = 0
        if segment_len:
            ttr = len(types) / segment_len
            factors += (1.0 - ttr) / max(1e-9, 1.0 - threshold)
        return float(len(seq)) if factors <= 1e-9 else len(seq) / factors

    forward = _one_pass(words)
    backward = _one_pass(list(reversed(words)))
    return round((forward + backward) / 2, 2)


def _compute_zipf_slope(words: list[str]) -> float:
    """Least-squares slope of log(rank) vs log(frequency); steeper tails read as flatter prose."""
    if len(words) < 20:
        return 0.0
    counts = Counter(w.lower() for w in words)
    freqs = sorted(counts.values(), reverse=True)
    xs = [math.log(r) for r in range(1, len(freqs) + 1)]
    ys = [math.log(f) for f in freqs]
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    denom = sum((x - mx) ** 2 for x in xs)
    if denom == 0:
        return 0.0
    return round(sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom, 3)


def _find_uniform_runs(lengths: list[int], min_run: int = 4, max_span: int = 5) -> list[dict[str, int]]:
    """Find contiguous runs of >= min_run sentences whose lengths stay within max_span words."""
    runs: list[dict[str, int]] = []
    idx = 0
    while idx <= len(lengths) - min_run:
        window = lengths[idx: idx + min_run]
        if max(window) - min(window) <= max_span:
            end = idx + min_run
            while end < len(lengths):
                candidate = lengths[idx: end + 1]
                if max(candidate) - min(candidate) <= max_span:
                    end += 1
                else:
                    break
            runs.append(
                {
                    "start_sentence": idx + 1,
                    "end_sentence": end,
                    "count": end - idx,
                    "min_words": min(lengths[idx:end]),
                    "max_words": max(lengths[idx:end]),
                }
            )
            idx = end
        else:
            idx += 1
    return runs


def _find_repeated_openers(sentences: list[str], min_run: int = 3) -> list[dict[str, object]]:
    """Pattern §7: runs of 3+ sentences opening with the same content word.

    A sentence-initial article, determiner, or preposition is skipped so that
    "The system ...", "The method ...", "The result ..." count as the same opener.
    """
    _SKIP_OPENERS = {
        "the", "a", "an", "this", "that", "these", "those", "in", "on", "at", "for", "with",
        "by", "from", "of", "to", "as", "it", "its", "we", "our", "they", "their", "he",
        "she", "there", "and", "but", "however",
    }
    openers: list[str | None] = []
    for sent in sentences:
        toks = [t.lower() for t in _WORD_RE.findall(sent)]
        head = next((t for t in toks if t not in _SKIP_OPENERS), None)
        openers.append(head)

    runs: list[dict[str, object]] = []
    i = 0
    while i < len(openers):
        head = openers[i]
        if head is None:
            i += 1
            continue
        j = i
        while j < len(openers) and openers[j] == head:
            j += 1
        if j - i >= min_run:
            runs.append({"opener": head, "start_sentence": i + 1, "count": j - i})
        i = j
    return runs


def detect_language(prose: str) -> str:
    """Infer 'vi' vs 'en' from diacritics plus Vietnamese-only vocabulary.

    Diacritic density alone fails on unaccented Vietnamese, which is a very common way
    to type a draft. Function words carry the decision when the accent signal is weak.
    """
    if not prose:
        return "en"
    vi_chars = len(
        re.findall(
            r"[ăâđêôơưĂÂĐÊÔƠƯàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]",
            prose,
        )
    )
    density = vi_chars / max(1, len(prose))
    if density >= 0.02:
        return "vi"
    words = [w.lower() for w in _WORD_RE.findall(prose)]
    if not words:
        return "en"
    # Accent-stripped Vietnamese is a distinct token space; compare against both an
    # accented and an unaccented stopword set.
    vi_stop = {
        "và", "của", "là", "các", "có", "được", "trong", "cho", "với", "này", "những",
        "một", "không", "để", "khi", "từ", "đến", "theo", "như", "đã", "sẽ", "bị", "về",
        "tại", "trên", "ra", "vào", "cũng", "nhưng", "hoặc", "nếu", "thì", "rằng", "do",
        "sau", "trước", "giữa", "qua", "lại", "còn", "rất", "nhiều", "ít", "hơn",
    }
    vi_stop |= {_fold(w) for w in list(vi_stop)}
    vi_stop -= {""}
    window = words[:400]
    stop_hits = sum(1 for w in window if w in vi_stop)
    return "vi" if stop_hits / max(1, len(window)) >= 0.12 else "en"


def scan_ai_tells(
    prose: str,
    lang: str = "auto",
    *,
    mask_quotes: bool = True,
) -> list[dict[str, object]]:
    """Scan sentences for EN and VI AI-writing pattern signatures, deduplicated."""
    resolved_lang = detect_language(prose) if lang == "auto" else lang
    source = (
        "\n\n".join(_mask_for_tells(p) for p in _split_paragraphs(prose))
        if mask_quotes
        else prose
    )
    sentences = split_sentences(source)
    hits: list[dict[str, object]] = []
    for idx, sent in enumerate(sentences, start=1):
        per_sentence: dict[str, dict[str, object]] = {}
        for pattern_id, category, scope, regex in _TELL_RULES:
            if scope != "all" and resolved_lang != scope:
                continue
            active_rx = _DASH_RE_VI if (pattern_id == "8" and resolved_lang == "vi") else regex
            matches = [m.group(0) for m in active_rx.finditer(sent)]
            if not matches:
                continue
            family = _TELL_FAMILIES.get(pattern_id, f"rule-{pattern_id}")
            existing = per_sentence.get(family)
            if existing is not None:
                # Same tell expressed twice in one sentence: merge, do not double-count.
                existing["matches"] = list(existing["matches"]) + matches
                existing["pattern_ids"] = list(existing["pattern_ids"]) + [pattern_id]
                continue
            per_sentence[family] = {
                "family": family,
                "pattern_ids": [pattern_id],
                "pattern_id": pattern_id,
                "category": category,
                "sentence_index": idx,
                "matches": matches,
                "match": matches[0],
                "excerpt": sent[:120] + ("..." if len(sent) > 120 else ""),
            }
        hits.extend(per_sentence.values())
    return hits


def scan_hygiene_issues(text: str) -> list[dict[str, object]]:
    """Detect formatting typos (stuck dots/colons, unbalanced parens) outside code and URLs."""
    masked = re.sub(
        r"```.*?```|`[^`\n]+`|https?://[^\s)\]>]+|www\.[^\s)\]>]+|\S+@\S+",
        lambda m: "\n" * m.group(0).count("\n") or " ",
        text,
        flags=re.DOTALL,
    )
    issues: list[dict[str, object]] = []
    for line_no, raw_line in enumerate(masked.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        for match in re.finditer(r"[a-zà-ỹ]\.(?:\d+\.|[A-ZÀ-Ỹ])", line):
            if line[max(0, match.start() - 1): match.end()] == "Ph.D":
                continue
            issues.append(
                {
                    "issue": "missing_space_after_dot",
                    "line": line_no,
                    "match": match.group(0),
                    "excerpt": line[:120],
                }
            )
        for match in re.finditer(r"[A-Za-zÀ-ỹ0-9]:[A-ZÀ-Ỹ]", line):
            issues.append(
                {
                    "issue": "missing_space_after_colon",
                    "line": line_no,
                    "match": match.group(0),
                    "excerpt": line[:120],
                }
            )
        paren_check = re.sub(r"^\s*(?:\d+|[a-zA-Z])\)\s*", "", line)
        if paren_check.count("(") != paren_check.count(")"):
            issues.append(
                {
                    "issue": "unbalanced_parens",
                    "line": line_no,
                    "match": f"({paren_check.count('(')} vs ){paren_check.count(')')}",
                    "excerpt": line[:120],
                }
            )
    return issues


def _punctuation_entropy(prose: str) -> float:
    """Compute Shannon entropy in bits across prose punctuation marks."""
    counts = Counter(ch for ch in prose if ch in ".,!?;:…—-")
    total = sum(counts.values())
    if total == 0:
        return 0.0
    val = round(-sum((c / total) * math.log2(c / total) for c in counts.values()), 3)
    return 0.0 if val == 0 else val


# Protected spans are excluded before tell-matching: a quotation reproduces someone
# else's punctuation, and the lock must win over the detector, not the other way round.
_PROTECTED_ZONES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("yaml_frontmatter", re.compile(r"\A\ufeff?---\r?\n.*?\r?\n(?:---|\.\.\.)", re.DOTALL)),
    ("code_blocks", re.compile(r"```.*?```", re.DOTALL)),
    ("inline_code", re.compile(r"`[^`\n]+`")),
    ("urls", re.compile(r"https?://[^\s)\]>]+")),
    ("numbers_dates", re.compile(r"\d+(?:[.,]\d+)*")),
)


def _mask_for_tells(sent: str) -> str:
    """Blank quotations and URLs so protected spans cannot raise AI tells."""
    masked = re.sub(r"\"[^\"]{2,}\"|“[^”]{2,}”|«[^»]{2,}»", " ", sent)
    masked = re.sub(r"https?://[^\s)\]>]+", " ", masked)
    return masked


def verify_preserved_zones(before: str, after: str) -> list[dict[str, object]]:
    """Compare protected spans (frontmatter, code, URLs, numbers) between two versions."""
    before_n, _ = normalize_unicode(before)
    after_n, _ = normalize_unicode(after)
    errors: list[dict[str, object]] = []
    for zone, rx in _PROTECTED_ZONES:
        cb = Counter(m.group(0) for m in rx.finditer(before_n))
        ca = Counter(m.group(0) for m in rx.finditer(after_n))
        if cb != ca:
            errors.append(
                {
                    "zone": zone,
                    "lost": sorted((cb - ca).elements())[:10],
                    "added": sorted((ca - cb).elements())[:10],
                }
            )
    return errors


_AUTHOR_YEAR_RE = re.compile(
    r"\(([A-ZÀ-Ỹ][A-Za-zÀ-Ỹà-ỹ'’\-]+(?:\s+(?:et al\.|&\s+[A-ZÀ-Ỹ][A-Za-zÀ-Ỹà-ỹ'’\-]+))?,"
    r"\s*\d{4}[a-z]?(?:,\s*pp?\.\s*[\d\-–]+)?)\)"
)
# Narrative APA form: "Tran and Le (2024) report ..." / "Tran et al. (2024)".
# Vietnamese joins authors with "và", which previously fell through to matching only the
# second surname and reporting the first as an uncited reference.
_NARRATIVE_CITATION_RE = re.compile(
    r"\b([A-ZÀ-Ỹ][A-Za-zÀ-Ỹà-ỹ'’\-]+)"
    r"(?:\s+(?:và|and|&)\s+([A-ZÀ-Ỹ][A-Za-zÀ-Ỹà-ỹ'’\-]+)|\s+et\s+al\.?)?"
    r"\s+\((\d{4})[a-z]?\)"
)


def audit_citations(text: str) -> dict[str, list[str]]:
    """Cross-check in-text numeric and author-year citations against the reference list."""
    ref_matches = list(_REF_HEADER_RE.finditer(text))
    ref_match = ref_matches[-1] if ref_matches else None
    if not ref_match:
        return {"missing_in_references": [], "uncited_references": []}

    body = text[: ref_match.start()]
    refs_lines = [ln.strip() for ln in text[ref_match.end():].splitlines() if ln.strip()]

    cited_nums: set[int] = set()
    for group in re.findall(r"\[(\d+(?:\s*[-–,]\s*\d+)*)\]", body):
        for token in re.split(r"\s*,\s*", group):
            if "-" in token or "–" in token:
                lo, hi = re.split(r"\s*[-–]\s*", token, maxsplit=1)
                if int(lo) <= int(hi) and int(hi) - int(lo) <= 100:
                    cited_nums.update(range(int(lo), int(hi) + 1))
            elif token.isdigit():
                cited_nums.add(int(token))

    ref_nums = {int(m.group(1)) for ln in refs_lines if (m := re.match(r"^\[(\d+)\]", ln))}
    missing = [f"[{n}]" for n in sorted(cited_nums - ref_nums)]
    uncited = [f"[{n}]" for n in sorted(ref_nums - cited_nums)]

    cited_author_years: set[tuple[str, str]] = set()
    refs_lower = [ln.lower() for ln in refs_lines]
    for raw_cit in _AUTHOR_YEAR_RE.findall(body):
        surname_m = re.match(r"([A-ZÀ-Ỹ][A-Za-zÀ-Ỹà-ỹ'’\-]+)", raw_cit)
        year_m = re.search(r"\b(\d{4})\b", raw_cit)
        if not surname_m or not year_m:
            continue
        for surname in re.findall(r"[A-ZÀ-Ỹ][A-Za-zÀ-Ỹà-ỹ'’\-]+", raw_cit.split(",")[0]):
            if surname.lower() in {"et", "al", "pp", "p"}:
                continue
            key = (surname.lower(), year_m.group(1))
            cited_author_years.add(key)
            if not any(key[0] in ln and key[1] in ln for ln in refs_lower):
                missing.append(f"{surname} ({year_m.group(1)})")
    for m in _NARRATIVE_CITATION_RE.finditer(body):
        first, second, year = m.group(1), m.group(2), m.group(3)
        for surname in [first, second]:
            if not surname:
                continue
            key = (surname.lower(), year)
            cited_author_years.add(key)
            if not any(key[0] in ln and key[1] in ln for ln in refs_lower):
                missing.append(f"{surname} ({year})")

    for ln in refs_lines:
        if re.match(r"^\[\d+\]", ln):
            continue
        surname_m = re.match(r"([A-ZÀ-Ỹ][A-Za-zÀ-Ỹà-ỹ'’\-]+)", ln)
        year_m = re.search(r"\((\d{4})[a-z]?\)", ln)
        if surname_m and year_m:
            pair = (surname_m.group(1).lower(), year_m.group(1))
            if pair not in cited_author_years:
                uncited.append(f"{surname_m.group(1)} ({year_m.group(1)})")

    return {
        "missing_in_references": sorted(set(missing)),
        "uncited_references": sorted(set(uncited)),
    }


def _split_paragraphs(prose: str) -> list[str]:
    """Split prose on blank lines, falling back to single newlines when none exist."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", prose) if p.strip()]
    if len(paragraphs) <= 1 and "\n" in prose:
        paragraphs = [p.strip() for p in prose.splitlines() if p.strip()]
    return paragraphs


def _paragraph_evidence(paragraphs: list[str], lang: str) -> list[dict[str, object]]:
    """Per-paragraph count of the tokens a generic model has no reason to emit.

    Turnitin scores paragraphs, and specificity is the axis that separates an author
    from a generator. Counting *tokens* alone was fakeable: appending "Data was
    collected in Da Nang." to each paragraph drove the band to zero with the prose
    untouched. Three things close that hole:

    1. **Distinctness.** Within a paragraph, repeating the same number or name many
       times counts as one distinct token, not padding.
    2. **Density floor.** Probes showed two capitalised tokens can carry ~130 words, so
       a low token-per-word ratio cannot be anchored, however many names are present.
    3. **Boilerplate penalty.** A paragraph whose non-numeric content repeats almost
       verbatim with another paragraph carries no new information.
    """
    seen_lines: list[list[str]] = []
    rows: list[dict[str, object]] = []

    for i, para in enumerate(paragraphs, start=1):
        words = _tokenize_words(para, lang)
        if not words:
            continue

        numbers_all = _NUMERIC_TOKEN_RE.findall(para)
        # Distinctness is judged WITHIN the paragraph: restating a figure once here is
        # fine (a findings paragraph legitimately re-quotes the median), but a figure
        # repeated many times inside one paragraph is padding, not evidence.
        numbers = len(set(numbers_all))

        citations = len(_CITATION_TOKEN_RE.findall(para))

        caps_all = []
        for sent in split_sentences(para):
            for tok in _WORD_RE.findall(sent)[1:]:
                if tok[:1].isupper() and not tok.isupper():
                    caps_all.append(tok.lower())
        caps = len(set(caps_all))

        reasoning_rx = _REASONING_CONNECTIVE_VI_RE if lang == "vi" else _REASONING_CONNECTIVE_RE
        connective = len(reasoning_rx.findall(para))
        measurements = len(_MEASURE_REFERENCE_RE.findall(para))
        quant_claims = len(_QUANT_CLAIM_RE.findall(para))

        # Boilerplate: near-identical non-numeric content to an earlier paragraph.
        stripped = [
            w.lower()
            for w in _WORD_RE.findall(_NUMERIC_TOKEN_RE.sub(" ", para))
        ]
        boilerplate = False
        for prev in seen_lines:
            if not prev or not stripped:
                continue
            overlap = len(set(stripped) & set(prev)) / max(1, len(set(stripped)))
            if overlap >= 0.85 and abs(len(prev) - len(stripped)) <= max(3, len(prev) * 0.1):
                boilerplate = True
                break
        seen_lines.append(stripped)

        specific = numbers + citations + caps
        density = specific * 100 / max(1, len(words))
        # Anchored if any of three things holds:
        #  1. it carries enough distinct specifics per word (numbers/names/citations
        #     counted once per paragraph — repetition within the paragraph cannot buy this);
        #  2. it makes an interpretive claim about a measurement (references a measured
        #     quantity AND asserts direction or magnitude);
        #  3. it states a concrete figure and says something quantitative about it.
        # The junk probe — buzzword paragraphs plus one repeated place name each — fails
        # all three: the name is not distinct, and no measurement is referenced.
        mentions_figure = len(numbers_all) > 0
        # A figure restated to fill space is not evidence: require that the paragraph is
        # not almost entirely repetition of one or two clauses.
        distinct_clauses = len({s.lower().strip() for s in split_sentences(para)})
        repetitive = len(split_sentences(para)) >= 3 and distinct_clauses <= 2
        interpretive = (
            (measurements >= 1 and quant_claims >= 1)
            or (mentions_figure and quant_claims >= 1)
        )
        anchored = (
            not boilerplate
            and not repetitive
            and (density >= 1.5 or interpretive)
        )
        # Literature catalog dump: a long literature-review paragraph packed with citations/years
        # and model specs but little or no authorial reasoning/evaluation connecting them.
        lit_refs = len(_LIT_REF_RE.findall(para))
        catalog_dump = (
            len(words) >= 100
            and lit_refs >= 2
            and specific >= 12
            and density >= 8.0
            and (connective == 0 or (specific / connective) >= 12.0)
        )
        bilingual_glosses = _count_vi_bilingual_glosses(para) if lang == "vi" else 0
        gloss_overload = lang == "vi" and bilingual_glosses >= 4
        rows.append(
            {
                "paragraph": i,
                "words": len(words),
                "numbers": numbers,
                "citations": citations,
                "proper_nouns": caps,
                "distinct_specifies": specific,
                "reasoning_connectives": connective,
                "measurement_refs": measurements,
                "quant_claims": quant_claims,
                "boilerplate": boilerplate,
                "catalog_dump": catalog_dump,
                "bilingual_glosses": bilingual_glosses,
                "gloss_overload": gloss_overload,
                "evidence_per_100w": round(density, 2),
                "starved": not anchored,
            }
        )
    return rows


def _compute_core_metrics(prose: str, lang: str) -> dict[str, object]:
    paragraphs = _split_paragraphs(prose)
    sentences = split_sentences(prose)
    sent_tokens = [_tokenize_words(s, lang) for s in sentences]
    raw_sent_lengths = [len(t) for t in sent_tokens]
    sent_lengths = [n for n in raw_sent_lengths if n > 0]
    all_words = _tokenize_words(prose, lang)
    qualifying_words = len(all_words)

    mean_len = round(statistics.mean(sent_lengths), 2) if sent_lengths else 0.0
    sd_len = round(statistics.pstdev(sent_lengths), 2) if len(sent_lengths) > 1 else 0.0
    burstiness_cv = round(sd_len / mean_len, 3) if mean_len > 0 else 0.0

    para_lengths = [n for p in paragraphs if (n := len(_tokenize_words(p, lang))) > 0]
    para_mean = statistics.mean(para_lengths) if para_lengths else 0.0
    para_sd = statistics.pstdev(para_lengths) if len(para_lengths) > 1 else 0.0
    paragraph_cv = round(para_sd / para_mean, 3) if para_mean > 0 else 0.0

    starters = [t[0].lower() for t in sent_tokens if t]
    starter_diversity = round(len(set(starters)) / len(starters), 3) if starters else 0.0
    connector_count = sum(
        1 for s in sentences if _EN_CONNECTOR_RE.match(s) or _VI_CONNECTOR_RE.match(s)
    )
    dash_rx = _DASH_RE_VI if lang == "vi" else _DASH_RE
    dash_count = len(dash_rx.findall(prose))
    contraction_count = len(_CONTRACTION_RE.findall(prose))

    clause_rx = _CLAUSE_SUBORDINATORS_VI if lang == "vi" else _CLAUSE_SUBORDINATORS_EN
    clauses = 0
    clause_sentences = 0
    for s in sentences:
        clauses += 1 + len(clause_rx.findall(s))
        clause_sentences += 1
    mean_clause_depth = round(clauses / clause_sentences, 2) if clause_sentences else 0.0

    if lang == "vi":
        nominalisation_per_100w: float | None = None
    else:
        nominalisations = len(
            re.findall(r"\b\w{4,}(?:tion|sion|ment|ness|ity|ance|ence)\b", prose, re.IGNORECASE)
        )
        nominalisation_per_100w = round(nominalisations * 100 / max(1, qualifying_words), 2)

    return {
        "language": lang,
        "qualifying_words": qualifying_words,
        "sentence_count": len(sent_lengths),
        "paragraph_count": len(para_lengths),
        "mean_sentence_len": mean_len,
        "sentence_len_sd": sd_len,
        "burstiness_cv": burstiness_cv,
        "paragraph_cv": paragraph_cv,
        "starter_diversity": starter_diversity,
        "academic_connector_starts": connector_count,
        "mtld_lexical_diversity": _compute_mtld(all_words),
        "zipf_slope": _compute_zipf_slope(all_words),
        "punct_entropy_bits": _punctuation_entropy(prose),
        "em_dash_per_100w": round(dash_count * 100 / max(1, qualifying_words), 2),
        "contractions_per_100w": round(contraction_count * 100 / max(1, qualifying_words), 2),
        "mean_clause_depth": mean_clause_depth,
        "nominalisation_per_100w": nominalisation_per_100w,
        "uniform_runs": _find_uniform_runs(sent_lengths),
        "repeated_openers": _find_repeated_openers(sentences),
        "overloaded_sentences": _find_overloaded_sentences(sentences, lang, raw_sent_lengths),
    }


def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
    common = set(a) & set(b)
    if not common:
        return 0.0
    num = sum(a[w] * b[w] for w in common)
    da = math.sqrt(sum(v * v for v in a.values()))
    db = math.sqrt(sum(v * v for v in b.values()))
    return round(num / (da * db), 4) if da and db else 0.0


def compare_voice(
    draft_metrics: dict[str, object],
    sample_text: str,
    draft_fn_probs: dict[str, float] | None = None,
) -> dict[str, float]:
    """Compare draft stylometry metrics against an author-supplied writing sample."""
    sample_text, _ = normalize_unicode(sample_text)
    sample_prose, _ = extract_qualifying_prose(sample_text)
    sample_lang = detect_language(sample_prose)
    sample_metrics = _compute_core_metrics(sample_prose, sample_lang)

    sample_words = _tokenize_words(sample_prose, sample_lang)
    sample_fn_probs, _, _ = _function_word_profile(sample_words)
    return {
        "mean_len_delta": round(
            float(draft_metrics["mean_sentence_len"]) - float(sample_metrics["mean_sentence_len"]),
            2,
        ),
        "cv_delta": round(
            float(draft_metrics["burstiness_cv"]) - float(sample_metrics["burstiness_cv"]),
            3,
        ),
        "dash_rate_delta": round(
            float(draft_metrics["em_dash_per_100w"]) - float(sample_metrics["em_dash_per_100w"]),
            2,
        ),
        "contraction_rate_delta": round(
            float(draft_metrics["contractions_per_100w"])
            - float(sample_metrics["contractions_per_100w"]),
            2,
        ),
        "clause_depth_delta": round(
            float(draft_metrics["mean_clause_depth"])
            - float(sample_metrics["mean_clause_depth"]),
            2,
        ),
        "function_word_cosine": _cosine(draft_fn_probs or {}, sample_fn_probs),
    }


_FUNCTION_WORDS = (
    "the", "of", "and", "a", "to", "in", "is", "was", "that", "for", "it", "as", "with",
    "be", "on", "by", "not", "this", "are", "or", "from", "at", "which", "but", "have",
    "an", "they", "you", "were", "there", "their", "been", "has", "more", "when", "will",
    "would", "could", "should", "may", "can", "than", "then", "so", "if", "into", "about",
    "à", "của", "và", "là", "các", "có", "được",
    "trong", "cho", "với", "này", "những", "một", "không", "để", "khi", "từ", "đến",
    "theo", "như", "đã", "sẽ", "bị", "về", "tại", "trên", "cũng", "nhưng", "hoặc",
    "nếu", "thì", "rằng", "do", "sau", "trước", "giữa", "qua", "còn", "rất", "nhiều",
    "hơn", "vào", "ra",
)


def _function_word_profile(words: list[str]) -> tuple[dict[str, float], float, float]:
    """Return the function-word share, its information entropy, and the type share."""
    if not words:
        return {}, 0.0, 0.0
    counts = Counter(w.lower() for w in words)
    total = len(words)
    probs = {w: counts[w] / total for w in _FUNCTION_WORDS if counts[w]}
    if not probs:
        return {}, 0.0, 0.0
    entropy = round(-sum(p * math.log2(p) for p in probs.values()), 3)
    return probs, round(sum(probs.values()), 4), entropy


def _score_bands(
    metrics: dict[str, object],
    tell_rate_per_300w: float,
    esl_rate_per_300w: float,
    starved_paragraphs: int,
    paragraph_count: int,
    catalog_dumps: int = 0,
) -> dict[str, object]:
    """Replace the single 0-100 number with three independent, length-normalised bands.

    A single `risk_score` saturated at 100 on the repo's own fixture, so every improvement
    became invisible. Each band reports its own evidence instead of one opaque total.
    """
    def _band(points: float) -> str:
        if points >= 45:
            return "HIGH"
        if points >= 20:
            return "MODERATE"
        return "LOW"

    cv = float(metrics["burstiness_cv"])
    rhythm = min(40, round(max(0.0, 0.45 - cv) * 140))

    # Run and opener counts were scored as absolute counts, which penalised length:
    # a 680-word draft scored 0 and the same draft at 1,360 words scored 10 purely
    # because it had more sentences. Express both as a RATE per 100 sentences so a
    # document is not judged harder merely for being longer.
    n_sentences = max(1, int(metrics["sentence_count"]))
    uniform_rate = len(metrics["uniform_runs"]) * 100 / n_sentences
    opener_rate = len(metrics["repeated_openers"]) * 100 / n_sentences
    rhythm += min(24, round(uniform_rate * 4.8))
    rhythm += min(24, round(opener_rate * 4.8))
    if float(metrics["starter_diversity"]) < 0.65 and n_sentences >= 6:
        rhythm += 10
    connector_starts = int(metrics["academic_connector_starts"])
    connector_rate = connector_starts * 100 / n_sentences
    if connector_starts >= 3 and connector_rate >= 12.0:
        rhythm += 12
    if int(metrics["paragraph_count"]) >= 3 and float(metrics["paragraph_cv"]) < 0.18:
        rhythm += 10
    rhythm = min(100, rhythm)

    lexicon = min(100, round(tell_rate_per_300w * 12))

    esl = min(100, round(esl_rate_per_300w * 20))

    evidence = 0
    if paragraph_count:
        # One weak paragraph in a short essay is a stylistic choice; a high share of
        # starved or catalog-dump paragraphs is the actual document-level risk shape.
        weak_paragraphs = min(paragraph_count, starved_paragraphs + catalog_dumps)
        evidence = min(100, round(weak_paragraphs * 100 / paragraph_count))
        if paragraph_count < 8:
            evidence = round(evidence * 0.5)

    # Overall band is the worst axis: a passage can be rhythmically human and still be
    # evidence-starved or template-saturated, which are the failure modes that actually
    # survive paraphrase. `esl_template` MUST be in this tuple — it is the highest-variance
    # channel for a non-native author, and omitting it let an essay read LOW while the
    # channel that most predicts its risk sat at HIGH.
    _axes = (_band(rhythm), _band(lexicon), _band(esl), _band(evidence))
    overall = "HIGH" if "HIGH" in _axes else ("MODERATE" if "MODERATE" in _axes else "LOW")
    return {
        "rhythm": {"points": rhythm, "level": _band(rhythm)},
        "lexicon": {"points": lexicon, "level": _band(lexicon), "per_300w": round(tell_rate_per_300w, 2)},
        "esl_template": {"points": esl, "level": _band(esl), "per_300w": round(esl_rate_per_300w, 2)},
        "evidence": {
            "points": evidence,
            "level": _band(evidence),
            "starved_paragraphs": starved_paragraphs,
            "catalog_dumps": catalog_dumps,
        },
        "overall": overall,
    }


def _paragraph_risks(
    paragraphs: list[str],
    evidence_rows: list[dict[str, object]],
    resolved_lang: str,
) -> list[dict[str, object]]:
    """Score each paragraph (0-100) for local AI-risk triage."""
    esl_rx = _ESL_TEMPLATES_VI if resolved_lang == "vi" else _ESL_TEMPLATES_EN
    risks: list[dict[str, object]] = []
    for ev in evidence_rows:
        idx = int(ev["paragraph"])
        para = paragraphs[idx - 1]
        words = int(ev["words"])
        starved = bool(ev["starved"])
        para_tells = scan_ai_tells(para, lang=resolved_lang)
        tells = len(para_tells)
        masked_para = _mask_for_tells(para)
        templates = len(esl_rx.findall(masked_para))
        non_template_tells = sum(
            1 for t in para_tells if not esl_rx.search(str(t.get("match", "")))
        )
        sent_lengths = [
            n for s in split_sentences(para) if (n := len(_tokenize_words(s, resolved_lang))) > 0
        ]
        sent_count = len(sent_lengths)
        if sent_count >= 2:
            mean_l = statistics.mean(sent_lengths)
            sent_cv = round(statistics.pstdev(sent_lengths) / mean_l, 3) if mean_l > 0 else 0.0
        else:
            sent_cv = 0.0

        points = 0
        catalog_dump = bool(ev.get("catalog_dump", False))
        if starved and words >= 45:
            points += 35
        if catalog_dump:
            points += 20
        if templates >= 1:
            points += 20 * min(2, templates)
        if non_template_tells >= 1:
            points += 15 * min(2, non_template_tells)
        if sent_count >= 3 and sent_cv < 0.30:
            points += 20
        points = min(100, points)
        level = "HIGH" if points >= 45 else ("MODERATE" if points >= 20 else "LOW")
        risks.append(
            {
                "paragraph": idx,
                "words": words,
                "points": points,
                "level": level,
                "tells": tells,
                "templates": templates,
                "sent_count": sent_count,
                "sent_cv": sent_cv,
                "starved": starved,
                "catalog_dump": catalog_dump,
            }
        )
    return risks


def audit_text(
    text: str,
    lang: str = "auto",
    voice_sample: str | None = None,
    before_text: str | None = None,
) -> dict[str, object]:
    """Run full prose extraction, burstiness metrics, AI-tell scan, and banded classification."""
    normalized, was_decomposed = normalize_unicode(text)
    prose, excluded = extract_qualifying_prose(normalized)
    detected_lang = detect_language(prose)
    resolved_lang = detected_lang if lang == "auto" else lang
    metrics = _compute_core_metrics(prose, resolved_lang)
    paragraphs = _split_paragraphs(prose)
    tells = scan_ai_tells(prose, lang=resolved_lang)
    hygiene = scan_hygiene_issues(normalized)
    citations = audit_citations(normalized)
    warnings: list[str] = []

    q_words = int(metrics["qualifying_words"])
    if q_words < MIN_PROSE_WORDS:
        warnings.append("insufficient_prose")
    if was_decomposed:
        warnings.append("non_nfc_text")
    if lang != "auto" and resolved_lang != detected_lang and detected_lang in ("en", "vi"):
        warnings.append("language_override")
    if not q_words:
        warnings.append("empty_prose")

    evidence_rows = _paragraph_evidence(paragraphs, resolved_lang)
    starved = sum(1 for r in evidence_rows if r["starved"])
    catalog_dumps = sum(1 for r in evidence_rows if r.get("catalog_dump"))
    paragraph_risks = _paragraph_risks(paragraphs, evidence_rows, resolved_lang)
    flagged_word_pct = round(
        sum(int(r["words"]) for r in paragraph_risks if r["level"] == "HIGH")
        * 100
        / max(1, q_words),
        1,
    )

    tell_rate = len(tells) * 300 / max(1, q_words)
    esl_rx = _ESL_TEMPLATES_VI if resolved_lang == "vi" else _ESL_TEMPLATES_EN
    masked_prose = "\n\n".join(_mask_for_tells(p) for p in paragraphs)
    esl_hits = len(esl_rx.findall(masked_prose))
    esl_rate = esl_hits * 300 / max(1, q_words)

    words = _tokenize_words(prose, resolved_lang)
    fn_probs, fn_share, fn_entropy = _function_word_profile(words)

    bands = _score_bands(
        metrics, tell_rate, esl_rate, starved, len(evidence_rows), catalog_dumps=catalog_dumps
    )

    sufficient = q_words >= MIN_PROSE_WORDS
    result: dict[str, object] = {
        # A band is only reported when there is enough prose for it to mean anything.
        # Emitting a level alongside `insufficient_prose` was a self-contradiction.
        "risk_level": bands["overall"] if sufficient else "INSUFFICIENT_DATA",
        "bands": bands if sufficient else None,
        "warnings": warnings,
        "metrics": {**metrics, "esl_template_per_300w": round(esl_rate, 2),
                    "function_word_share": fn_share, "function_word_entropy": fn_entropy},
        "excluded": excluded,
        "ai_tells": tells,
        "esl_templates": {"count": esl_hits, "per_300w": round(esl_rate, 2)},
        "evidence_density": evidence_rows,
        "paragraph_risks": paragraph_risks,
        "flagged_word_pct": flagged_word_pct,
        "manual_review_patterns": list(MANUAL_REVIEW_IDS),
        "hygiene_issues": hygiene,
        "citation_issues": citations,
        "disclaimer": DISCLAIMER,
    }
    if voice_sample is not None:
        result["voice_comparison"] = compare_voice(metrics, voice_sample, fn_probs)
    if before_text is not None:
        result["verification_errors"] = verify_preserved_zones(before_text, normalized)
    return result


def _format_markdown(report: dict[str, object]) -> str:
    m = report["metrics"]
    bands = report.get("bands")
    head = (
        f"# Stylometry Audit: {report['risk_level']}"
        if bands is None
        else f"# Stylometry Audit: {report['risk_level']} "
        f"(rhythm {bands['rhythm']['points']} / lexicon {bands['lexicon']['points']} "
        f"/ esl {bands['esl_template']['points']} / evidence {bands['evidence']['points']})"
    )
    lines = [
        head,
        f"> {report['disclaimer']}",
        "",
        f"- Qualifying prose words: **{m['qualifying_words']}** (language: `{m['language']}`)",
        f"- Burstiness CV (SD/mean): **{m['burstiness_cv']}** (target >= 0.45; mean={m['mean_sentence_len']}, SD={m['sentence_len_sd']})",
        f"- Paragraph length CV: **{m['paragraph_cv']}** (target >= 0.25; {m['paragraph_count']} paragraphs)",
        f"- Starter diversity: **{m['starter_diversity']}** | Academic connector starts: **{m['academic_connector_starts']}** | MTLD: **{m['mtld_lexical_diversity']}** | Zipf slope: **{m['zipf_slope']}**",
        f"- Mean clause depth: **{m['mean_clause_depth']}** | Nominalisation/100w: **{'N/A' if m['nominalisation_per_100w'] is None else m['nominalisation_per_100w']}** | Punct entropy: **{m['punct_entropy_bits']} bits**",
        f"- AI tells: **{len(report['ai_tells'])}** ({m.get('esl_template_per_300w', 0)} ESL-template/300w; {len(report['esl_templates']) and report['esl_templates']['count']} templates)",
        f"- Estimated high-risk prose share: **{report.get('flagged_word_pct', 0.0)}%** (local triage target <= 15% for <20% buffer; proxy only, not a Turnitin score)",
    ]
    if report["warnings"]:
        lines.append(f"- Warnings: `{', '.join(report['warnings'])}`")
    if m["uniform_runs"]:
        lines.append(f"- Uniform-length sentence streaks: {m['uniform_runs']}")
    if m["repeated_openers"]:
        lines.append(f"- Repeated sentence openers (§7): {m['repeated_openers']}")
    if m.get("overloaded_sentences"):
        lines.append(
            f"- Overloaded sentences ({len(m['overloaded_sentences'])}): "
            + ", ".join(
                f"S{s['sentence_index']} ({s['words']}w)"
                for s in m["overloaded_sentences"]
            )
        )
    if report.get("bands"):
        for key in ("rhythm", "lexicon", "esl_template", "evidence"):
            band = report["bands"][key]
            detail = {k: v for k, v in band.items() if k not in {"points", "level"}}
            lines.append(f"- **{key.upper()}**: {band['level']} ({band['points']}/100) {detail or ''}".rstrip())
    if report.get("paragraph_risks"):
        flagged_paras = sorted(
            (r for r in report["paragraph_risks"] if r["level"] != "LOW"),
            key=lambda r: (-int(r["points"]), -int(r["words"])),
        )
        if flagged_paras:
            lines.append("")
            lines.append(f"## Paragraph Risk Map ({len(flagged_paras)} flagged)")
            for r in flagged_paras:
                lines.append(
                    f"- Paragraph {r['paragraph']} ({r['words']}w) — **{r['level']}** ({r['points']}/100): "
                    f"tells={r['tells']}, templates={r['templates']}, sent_cv={r['sent_cv']}, "
                    f"starved={r['starved']}, catalog_dump={r.get('catalog_dump', False)}"
                )
    if report["ai_tells"]:
        lines.append("")
        lines.append(f"## Flagged AI Tells ({len(report['ai_tells'])})")
        for t in report["ai_tells"]:
            ids = ",".join(t["pattern_ids"]) if "pattern_ids" in t else t["pattern_id"]
            lines.append(f"- [Sentence {t['sentence_index']} | §{ids} {t['category']}] `{t['match']}`")
    if report.get("evidence_density"):
        starved = [r for r in report["evidence_density"] if r["starved"]]
        if starved:
            lines.append("")
            lines.append(f"## Evidence-starved paragraphs ({len(starved)})")
            for r in starved:
                lines.append(
                    f"- Paragraph {r['paragraph']} ({r['words']}w): "
                    f"{r['numbers']} numbers, {r['citations']} citations, "
                    f"{r['proper_nouns']} names -> {r['evidence_per_100w']}/100w"
                )
        dumps = [r for r in report["evidence_density"] if r.get("catalog_dump")]
        if dumps:
            lines.append("")
            lines.append(f"## Literature Catalog Dumps ({len(dumps)})")
            for r in dumps:
                lines.append(
                    f"- Paragraph {r['paragraph']} ({r['words']}w): "
                    f"{r['distinct_specifies']} specifics ({r['evidence_per_100w']}/100w) with "
                    f"{r['reasoning_connectives']} reasoning connectives — add selection rationale, "
                    f"comparison criteria, and separate peer-reviewed vs. vendor benchmarks."
                )
        gloss_paras = [r for r in report["evidence_density"] if r.get("gloss_overload")]
        if gloss_paras:
            lines.append("")
            lines.append(f"## Bilingual Gloss Overload ({len(gloss_paras)})")
            for r in gloss_paras:
                lines.append(
                    f"- Paragraph {r['paragraph']} ({r['words']}w): "
                    f"{r['bilingual_glosses']} inline English parenthetical glosses — define each "
                    f"key term once on first mention, then reuse the short form."
                )
    if report.get("hygiene_issues"):
        lines.append("")
        lines.append(f"## Formatting & Hygiene Issues ({len(report['hygiene_issues'])})")
        for h in report["hygiene_issues"]:
            lines.append(f"- [Line {h['line']} | {h['issue']}] `{h['match']}` in `{h['excerpt']}`")
    ci = report.get("citation_issues", {})
    if ci.get("missing_in_references") or ci.get("uncited_references"):
        lines.append("")
        lines.append("## Citation Cross-Check Issues")
        if ci.get("missing_in_references"):
            lines.append(f"- Missing in References: `{', '.join(ci['missing_in_references'])}`")
        if ci.get("uncited_references"):
            lines.append(f"- Uncited Reference entries: `{', '.join(ci['uncited_references'])}`")
    if report.get("verification_errors"):
        lines.append("")
        lines.append("## Protected-Zone Verification Errors")
        for err in report["verification_errors"]:
            lines.append(f"- [{err['zone']}] lost={err['lost']} | added={err['added']}")
    if "voice_comparison" in report:
        vc = report["voice_comparison"]
        lines.append("")
        lines.append(
            f"## Voice Comparison Deltas: mean_len={vc['mean_len_delta']:+.2f}, "
            f"cv={vc['cv_delta']:+.3f}, dashes={vc['dash_rate_delta']:+.2f}/100w, "
            f"clause_depth={vc['clause_depth_delta']:+.2f}, "
            f"function_word_cosine={vc['function_word_cosine']}"
        )
    if report.get("manual_review_patterns"):
        lines.append("")
        lines.append(
            "> Not machine-checked (review by hand): "
            + ", ".join(f"§{p}" for p in report["manual_review_patterns"])
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit prose burstiness and AI writing tells.")
    parser.add_argument("input_path", type=Path, help="Path to .md, .txt, or .docx document")
    parser.add_argument("--voice-sample", type=Path, default=None, help="Optional author sample file")
    parser.add_argument("--verify-before", type=Path, default=None, help="Original draft for protected-zone diff")
    parser.add_argument("--lang", choices=("auto", "en", "vi"), default="auto")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    parser.add_argument("--baseline", type=Path, default=None, help="Prior draft of the same author for delta comparison")
    args = parser.parse_args(argv)

    try:
        draft_text = read_document_text(args.input_path)
        sample_text = read_document_text(args.voice_sample) if args.voice_sample else None
        before_text = read_document_text(args.verify_before) if args.verify_before else None
        baseline_text = read_document_text(args.baseline) if args.baseline else None
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    effective_sample = sample_text if sample_text is not None else baseline_text
    report = audit_text(
        draft_text, lang=args.lang, voice_sample=effective_sample, before_text=before_text
    )
    if args.baseline is not None:
        report["baseline_used"] = str(args.baseline)
    if args.as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(_format_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
