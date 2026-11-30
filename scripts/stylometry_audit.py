#!/usr/bin/env python3
"""Deterministic stylometry and AI-tell audit engine (Python stdlib only)."""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

DISCLAIMER = (
    "Heuristic stylometric risk proxy (not Turnitin's proprietary detector)."
)
MIN_PROSE_WORDS = 300
DOT_PLACEHOLDER = "\x00"

_ABBREV_RE = re.compile(
    r"\b(?:et al|Fig|Eq|Dr|Prof|Mr|Ms|Mrs|e\.g|i\.e|vs|No|Vol|Ch|pp|p|St|[A-Z])\.",
    re.UNICODE,
)
_DECIMAL_RE = re.compile(r"(?<=\d)\.(?=\d)")
_REF_HEADER_RE = re.compile(
    r"(?im)^#{1,6}\s*(?:references|bibliography|works cited|tài liệu tham khảo)\b"
)
_WORD_RE = re.compile(r"[^\W_]+(?:['’-][^\W_]+)*", re.UNICODE)

# (pattern_id, category, lang_scope, compiled_regex)
_TELL_RULES: tuple[tuple[str, str, str, re.Pattern[str]], ...] = (
    (
        "1",
        "Not X but Y",
        "en",
        re.compile(
            r"\b(?:not only\b.{1,90}?\bbut\s+also|not just\b.{1,90}?\b(?:but|it['’]?s)|"
            r"not merely\b.{1,90}?\b(?:but|it['’]?s|they)|does not mean\b.{1,80}?\bit means)\b",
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
            r"\b(?:let['’]?s dive into|let['’]?s explore|here['’]?s what you need to know|"
            r"here['’]?s the thing|without further ado)\b",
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
    ("8", "Dashes as universal connector", "all", re.compile(r"—|(?<!\d)–|–(?!\d)| -- ")),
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
            r"empower(?:ing|ed|s)?|quietly)\b",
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
            r"marking a pivotal|in conclusion,)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "18",
        "Avoiding is/are/has",
        "en",
        re.compile(
            r"\b(?:serves as a|functions as a|stands as a|represents a\b.{0,30}\bshift)\b",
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
    ("V1", "VI staged context opener", "vi", re.compile(r"\btrong bối cảnh hiện nay\b", re.IGNORECASE)),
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
        re.compile(r"\b(?:nhìn chung|tổng kết lại)\b", re.IGNORECASE),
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
        re.compile(r"\b(?:bên cạnh đó|thêm vào đó|hơn thế nữa)\b", re.IGNORECASE),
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
        re.compile(r"\b(?:từ đó (?:có thể )?thấy|điều này (?:cho thấy rằng|khẳng định))\b", re.IGNORECASE),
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
        "V13",
        "VI evasive copula or unnamed authority",
        "vi",
        re.compile(
            r"\b(?:được xem là|được coi là|hiện diện như một|"
            r"chuyên gia cho rằng|các nhà nghiên cứu chỉ ra|báo cáo ngành chỉ ra)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "V14",
        "VI filler transition or superlative template",
        "vi",
        re.compile(
            r"\b(?:qua đó (?:khẳng định|góp phần|nhấn mạnh|đề cao)|"
            r"nhằm mục đích (?:nâng cao|khẳng định)|"
            r"một trong những\b.{1,50}?\bnhất)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "V15",
        "VI inflated cliché lexicon",
        "vi",
        re.compile(
            r"\b(?:đánh dấu bước ngoặt|mở ra kỷ nguyên|kỷ nguyên mới|tương lai tươi sáng|"
            r"hướng đi đúng đắn|di sản bền vững|tiềm năng to lớn|ấn tượng khó quên|in đậm dấu ấn)\b",
            re.IGNORECASE,
        ),
    ),
)

_EN_CONNECTOR_RE = re.compile(
    r"^(?:furthermore|moreover|additionally|consequently)\b", re.IGNORECASE
)
_VI_CONNECTOR_RE = re.compile(
    r"^(?:bên cạnh đó|thêm vào đó|hơn thế nữa|ngoài ra)\b", re.IGNORECASE
)
_CONTRACTION_RE = re.compile(
    r"\b[A-Za-z]+['’](?:t|s|re|ve|ll|d|m)\b", re.IGNORECASE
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
                runs = [node.text for node in para.findall(".//w:t", ns) if node.text]
                joined = "".join(runs).strip()
                if joined:
                    paragraphs.append(joined)
        return "\n\n".join(paragraphs)
    raise ValueError(f"Unsupported file extension '{suffix}'. Expected .md, .txt, or .docx.")


def extract_qualifying_prose(text: str) -> tuple[str, dict[str, int]]:
    """Strip frontmatter, code blocks, headings, lists, tables, blockquotes, and references."""
    excluded = {
        "code_lines": 0,
        "list_lines": 0,
        "table_lines": 0,
        "blockquote_lines": 0,
        "references_lines": 0,
    }
    cleaned = re.sub(r"\A---\r?\n.*?\r?\n---\r?\n?", "", text, flags=re.DOTALL)

    ref_match = _REF_HEADER_RE.search(cleaned)
    if ref_match:
        tail = cleaned[ref_match.start() :]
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


def _tokenize_words(text: str) -> list[str]:
    return _WORD_RE.findall(text)


def _compute_mtld(words: list[str], threshold: float = 0.72) -> float:
    """Compute forward Measure of Textual Lexical Diversity (MTLD)."""
    if len(words) < 10:
        return round(len(set(w.lower() for w in words)) / len(words), 3) if words else 0.0
    factors = 0.0
    types: set[str] = set()
    token_count = 0
    for word in words:
        token_count += 1
        types.add(word.lower())
        if len(types) / token_count <= threshold:
            factors += 1.0
            types.clear()
            token_count = 0
    if token_count > 0:
        ttr = len(types) / token_count
        factors += (1.0 - ttr) / max(1e-9, 1.0 - threshold)
    return round(len(words) / max(1.0, factors), 2)


def _find_uniform_runs(lengths: list[int], min_run: int = 4, max_span: int = 5) -> list[dict[str, int]]:
    """Find contiguous runs of >= min_run sentences whose lengths stay within max_span words."""
    runs: list[dict[str, int]] = []
    idx = 0
    while idx <= len(lengths) - min_run:
        window = lengths[idx : idx + min_run]
        if max(window) - min(window) <= max_span:
            end = idx + min_run
            while end < len(lengths):
                candidate = lengths[idx : end + 1]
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


def detect_language(prose: str) -> str:
    """Infer 'vi' vs 'en' quickly via Vietnamese diacritic density."""
    if not prose:
        return "en"
    vi_chars = len(re.findall(r"[ăâđêôơưĂÂĐÊÔƠƯàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]", prose))
    return "vi" if vi_chars / max(1, len(prose)) >= 0.02 else "en"


def scan_ai_tells(prose: str, lang: str = "auto") -> list[dict[str, object]]:
    """Scan sentences for EN and VI AI-writing pattern signatures."""
    resolved_lang = detect_language(prose) if lang == "auto" else lang
    sentences = split_sentences(prose)
    hits: list[dict[str, object]] = []
    for idx, sent in enumerate(sentences, start=1):
        for pattern_id, category, scope, regex in _TELL_RULES:
            if scope != "all" and resolved_lang != scope:
                continue
            for match in regex.finditer(sent):
                hits.append(
                    {
                        "pattern_id": pattern_id,
                        "category": category,
                        "sentence_index": idx,
                        "match": match.group(0),
                        "excerpt": sent[:120] + ("..." if len(sent) > 120 else ""),
                    }
                )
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
            if line[match.start() : match.end() + 2] == "h.D":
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


_PROTECTED_ZONES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("yaml_frontmatter", re.compile(r"\A---\r?\n.*?\r?\n---", re.DOTALL)),
    ("code_blocks", re.compile(r"```.*?```", re.DOTALL)),
    ("inline_code", re.compile(r"`[^`\n]+`")),
    ("urls", re.compile(r"https?://[^\s)\]>]+")),
    ("numbers_dates", re.compile(r"\d+(?:[.,]\d+)*")),
)


def verify_preserved_zones(before: str, after: str) -> list[dict[str, object]]:
    """Compare protected spans (frontmatter, code, URLs, numbers) between two versions."""
    errors: list[dict[str, object]] = []
    for zone, rx in _PROTECTED_ZONES:
        cb = Counter(m.group(0) for m in rx.finditer(before))
        ca = Counter(m.group(0) for m in rx.finditer(after))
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
    r"\(([A-ZÀ-Ỹ][A-Za-zÀ-Ỹà-ỹ'’\-]+(?:\s+(?:et al\.|&\s+[A-ZÀ-Ỹ][A-Za-zÀ-Ỹà-ỹ'’\-]+))?,\s*\d{4}[a-z]?(?:,\s*pp?\.\s*[\d\-–]+)?)\)"
)


def audit_citations(text: str) -> dict[str, list[str]]:
    """Cross-check in-text numeric and author-year citations against the reference list."""
    ref_match = _REF_HEADER_RE.search(text)
    if not ref_match:
        return {"missing_in_references": [], "uncited_references": []}

    body = text[: ref_match.start()]
    refs_lines = [ln.strip() for ln in text[ref_match.end() :].splitlines() if ln.strip()]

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
        key = (surname_m.group(1).lower(), year_m.group(1))
        cited_author_years.add(key)
        if not any(key[0] in ln and key[1] in ln for ln in refs_lower):
            missing.append(raw_cit)

    for ln in refs_lines:
        if re.match(r"^\[\d+\]", ln):
            continue
        surname_m = re.match(r"([A-ZÀ-Ỹ][A-Za-zÀ-Ỹà-ỹ'’\-]+)", ln)
        year_m = re.search(r"\((\d{4})[a-z]?\)", ln)
        if surname_m and year_m:
            pair = (surname_m.group(1).lower(), year_m.group(1))
            if pair not in cited_author_years:
                uncited.append(f"{surname_m.group(1)} ({year_m.group(1)})")

    return {"missing_in_references": missing, "uncited_references": uncited}


def _compute_core_metrics(prose: str, lang: str) -> dict[str, object]:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", prose) if p.strip()]
    if len(paragraphs) <= 1 and "\n" in prose:
        paragraphs = [p.strip() for p in prose.splitlines() if p.strip()]
    sentences = split_sentences(prose)
    sent_lengths = [len(_tokenize_words(s)) for s in sentences]
    sent_lengths = [n for n in sent_lengths if n > 0]
    all_words = _tokenize_words(prose)
    qualifying_words = len(all_words)

    mean_len = round(statistics.mean(sent_lengths), 2) if sent_lengths else 0.0
    sd_len = round(statistics.pstdev(sent_lengths), 2) if len(sent_lengths) > 1 else 0.0
    burstiness_cv = round(sd_len / mean_len, 3) if mean_len > 0 else 0.0

    para_lengths = [len(_tokenize_words(p)) for p in paragraphs if _tokenize_words(p)]
    para_mean = statistics.mean(para_lengths) if para_lengths else 0.0
    para_sd = statistics.pstdev(para_lengths) if len(para_lengths) > 1 else 0.0
    paragraph_cv = round(para_sd / para_mean, 3) if para_mean > 0 else 0.0

    starters = [_tokenize_words(s)[0].lower() for s in sentences if _tokenize_words(s)]
    starter_diversity = round(len(set(starters)) / len(starters), 3) if starters else 0.0
    connector_count = sum(
        1 for s in sentences if _EN_CONNECTOR_RE.match(s) or _VI_CONNECTOR_RE.match(s)
    )
    dash_count = len(re.findall(r"[—–]| -- ", prose))
    contraction_count = len(_CONTRACTION_RE.findall(prose))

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
        "punct_entropy_bits": _punctuation_entropy(prose),
        "em_dash_per_100w": round(dash_count * 100 / max(1, qualifying_words), 2),
        "contractions_per_100w": round(contraction_count * 100 / max(1, qualifying_words), 2),
        "uniform_runs": _find_uniform_runs(sent_lengths),
    }


def compare_voice(draft_metrics: dict[str, object], sample_text: str) -> dict[str, float]:
    """Compare draft stylometry metrics against an author-supplied writing sample."""
    sample_prose, _ = extract_qualifying_prose(sample_text)
    sample_lang = detect_language(sample_prose)
    sample_metrics = _compute_core_metrics(sample_prose, sample_lang)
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
    }


def audit_text(
    text: str,
    lang: str = "auto",
    voice_sample: str | None = None,
    before_text: str | None = None,
) -> dict[str, object]:
    """Run full prose extraction, burstiness metrics, AI-tell scan, and risk classification."""
    prose, excluded = extract_qualifying_prose(text)
    resolved_lang = detect_language(prose) if lang == "auto" else lang
    metrics = _compute_core_metrics(prose, resolved_lang)
    tells = scan_ai_tells(prose, lang=resolved_lang)
    hygiene = scan_hygiene_issues(text)
    citations = audit_citations(text)
    warnings: list[str] = []

    q_words = int(metrics["qualifying_words"])
    if q_words < MIN_PROSE_WORDS:
        warnings.append("insufficient_prose")

    score = 0
    cv = float(metrics["burstiness_cv"])
    score += min(40, round(max(0.0, 0.45 - cv) * 140))

    uniform_runs = list(metrics["uniform_runs"])
    score += min(24, len(uniform_runs) * 12)
    if float(metrics["starter_diversity"]) < 0.65 and int(metrics["sentence_count"]) >= 6:
        score += 10
    if int(metrics["academic_connector_starts"]) >= 3:
        score += 12
    if int(metrics["paragraph_count"]) >= 3 and float(metrics["paragraph_cv"]) < 0.18:
        score += 10
    score += min(35, len(tells) * 6)
    score = min(100, score)

    if q_words < MIN_PROSE_WORDS:
        risk_level = "INSUFFICIENT_DATA"
    elif score >= 45:
        risk_level = "HIGH"
    elif score >= 20:
        risk_level = "MODERATE"
    else:
        risk_level = "LOW"

    result: dict[str, object] = {
        "risk_level": risk_level,
        "risk_score": score,
        "warnings": warnings,
        "metrics": metrics,
        "excluded": excluded,
        "ai_tells": tells,
        "hygiene_issues": hygiene,
        "citation_issues": citations,
        "disclaimer": DISCLAIMER,
    }
    if voice_sample is not None:
        result["voice_comparison"] = compare_voice(metrics, voice_sample)
    if before_text is not None:
        result["verification_errors"] = verify_preserved_zones(before_text, text)
    return result


def _format_markdown(report: dict[str, object]) -> str:
    m = report["metrics"]
    lines = [
        f"# Stylometry Audit: {report['risk_level']} (score {report['risk_score']}/100)",
        f"> {report['disclaimer']}",
        "",
        f"- Qualifying prose words: **{m['qualifying_words']}** (language: `{m['language']}`)",
        f"- Burstiness CV (SD/mean): **{m['burstiness_cv']}** (target >= 0.45; mean={m['mean_sentence_len']}, SD={m['sentence_len_sd']})",
        f"- Paragraph length CV: **{m['paragraph_cv']}** ({m['paragraph_count']} paragraphs)",
        f"- Starter diversity: **{m['starter_diversity']}** | Academic connector starts: **{m['academic_connector_starts']}** | MTLD: **{m['mtld_lexical_diversity']}** | Punct entropy: **{m['punct_entropy_bits']} bits**",
    ]
    if report["warnings"]:
        lines.append(f"- Warnings: `{', '.join(report['warnings'])}` (< {MIN_PROSE_WORDS} qualifying words)")
    if m["uniform_runs"]:
        lines.append(f"- Uniform-length sentence streaks: {m['uniform_runs']}")
    if report["ai_tells"]:
        lines.append("")
        lines.append(f"## Flagged AI Tells ({len(report['ai_tells'])})")
        for t in report["ai_tells"]:
            lines.append(f"- [Sentence {t['sentence_index']} | §{t['pattern_id']} {t['category']}] `{t['match']}`")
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
            f"## Voice Comparison Deltas: mean_len={vc['mean_len_delta']:+.2f}, cv={vc['cv_delta']:+.3f}, dashes={vc['dash_rate_delta']:+.2f}/100w"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit prose burstiness and AI writing tells.")
    parser.add_argument("input_path", type=Path, help="Path to .md, .txt, or .docx document")
    parser.add_argument("--voice-sample", type=Path, default=None, help="Optional author sample file")
    parser.add_argument("--verify-before", type=Path, default=None, help="Original draft for protected-zone diff")
    parser.add_argument("--lang", choices=("auto", "en", "vi"), default="auto")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    args = parser.parse_args(argv)

    try:
        draft_text = read_document_text(args.input_path)
        sample_text = read_document_text(args.voice_sample) if args.voice_sample else None
        before_text = read_document_text(args.verify_before) if args.verify_before else None
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    report = audit_text(
        draft_text, lang=args.lang, voice_sample=sample_text, before_text=before_text
    )
    if args.as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(_format_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
