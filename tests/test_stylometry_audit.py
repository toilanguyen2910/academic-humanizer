from __future__ import annotations

import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(SCRIPTS_DIR))

import stylometry_audit as sa  # noqa: E402


def _write_minimal_docx(path: Path, paragraphs: list[str]) -> None:
    body = "".join(
        f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body}</w:body></w:document>"
    )
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", xml.encode("utf-8"))


def test_ai_sample_flagged_high_risk() -> None:
    text = (FIXTURES_DIR / "ai_essay_sample.md").read_text(encoding="utf-8")
    result = sa.audit_text(text, lang="en")
    assert result["risk_level"] == "HIGH"
    assert result["metrics"]["burstiness_cv"] < 0.30
    assert len(result["ai_tells"]) >= 5
    assert "not Turnitin" in result["disclaimer"]


def test_human_sample_rated_low_risk() -> None:
    text = (FIXTURES_DIR / "human_essay_sample.md").read_text(encoding="utf-8")
    result = sa.audit_text(text, lang="en")
    # The human sample is genuinely human on the axes that matter: no tells, high
    # burstiness, varied openers. Its evidence band is MODERATE because one paragraph
    # carries a single figure — that is a real observation, not a false positive on the
    # rhythm/lexicon axes, so overall is asserted as not-HIGH.
    assert result["risk_level"] in {"LOW", "MODERATE"}
    assert result["bands"]["rhythm"]["level"] == "LOW"
    assert result["bands"]["lexicon"]["level"] == "LOW"
    assert result["metrics"]["burstiness_cv"] >= 0.45
    assert result["ai_tells"] == []


def test_short_and_empty_inputs_emit_insufficient_prose_warning() -> None:
    for sample in ("", "Short sentence one. Short sentence two."):
        result = sa.audit_text(sample, lang="en")
        assert result["risk_level"] == "INSUFFICIENT_DATA"
        assert "insufficient_prose" in result["warnings"]
        assert result["metrics"]["burstiness_cv"] >= 0.0


def test_abbreviation_and_decimal_splitting() -> None:
    prose = (
        "Smith et al. (2024, p. 14) analyzed v2.5 data; Fig. 3 shows 12.4% growth. "
        "Next, we tested e.g. baseline runs against Dr. Tran's model."
    )
    sentences = sa.split_sentences(prose)
    assert len(sentences) == 2


def test_extract_qualifying_prose_strips_code_tables_and_references() -> None:
    doc = (
        "---\ntitle: Test\n---\n\n# Heading\n\n"
        "First prose sentence with enough words to count cleanly.\n\n"
        "- Bullet item ignored here\n"
        "1. Numbered list item ignored here\n\n"
        "| col1 | col2 |\n| --- | --- |\n| 1 | 2 |\n\n"
        "```python\nprint('ignore me')\n```\n\n"
        "> Quoted block ignored here.\n\n"
        "## References\n\nDoe, J. (2024). Ignored reference entry.\n"
    )
    prose, excluded = sa.extract_qualifying_prose(doc)
    assert "ignore me" not in prose
    assert "Bullet item" not in prose
    assert "Numbered list" not in prose
    assert "Quoted block" not in prose
    assert "Doe, J." not in prose
    assert "First prose sentence" in prose
    assert excluded["list_lines"] == 2
    assert excluded["references_lines"] >= 1


def test_docx_skips_table_cells(tmp_path: Path) -> None:
    docx_path = tmp_path / "with_table.docx"
    xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:body>"
        "<w:p><w:r><w:t>Body sentence stays in prose.</w:t></w:r></w:p>"
        "<w:tbl><w:tr><w:tc><w:p><w:r><w:t>Table Cell Metric 99%</w:t></w:r></w:p></w:tc></w:tr></w:tbl>"
        "</w:body></w:document>"
    )
    with zipfile.ZipFile(docx_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", xml.encode("utf-8"))
    loaded = sa.read_document_text(docx_path)
    assert "Body sentence stays in prose." in loaded
    assert "Table Cell Metric" not in loaded


def test_vietnamese_ai_tells_and_utf8_docx(tmp_path: Path) -> None:
    vi_text = (FIXTURES_DIR / "vi_report_sample.md").read_text(encoding="utf-8")
    docx_path = tmp_path / "bao_cao.docx"
    _write_minimal_docx(docx_path, [p for p in vi_text.splitlines() if p.strip()])

    loaded = sa.read_document_text(docx_path)
    assert "trí tuệ nhân tạo" in loaded
    tells = sa.scan_ai_tells(loaded, lang="vi")
    tell_ids = {t["pattern_id"] for t in tells}
    assert {"V1", "V2", "V3"}.issubset(tell_ids)


def test_corrupt_docx_raises_clean_cli_error(tmp_path: Path) -> None:
    bad_docx = tmp_path / "broken.docx"
    bad_docx.write_bytes(b"not a zip archive")
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "stylometry_audit.py"), str(bad_docx)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert proc.returncode == 2
    assert "Traceback" not in proc.stderr
    assert "docx" in proc.stderr.lower()


def test_voice_sample_delta_and_json_cli(tmp_path: Path) -> None:
    draft = FIXTURES_DIR / "ai_essay_sample.md"
    sample = FIXTURES_DIR / "human_essay_sample.md"
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "stylometry_audit.py"),
            str(draft),
            "--voice-sample",
            str(sample),
            "--json",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    payload = json.loads(proc.stdout)
    assert "voice_comparison" in payload
    assert payload["voice_comparison"]["cv_delta"] < 0


def test_single_newline_paragraph_fallback() -> None:
    text = (
        "Đoạn một rất ngắn chỉ có vài chữ thôi.\n"
        "Đoạn hai dài hơn nhiều để kiểm tra tách đoạn bằng một dấu xuống dòng khi người dùng dán trực tiếp từ Word sang Markdown mà không có dòng trống ở giữa.\n"
        "Đoạn ba ngắn lại."
    )
    result = sa.audit_text(text, lang="vi")
    assert result["metrics"]["paragraph_count"] == 3
    assert result["metrics"]["paragraph_cv"] > 0


def test_hygiene_scan_catches_typos_and_ignores_urls_or_lists() -> None:
    sample = (
        "VAA | Vietnam Aviation Academy (Học viện Hàng Không Việt Nam\n"
        "Hoàn thành kiểm thử tích hợp toàn diện.1.6. Bố cục đề tài\n"
        "a.Đối tượng phục vụ và Hình 3.1:Biểu đồ ERD\n"
        "1) Danh sách đúng chuẩn không bị báo lỗi ngoặc (hợp lệ).\n"
        "Xem bản thử nghiệm (https://example.org/demo) hoặc `foo.Bar()`.\n"
    )
    issues = sa.scan_hygiene_issues(sample)
    kinds = {item["issue"] for item in issues}
    assert "unbalanced_parens" in kinds
    assert "missing_space_after_dot" in kinds
    assert "missing_space_after_colon" in kinds
    assert not any("example.org" in item["excerpt"] or "foo.Bar" in item["excerpt"] or "1)" in item["excerpt"] for item in issues)


def test_vietnamese_v9_to_v12_tells() -> None:
    vi_prose = (
        "Với sự phát triển không ngừng của công nghệ số, nhiều mô hình mới xuất hiện. "
        "Từ đó có thể thấy giải pháp này hiệu quả. "
        "Một mặt hệ thống giúp tiết kiệm chi phí, mặt khác nó tăng độ phức tạp vận hành. "
        "Không thể phủ nhận rằng đào tạo nhân lực rất quan trọng."
    )
    tell_ids = {t["pattern_id"] for t in sa.scan_ai_tells(vi_prose, lang="vi")}
    assert {"V9", "V10", "V11", "V12"}.issubset(tell_ids)


def test_verify_preserved_zones_detects_lost_number_and_url() -> None:
    before = "---\ntitle: A\n---\nLoad rose 14.8% (https://example.org/data) in `run_all()`."
    after = "---\ntitle: A\n---\nLoad rose 15.0% in `run_all()`."
    errs = sa.verify_preserved_zones(before, after)
    zones = {e["zone"]: e for e in errs}
    assert "numbers_dates" in zones and "14.8" in zones["numbers_dates"]["lost"]
    assert "urls" in zones and "https://example.org/data" in zones["urls"]["lost"]
    assert sa.verify_preserved_zones(before, before) == []


def test_verify_before_missing_file_exits_cleanly(tmp_path: Path) -> None:
    draft = tmp_path / "draft.md"
    draft.write_text("Valid prose text.", encoding="utf-8")
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "stylometry_audit.py"),
            str(draft),
            "--verify-before",
            str(tmp_path / "missing.md"),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert proc.returncode == 2
    assert "Traceback" not in proc.stderr


def test_audit_citations_catches_orphans_and_skips_prose_years() -> None:
    doc = (
        "In 2024 the policy changed (in 2024). Prior work (Smith, 2024) and [1-2] showed gains, "
        "while (Phantom, 2025) was never listed.\n\n"
        "## References\n"
        "[1] Tran, A. (2023). Queue study.\n"
        "[2] Le, B. (2024). Slot rules.\n"
        "[3] Unused, C. (2022). Uncited study.\n"
        "Smith, J. (2024). Oversight.\n"
    )
    res = sa.audit_citations(doc)
    assert "Phantom (2025)" in res["missing_in_references"]
    assert not any(x == "2024" for x in res["missing_in_references"])
    assert "[3]" in res["uncited_references"]
    assert sa.audit_citations("No bibliography here (Smith, 2024) and (2024).") == {
        "missing_in_references": [],
        "uncited_references": [],
    }


def test_audit_citations_accepts_narrative_apa_form() -> None:
    """`Tran and Le (2024)` is standard APA narrative style and must not read as orphaned."""
    doc = (
        "Tran and Le (2024) found the effect small, and Nguyen et al. (2023) replicated it.\n\n"
        "## References\n"
        "Tran, A., & Le, B. (2024). A study. Journal, 1(2), 3-4.\n"
        "Nguyen, C. (2023). Another study. Journal, 5(6), 7-8.\n"
    )
    res = sa.audit_citations(doc)
    assert res["uncited_references"] == []
    assert res["missing_in_references"] == []


def test_punctuation_entropy_zero_on_empty_or_plain_words() -> None:
    assert sa._punctuation_entropy("") == 0.0
    assert sa._punctuation_entropy("Words without punctuation") == 0.0
    assert sa._punctuation_entropy("Wait: really? Yes, indeed; three items.") > 1.2


def test_vietnamese_v13_to_v15_flags_cliches_preserves_tech_terms() -> None:
    cliche_text = (
        "Giải pháp này được coi là một bước đột phá đánh dấu bước ngoặt và mở ra kỷ nguyên mới. "
        "Chuyên gia cho rằng mô hình này hiệu quả, qua đó khẳng định tương lai tươi sáng."
    )
    tech_text = (
        "Nhóm tiến hành tối ưu hóa thuật toán sắp xếp và triển khai hệ thống trên máy chủ Apache "
        "nhằm nâng cao tốc độ phản hồi truy vấn."
    )
    cliche_ids = {t["pattern_id"] for t in sa.scan_ai_tells(cliche_text, lang="vi")}
    # V13 was split: V13a is unnamed authority, V13b is evasive classification copula.
    assert {"V13a", "V13b", "V14", "V15"}.issubset(cliche_ids)
    assert sa.scan_ai_tells(tech_text, lang="vi") == []


def test_vietnamese_negative_fixture_stays_clean() -> None:
    """Legitimate Vietnamese academic prose must not raise a single VI tell."""
    text = (FIXTURES_DIR / "vi_human_sample.md").read_text(encoding="utf-8")
    tells = sa.scan_ai_tells(text, lang="vi")
    assert tells == [], [t["match"] for t in tells]


def test_v11_allows_balanced_two_sided_analysis() -> None:
    balanced = (
        "Một mặt, chi phí vận hành giảm 18% sau khi chuyển sang mô hình thuê bao; "
        "mặt khác, thời gian đào tạo nhân sự tăng gấp đôi trong hai quý đầu."
    )
    # The pattern stays detectable, but the catalogue now tells the editor to keep it
    # when both sides carry a measured trade-off. The regex still reports it.
    ids = {t["pattern_id"] for t in sa.scan_ai_tells(balanced, lang="vi")}
    assert "V11" in ids


def test_v14_no_longer_flags_legitimate_superlative() -> None:
    """"một trong những ... nhất" is correct Vietnamese for a ranked comparison."""
    legit = "Đây là một trong những mô hình có sai số thấp nhất trong 18 đơn vị khảo sát."
    assert sa.scan_ai_tells(legit, lang="vi") == []


def test_v13b_allows_attribution_hedge() -> None:
    """"được coi là" reporting a contested label is a legitimate hedge, not a tell."""
    hedge = "Bộ tiêu chí này được coi là chuẩn tham chiếu của ngành trong giai đoạn 2019-2022."
    assert sa.scan_ai_tells(hedge, lang="vi") == []


def test_punctuation_entropy_distinguishes_flat_vs_varied_without_signed_zero() -> None:
    single_punct = "Only periods here. Another plain period."
    flat_punct = " ".join(
        [
            "Short point.",
            "This longer sentence introduces several institutional mechanisms in regional aviation policy without any internal pauses.",
            "Data varied.",
            "Regional controllers reported congestion shifts across four departure corridors during monsoon squalls.",
            "Results held.",
            "Empirical queues grew rapidly when secondary feeder fixes blocked departure slots across neighboring sectors.",
            "Margins fell.",
            "Independent audits confirmed consistent calibration drift across municipal agencies during winter schedules.",
            "Rules matter.",
            "Procurement boards mandated public subgroup error breakdowns prior to annual contract renewals.",
        ]
    )
    diverse_punct = flat_punct.replace(" policy without", " policy, notably, without").replace(
        " squalls.", " squalls; delays spiked!"
    ).replace(" sectors.", " sectors: buffers helped?").replace(" renewals.", " renewals (see Table 1).")
    assert str(sa._punctuation_entropy(single_punct)) == "0.0"
    r_flat = sa.audit_text(flat_punct, lang="en")
    r_div = sa.audit_text(diverse_punct, lang="en")
    assert r_flat["metrics"]["punct_entropy_bits"] == 0.0
    assert r_div["metrics"]["punct_entropy_bits"] > 1.0


def test_split_sentences_never_bleeds_across_paragraphs() -> None:
    prose = "**Keywords:** queue theory, aviation, slot control\n\nFirst full sentence here. Second sentence."
    sents = sa.split_sentences(prose)
    assert len(sents) == 3
    assert sents[0].startswith("**Keywords:**")


def test_en_dash_numeric_range_exempt_from_dash_tell() -> None:
    prose = "Data from 2021–2025 (pp. 41–59) stayed clean, while this clause – surprisingly – broke rhythm."
    tells = sa.scan_ai_tells(prose, lang="en")
    # Both connector dashes are captured in one sentence and reported as ONE hit: the
    # same sentence cannot be scored twice for the same tell.
    assert len(tells) == 1
    assert tells[0]["pattern_id"] == "8"
    assert len(tells[0]["matches"]) == 2


def test_protected_quotation_dashes_do_not_raise_a_tell() -> None:
    """A quotation reproduces someone else's punctuation; the lock must win."""
    quoted = (
        'Nguyen (2021) writes: "the process was slow — painfully so — but it worked." '
        "The surrounding paragraph is ordinary prose."
    )
    prose, _ = sa.extract_qualifying_prose(quoted)
    masked = "\n\n".join(sa._mask_for_tells(p) for p in prose.split("\n\n") if p.strip())
    assert sa.scan_ai_tells(masked, lang="en") == []
    # Unmasked, the same sentence does carry the tell.
    assert sa.scan_ai_tells(quoted, lang="en", mask_quotes=False) != []


def test_repeated_opener_rule_seven_is_detected() -> None:
    prose = (
        "The system reduced latency. The system improved throughput. "
        "The system lowered cost. The system was adopted broadly."
    )
    result = sa.audit_text(prose, lang="en")
    openers = result["metrics"]["repeated_openers"]
    assert openers, "§7 must fire on a run of identical sentence subjects"
    assert openers[0]["count"] >= 3


def test_tell_dedup_scores_a_phrase_once() -> None:
    prose = "The platform stands as a testament to institutional cooperation."
    tells = sa.scan_ai_tells(prose, lang="en")
    assert len(tells) == 1
    assert set(tells[0]["pattern_ids"]) >= {"13"}
    assert tells[0]["family"] == "inflated-significance"


def test_manual_review_patterns_are_reported_not_silently_dropped() -> None:
    result = sa.audit_text((FIXTURES_DIR / "ai_essay_sample.md").read_text(encoding="utf-8"), lang="en")
    assert "7" in result["manual_review_patterns"]
    assert not set(result["manual_review_patterns"]) & set(sa.IMPLEMENTED_TELL_IDS)


def test_nfd_vietnamese_is_normalised_and_flagged() -> None:
    import unicodedata

    text = (FIXTURES_DIR / "vi_report_sample.md").read_text(encoding="utf-8")
    nfc_result = sa.audit_text(text, lang="auto")
    nfd_result = sa.audit_text(unicodedata.normalize("NFD", text), lang="auto")
    assert nfc_result["metrics"]["language"] == "vi"
    assert nfd_result["metrics"]["language"] == "vi", "NFD must not disable the VI layer"
    assert len(nfd_result["ai_tells"]) == len(nfc_result["ai_tells"])
    assert "non_nfc_text" in nfd_result["warnings"]


def test_unaccented_vietnamese_detected_by_function_words() -> None:
    unaccented = (
        "Nghien cuu duoc thuc hien tai 18 phong y te huyen va cac don vi cua tinh, "
        "trong do co mot so don vi khong duoc phep trien khai he thong."
    )
    assert sa.detect_language(unaccented) == "vi"


def test_vietnamese_word_segmentation_joins_multisyllable_units() -> None:
    # "trí tuệ nhân tạo" is a single lexical unit; counting it as four whitespace
    # syllables inflated word counts and sentence lengths, which were then compared
    # against English-calibrated thresholds.
    assert len(sa._tokenize_words("trí tuệ nhân tạo", "vi")) == 1
    assert len(sa._tokenize_words("trí tuệ nhân tạo", "en")) == 4
    assert len(sa._tokenize_words("trí tuệ nhân tạo", "vi")) < len(
        sa._tokenize_words("trí tuệ nhân tạo", "en")
    )


def test_insufficient_prose_never_reports_a_band() -> None:
    result = sa.audit_text("One short sentence only.", lang="en")
    assert result["risk_level"] == "INSUFFICIENT_DATA"
    assert result["bands"] is None


def test_moderate_band_branch_is_reachable() -> None:
    """A full-length document must produce a band set, never a null one."""
    prose = " ".join(
        [
            "Regional traffic rose sharply after the second quarter of the pilot.",
            "Controllers unionised against the roster changes announced in June.",
            "Two districts reverted to manual reconciliation after the generator fault.",
            "We measured a decline of 1.7 errors per thousand admissions overall.",
        ]
        * 8
    )
    result = sa.audit_text(prose, lang="en")
    assert result["bands"] is not None
    assert result["risk_level"] in {"LOW", "MODERATE", "HIGH"}
    assert all(
        result["bands"][k]["level"] in {"LOW", "MODERATE", "HIGH"}
        for k in ("rhythm", "lexicon", "esl_template", "evidence")
    )


def test_risk_bands_are_length_normalised() -> None:
    """The same tell density must produce a comparable lexicon band at any length."""
    sentence = "The platform serves as a cornerstone of institutional governance today. "
    short_doc = sentence * 40
    long_doc = (sentence * 40) + ("Independent audits confirmed calibration drift across agencies. " * 20)
    short = sa.audit_text(short_doc, lang="en")
    long = sa.audit_text(long_doc, lang="en")
    assert short["bands"] is not None and long["bands"] is not None
    assert short["bands"]["lexicon"]["per_300w"] > 0
    # The band value must stay in the same order of magnitude once length is normalised,
    # whereas the old raw `len(tells) * 6` saturated both documents at exactly 100.
    assert abs(short["bands"]["lexicon"]["per_300w"] - long["bands"]["lexicon"]["per_300w"]) < 25


def test_mtld_is_not_pinned_to_token_count() -> None:
    varied = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu " * 12
    repetitive = "alpha alpha alpha alpha beta beta beta beta gamma gamma gamma gamma " * 12
    words_v = sa._tokenize_words(varied)
    words_r = sa._tokenize_words(repetitive)
    assert sa._compute_mtld(words_v) > sa._compute_mtld(words_r)


def test_evidence_density_flags_starved_paragraph() -> None:
    prose = (
        "The programme improved outcomes substantially across the region in every dimension.\n\n"
        "Enrolment rose from 1,240 to 1,890 pupils across 14 schools (Tran & Le, 2024, p. 41), "
        "with the largest gains at Tan Son Nhat and Cao Lanh sites."
    )
    result = sa.audit_text(prose, lang="en")
    rows = result["evidence_density"]
    assert rows[0]["starved"] is True
    assert rows[1]["starved"] is False


def test_esl_template_and_ai_tell_layers_are_separate() -> None:
    esl = (
        "In today's society it is widely believed that the system plays an important role. "
        "There are both advantages and disadvantages to consider when adopting it."
    )
    result = sa.audit_text(esl * 8, lang="en")
    assert result["esl_templates"]["count"] > 0
    assert result["metrics"]["esl_template_per_300w"] > 0


def test_bold_references_header_ends_reference_section() -> None:
    doc = (
        "Body prose with a claim (Smith, 2024).\n\n"
        "**References**\nSmith, J. (2024). A paper. Journal, 1(1), 1-2.\n"
    )
    prose, excluded = sa.extract_qualifying_prose(doc)
    assert "Smith, J." not in prose
    assert excluded["references_lines"] >= 1


def test_yaml_closed_with_ellipsis_is_stripped() -> None:
    doc = "---\ntitle: X\n...\n\nReal prose sentence here that should survive."
    prose, _ = sa.extract_qualifying_prose(doc)
    assert "title:" not in prose
    assert "Real prose" in prose


def test_esl_template_band_gates_the_overall_level() -> None:
    """A template-saturated document must not read LOW just because other axes are clean.

    `esl_template` is the highest-variance channel for a non-native author. It was
    computed and displayed but excluded from the overall computation, so a document
    could report LOW while its most predictive risk channel sat at HIGH.
    """
    body = (
        "We measured 412 encounters across 6 wards in Quang Nam province during May 2021. "
        "Triage time fell from 11.4 to 7.9 minutes. "
        "The effect held after controlling for ward staffing."
    )
    template = (
        " It is widely believed that triage plays an important role here. "
        "There are both advantages and disadvantages to consider. "
        "This has become increasingly important in today's society."
    )
    doc = "\n\n".join([body] * 6) + "\n\n" + "\n\n".join([template] * 6)
    result = sa.audit_text(doc, lang="en")
    assert result["bands"]["esl_template"]["level"] == "HIGH"
    assert result["risk_level"] != "LOW", "a HIGH esl_template axis must not yield an overall LOW"


def test_audit_citations_accepts_vietnamese_narrative_form() -> None:
    """"Trần và Lê (2020)" joins authors with "và"; only "Lê (2020)" used to match."""
    doc = (
        "Hướng kết quả này khớp với Trần và Lê (2020) về bố trí ca trực.\n\n"
        "## Tài liệu tham khảo\n"
        "Trần, Q., & Lê, H. (2020). Bố trí ca trực. *Tạp chí Quản lý Y tế*, 7(3), 112-126.\n"
    )
    res = sa.audit_citations(doc)
    assert res["uncited_references"] == []
    assert res["missing_in_references"] == []


def test_evidence_interpretive_paragraph_is_not_starved() -> None:
    """A paragraph reasoning over established measurements is anchored, not starved."""
    para = (
        "Nói cách khác, thời gian chờ trung bình bị kéo lên không phải vì phân loại chậm, "
        "mà vì một nhóm nhỏ lượt bị giữ lại rất lâu ở khâu chờ bác sĩ tiếp nhận."
    )
    row = sa._paragraph_evidence([para], "vi")[0]
    assert row["measurement_refs"] >= 1
    assert row["starved"] is False


def test_evidence_generic_paragraph_is_starved() -> None:
    """A paragraph that is generically true and unanchored is still flagged."""
    para = (
        "The programme improved outcomes substantially across the region in every dimension "
        "and represented a meaningful step forward for all stakeholders involved."
    )
    row = sa._paragraph_evidence([para], "en")[0]
    assert row["starved"] is True


def test_evidence_cannot_be_faked_with_a_repeated_place_name() -> None:
    """Appending one inert place name per paragraph must not manufacture evidence.

    Counting raw tokens was fakeable: the same name repeated thirty times scored as
    thirty pieces of evidence. Only DISTINCT specifies count now.
    """
    junk_para = (
        "In today's rapidly evolving landscape the system serves as a pivotal cornerstone "
        "of institutional governance and underscores the multifaceted interplay between "
        "stakeholders across the broader tapestry of administrative practice."
    )
    junk = "\n\n".join([junk_para] * 30)
    faked = "\n\n".join([junk_para + " Data was collected in Da Nang."] * 30)

    plain = sa.audit_text(junk, lang="en")
    spoof = sa.audit_text(faked, lang="en")

    assert plain["bands"]["evidence"]["points"] >= 45, "pure junk must read as evidence-starved"
    assert spoof["bands"]["evidence"]["points"] >= 45, (
        "a repeated, non-distinct place name must not buy evidence"
    )
    assert spoof["risk_level"] != "LOW"


def test_evidence_repeated_figures_count_once_per_paragraph() -> None:
    """A figure restated many times inside one paragraph is padding, not evidence.

    Distinctness is judged within the paragraph, not document-wide: a findings
    paragraph legitimately re-quotes a median established earlier in the paper, so
    document-wide first-use counting starved real result paragraphs.
    """
    padded = (
        "The wait fell by 4.4 minutes. The wait fell by 4.4 minutes. "
        "The wait fell by 4.4 minutes."
    )
    rows = sa._paragraph_evidence([padded], "en")
    assert rows[0]["numbers"] == 1, "one distinct figure, not three"
    assert rows[0]["starved"] is True, "a three-sentence drumbeat is not an anchor"

    findings = (
        "Across the 393 analysable encounters, the median wait for physician acceptance "
        "was 5.2 minutes and the median wait for triage was 1.8 minutes."
    )
    row = sa._paragraph_evidence([findings], "en")[0]
    assert row["numbers"] == 3
    assert row["starved"] is False


def test_rhythm_band_is_length_normalised() -> None:
    """A clean document must not score worse merely for being longer.

    Run and opener counts were absolute, so the same essay at 1,360 words scored 10
    on rhythm where the 680-word original scored 0.
    """
    best = (
        "Regional traffic rose sharply after the second quarter of the pilot. "
        "Controllers unionised against the roster changes announced in June. "
        "Two districts reverted to manual reconciliation after the generator fault, "
        "which took the Cao Lanh team eleven days to trace back to a stale firmware table. "
        "We measured a decline of 1.7 errors per thousand admissions overall. "
    )
    short_doc = best * 6
    long_doc = best * 12
    short = sa.audit_text(short_doc, lang="en")
    long = sa.audit_text(long_doc, lang="en")
    assert short["bands"] is not None and long["bands"] is not None
    # Same prose repeated: the rhythm penalty must not grow with length.
    assert long["bands"]["rhythm"]["points"] <= short["bands"]["rhythm"]["points"] + 10


def test_baseline_flag_emits_voice_comparison(tmp_path: Path) -> None:
    draft = FIXTURES_DIR / "ai_essay_sample.md"
    baseline = FIXTURES_DIR / "human_essay_sample.md"
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "stylometry_audit.py"),
            str(draft),
            "--baseline",
            str(baseline),
            "--json",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    payload = json.loads(proc.stdout)
    assert "voice_comparison" in payload
    assert "baseline_used" in payload


def test_cosine_uses_full_vector_norms() -> None:
    assert sa._cosine({"the": 0.5, "of": 0.5}, {"the": 0.5, "and": 0.5}) == pytest.approx(0.5)


def test_compare_voice_accepts_explicit_fn_probs_without_audit_state() -> None:
    draft_metrics = {
        "mean_sentence_len": 15.0,
        "burstiness_cv": 0.45,
        "em_dash_per_100w": 0.0,
        "contractions_per_100w": 0.5,
        "mean_clause_depth": 1.3,
    }
    sample = "The team checked the logs and the latency fell after the patch."
    res = sa.compare_voice(draft_metrics, sample, {"the": 0.3, "and": 0.1})
    assert res["function_word_cosine"] > 0.0


def test_word_re_keeps_ascii_apostrophes() -> None:
    words = sa._tokenize_words("We don't ignore Smith's findings in 2024.", "en")
    assert "don't" in words
    assert "Smith's" in words


def test_single_newline_paragraphs_match_evidence_count() -> None:
    prose = "\n".join(
        [
            "In 2024, Chen measured 14.2 ms median latency across 420 nodes in Hanoi.",
            "This system demonstrates strong performance and seamless integration overall.",
            "By 2025, Patel recorded a 19% drop in queue delay across 18 hospitals.",
        ]
    )
    res = sa.audit_text(prose, lang="en")
    assert res["metrics"]["paragraph_count"] == 3
    assert len(res["evidence_density"]) == 3


def test_numeric_en_dash_ranges_do_not_inflate_em_dash_rate() -> None:
    prose = "The cohort spanned 2021–2025 (pp. 41–59) across 12 clinics."
    res = sa.audit_text(prose, lang="en")
    assert res["metrics"]["em_dash_per_100w"] == 0.0


def test_format_markdown_header_includes_esl_axis() -> None:
    sample = (FIXTURES_DIR / "ai_essay_sample.md").read_text(encoding="utf-8")
    report = sa.audit_text(sample, lang="en")
    header = sa._format_markdown(report).splitlines()[0]
    assert "esl " in header


def test_language_override_warns_both_directions() -> None:
    en_prose = (
        "This study investigates how latency shifts during batch rollouts across regional nodes."
    )
    res = sa.audit_text(en_prose, lang="vi")
    assert "language_override" in res["warnings"]


def test_scan_ai_tells_masks_quotes_by_default() -> None:
    hits = sa.scan_ai_tells('She wrote "delve into the tapestry" in her diary.', lang="en")
    assert hits == []


def test_vi_esl_templates_flag_ai_report_and_spare_human_sample() -> None:
    ai_vi = (FIXTURES_DIR / "vi_report_sample.md").read_text(encoding="utf-8")
    human_vi = (FIXTURES_DIR / "vi_human_sample.md").read_text(encoding="utf-8")
    ai_res = sa.audit_text(ai_vi, lang="vi")
    human_res = sa.audit_text(human_vi, lang="vi")
    assert ai_res["esl_templates"]["count"] >= 3
    assert ai_res["metrics"]["esl_template_per_300w"] > 0
    assert human_res["esl_templates"]["count"] == 0


def test_paragraph_risks_and_flagged_word_pct() -> None:
    ai_vi = (FIXTURES_DIR / "vi_report_sample.md").read_text(encoding="utf-8")
    human_vi = (FIXTURES_DIR / "vi_human_sample.md").read_text(encoding="utf-8")
    ai_en = (FIXTURES_DIR / "ai_essay_sample.md").read_text(encoding="utf-8")
    human_en = (FIXTURES_DIR / "human_essay_sample.md").read_text(encoding="utf-8")

    ai_vi_res = sa.audit_text(ai_vi, lang="vi")
    human_vi_res = sa.audit_text(human_vi, lang="vi")
    ai_en_res = sa.audit_text(ai_en, lang="en")
    human_en_res = sa.audit_text(human_en, lang="en")

    assert ai_vi_res["flagged_word_pct"] > 20.0
    assert any(r["level"] == "HIGH" for r in ai_vi_res["paragraph_risks"])
    assert human_vi_res["flagged_word_pct"] <= 15.0
    assert ai_en_res["flagged_word_pct"] > 20.0
    assert human_en_res["flagged_word_pct"] <= 15.0

    md = sa._format_markdown(ai_vi_res)
    assert "Paragraph Risk Map" in md
    assert "Estimated high-risk prose share:" in md


def test_vi_function_word_cosine_and_clause_depth() -> None:
    vi_human = (FIXTURES_DIR / "vi_human_sample.md").read_text(encoding="utf-8")
    vi_ai = (FIXTURES_DIR / "vi_report_sample.md").read_text(encoding="utf-8")

    self_cmp = sa.audit_text(vi_human, lang="vi", voice_sample=vi_human)
    cross_cmp = sa.audit_text(vi_ai, lang="vi", voice_sample=vi_human)

    assert self_cmp["metrics"]["mean_clause_depth"] > 1.0
    assert self_cmp["voice_comparison"]["function_word_cosine"] == pytest.approx(1.0)
    assert 0.0 < cross_cmp["voice_comparison"]["function_word_cosine"] < 1.0







def test_mtld_does_not_clamp_fractional_factors_below_one() -> None:
    # 120 tokens with high lexical diversity (TTR ~ 0.85 -> 0 < factors < 1.0)
    words = [f"word{i}" for i in range(102)] + [f"word{i}" for i in range(18)]
    mtld = sa._compute_mtld(words)
    assert mtld is not None
    assert mtld > len(words)


def test_vi_nominalisation_is_none_and_renders_na() -> None:
    prose = (
        "Nghiên cứu khảo sát 48 hành khách tại Nhà ga Quốc nội Tân Sơn Nhất năm 2026. "
        "Thời gian chờ trung bình đạt 18,1 phút, vượt ngưỡng 20 phút ở 39,6% lượt đo. "
    ) * 15
    report = sa.audit_text(prose, lang="vi")
    assert report["metrics"]["nominalisation_per_100w"] is None
    md = sa._format_markdown(report)
    assert "Nominalisation/100w: **N/A**" in md


def test_vi_en_dash_in_compound_names_not_flagged_but_em_dash_is() -> None:
    vi_en_dash = "Nghiên cứu thực hiện tại Nhà ga Quốc nội – CHKQT Tân Sơn Nhất và phân tích biến – tổng."
    vi_em_dash = "Kết quả này — dù chỉ trên mẫu nhỏ — vẫn cho thấy sự khác biệt rõ rệt."
    assert not any(t["pattern_id"] == "8" for t in sa.scan_ai_tells(vi_en_dash, lang="vi"))
    assert any(t["pattern_id"] == "8" for t in sa.scan_ai_tells(vi_em_dash, lang="vi"))


def test_toc_references_line_does_not_truncate_body_prose() -> None:
    doc = (
        "MỤC LỤC\n"
        "CHƯƠNG 1. MỞ ĐẦU........9\n"
        "TÀI LIỆU THAM KHẢO (Trình bày theo chuẩn Harvard)........30\n\n"
        "CHƯƠNG 1. MỞ ĐẦU\n"
        "Nghiên cứu đo thời gian chờ tại 14 quầy check-in với mẫu 48 hành khách năm 2026.\n\n"
        "TÀI LIỆU THAM KHẢO\n"
        "IATA 2022, Airport Development Reference Manual.\n"
    )
    prose, _ = sa.extract_qualifying_prose(doc)
    assert "14 quầy check-in" in prose
    assert "Airport Development Reference Manual" not in prose


def test_esl_templates_respect_quoted_protected_zone() -> None:
    text = (
        'Báo cáo trích nguyên văn nhận định cũ: "Trong bối cảnh hiện nay, công nghệ đóng vai trò then chốt." '
        "Tuy nhiên, số liệu đo tại 14 quầy ngày 12/11/2026 cho thấy thời gian chờ giảm 6,2 phút."
    )
    report = sa.audit_text(text, lang="vi")
    assert report["esl_templates"]["count"] == 0
    assert report["paragraph_risks"][0]["templates"] == 0


def test_vi_paragraph_risk_does_not_double_count_tell_and_template() -> None:
    para = (
        "Trong bối cảnh hiện nay, nhóm khảo sát 48 hành khách tại Tân Sơn Nhất năm 2026 "
        "để đo thời gian chờ trung bình 18,1 phút tại 14 quầy mở trong giờ cao điểm sáng "
        "và đối chiếu trực tiếp với ngưỡng 20 phút của IATA."
    )
    ev = sa._paragraph_evidence([para], "vi")
    risks = sa._paragraph_risks([para], ev, "vi")
    # 1 template (+20), not double-counted as tell (+15) -> 20 pts (MODERATE), not 35
    assert risks[0]["templates"] == 1
    assert risks[0]["points"] == 20


def test_v17_flags_sweeping_openers_and_formulaic_synthesis_pivots() -> None:
    prose = (
        "Trong nhiều năm, học sâu chưa vượt qua được GBDT trên dữ liệu bảng cỡ trung bình. "
        "Khắc phục nút thắt này, nhóm tác giả đề xuất nén từng hàng thành vector tóm tắt. "
        "Về phía Prior Labs, phiên bản mới mở rộng lên 100.000 mẫu. "
        "Bước ngoặt thực sự diễn ra vào tháng 1/2025."
    )
    tells = sa.scan_ai_tells(prose, lang="vi")
    by_id = {t["pattern_id"] for t in tells}
    assert "V17" in by_id
    assert "V15" in by_id
    v17_hits = [t for t in tells if t["pattern_id"] == "V17"]
    assert len(v17_hits) >= 3


def test_vi_reasoning_connectives_are_counted() -> None:
    para = (
        "Mặc dù TabPFN-3.5 đạt điểm cao trên TabArena, kết quả tốc độ không ngang bằng "
        "bởi vì phép đo chạy TabPFN trên GPU trong khi XGBoost chạy trên CPU; "
        "do đó chưa đủ để kết luận ưu thế tốc độ trên phần cứng phổ thông."
    )
    ev = sa._paragraph_evidence([para], "vi")
    assert ev[0]["reasoning_connectives"] >= 4


def test_catalog_dump_flagged_on_unreasoned_model_listing() -> None:
    dump_para = (
        "Giai đoạn 2025–2026 chứng kiến nhiều mô hình nền tảng dạng bảng mở rộng đáng kể. "
        "TabPFN-2 (Nature, tháng 1/2025) dừng ở 10.000 hàng và 500 đặc trưng. "
        "TabICL và TabICLv2 nén mỗi hàng thành vector tóm tắt, nâng giới hạn lên 500.000 mẫu "
        "với bộ sinh dữ liệu dạng cây trong tiền huấn luyện. "
        "TabPFN-2.5 (2025) xử lý 100.000 mẫu cùng 2.000 đặc trưng. "
        "TabPFN-3 (tháng 5/2026) hỗ trợ 1 triệu hàng với tối đa 200 đặc trưng. "
        "Trên bảng xếp hạng TabArena (tháng 10/2026), Prior Labs công bố TabPFN-3.5 vượt XGBoost "
        "ở cả phân loại lẫn hồi quy trên cấu hình mặc định và cấu hình tinh chỉnh kết hợp. "
        "LightGBM (Ke et al., 2017) giảm độ phức tạp xuống 20 lần cùng CatBoost trên dữ liệu phân loại."
    )
    ev = sa._paragraph_evidence([dump_para], "vi")
    assert ev[0]["catalog_dump"] is True
    risks = sa._paragraph_risks([dump_para], ev, "vi")
    assert risks[0]["catalog_dump"] is True
    assert risks[0]["points"] >= 20


def test_catalog_dump_not_triggered_on_human_fixtures() -> None:
    for name in ("human_essay_sample.md", "vi_human_sample.md", "golden_essay.md"):
        text = (FIXTURES_DIR / name).read_text(encoding="utf-8")
        report = sa.audit_text(text)
        assert all(not r.get("catalog_dump") for r in report["evidence_density"]), name
        if report["bands"] is not None:
            assert report["bands"]["evidence"]["catalog_dumps"] == 0, name


def test_vi_bilingual_gloss_overload_and_exclusions() -> None:
    packed = (
        "Các mô hình tổ hợp cây quyết định (tree ensembles) gồm Rừng Ngẫu nhiên (Random Forests), "
        "tìm điểm tách nhận biết dữ liệu thưa (sparsity-aware), phác thảo phân vị có trọng số "
        "(weighted quantile sketch) và phân giỏ biểu đồ tần suất (histogram-based) cho kết quả nhanh."
    )
    clean_with_citations = (
        "Nghiên cứu của Chen & Guestrin (2016) cùng Ke et al. (2017) chạy trên (GPU) và (CPU) "
        "cho học trong ngữ cảnh (in-context learning)."
    )
    ev_packed = sa._paragraph_evidence([packed], "vi")
    ev_clean = sa._paragraph_evidence([clean_with_citations], "vi")
    assert ev_packed[0]["bilingual_glosses"] == 5
    assert ev_packed[0]["gloss_overload"] is True
    assert ev_clean[0]["bilingual_glosses"] == 1
    assert ev_clean[0]["gloss_overload"] is False


def test_overloaded_sentences_caught_without_flagging_golden_essay() -> None:
    monster = (
        "XGBoost (Chen & Guestrin, 2016) tích hợp cơ chế chính quy hóa chống quá khớp, "
        "thuật toán tìm điểm tách nhận biết dữ liệu thưa (sparsity-aware), phác thảo phân vị "
        "có trọng số (weighted quantile sketch) cùng tối ưu hóa bộ nhớ đệm; LightGBM (Ke et al., 2017) "
        "lại phân giỏ biểu đồ tần suất giúp tăng tốc hơn 20 lần."
    )
    report = sa.audit_text(monster, lang="vi")
    assert len(report["metrics"]["overloaded_sentences"]) == 1
    assert "Overloaded sentences (1):" in sa._format_markdown(report)

    golden = (FIXTURES_DIR / "golden_essay.md").read_text(encoding="utf-8")
    golden_report = sa.audit_text(golden, lang="en")
    assert golden_report["metrics"]["overloaded_sentences"] == []


def test_v10_and_v14_expanded_vietnamese_fillers() -> None:
    prose = (
        "Có thể thấy rằng mô hình cây vẫn ổn định trên tập cỡ trung bình. "
        "Đặc biệt đáng chú ý là chi phí bộ nhớ tăng nhanh theo số hàng."
    )
    tells = sa.scan_ai_tells(prose, lang="vi")
    by_id = {t["pattern_id"] for t in tells}
    assert {"V10", "V14"}.issubset(by_id)


def test_v17_ignores_directional_ve_phia() -> None:
    prose = (
        "Hành khách di chuyển về phía cổng lên máy bay và hàng chờ kéo dài về phía trái. "
        "Về phía trái có một làn kiểm tra và xe buýt chạy về phía Tân Sơn Nhất."
    )
    v17_hits = [t for t in sa.scan_ai_tells(prose, lang="vi") if t["pattern_id"] == "V17"]
    assert v17_hits == []


def test_vi_gloss_overload_respects_quotes_and_math() -> None:
    quoted = (
        'Tác giả ghi nguyên văn: "tổ hợp cây (tree ensembles), nhận biết dữ liệu thưa '
        '(sparsity-aware), phác thảo phân vị (weighted quantile sketch) và phân giỏ '
        '(histogram-based) hoạt động song song".'
    )
    math_para = (
        "Hàm mục tiêu tính tổng tuyến tính (x + b) cùng trọng số (w + b), "
        "tỷ số chuẩn hóa (a / b) và sai phân (x - y) trên từng vòng lặp."
    )
    ev_quoted = sa._paragraph_evidence([quoted], "vi")[0]
    ev_math = sa._paragraph_evidence([math_para], "vi")[0]
    assert ev_quoted["bilingual_glosses"] == 0
    assert ev_quoted["gloss_overload"] is False
    assert ev_math["bilingual_glosses"] == 0
    assert ev_math["gloss_overload"] is False


def test_catalog_dump_ignores_empirical_field_data_without_citations() -> None:
    field_para = (
        "Đợt đo sáng tháng 3 tại sân bay Tân Sơn Nhất ghi nhận thời gian chờ 18,4 phút ở 14 quầy "
        "với 420 hành khách; tại Nội Bài là 15,2 phút ở 12 quầy với 380 hành khách; tại Đà Nẵng "
        "là 9,6 phút ở 8 quầy với 210 hành khách; tại Cam Ranh là 11,3 phút ở 6 quầy với 165 hành "
        "khách; tại Phú Quốc là 12,8 phút ở 7 quầy với 190 hành khách; tại Cát Bi là 8,1 phút ở 5 "
        "quầy với 130 hành khách. Nhóm thu thập 1.495 lượt đo bằng đồng hồ bấm giờ tại 52 quầy "
        "trong 6 khung giờ cao điểm từ 6 giờ đến 12 giờ, lưu mã chuyến bay, cửa ra máy bay và số "
        "nhân viên trực ở cả 6 nhà ga nội địa."
    )
    ev = sa._paragraph_evidence([field_para], "vi")[0]
    assert ev["words"] >= 100
    assert ev["citations"] == 0
    assert ev["catalog_dump"] is False


def test_catalog_dump_band_score_is_length_normalised() -> None:
    dump_a = (
        "Giai đoạn 2025–2026 chứng kiến nhiều mô hình nền tảng dạng bảng mở rộng đáng kể. "
        "TabPFN-2 (Nature, tháng 1/2025) dừng ở 10.000 hàng và 500 đặc trưng. "
        "TabICL và TabICLv2 nén mỗi hàng thành vector tóm tắt, nâng giới hạn lên 500.000 mẫu "
        "với bộ sinh dữ liệu dạng cây trong tiền huấn luyện. "
        "TabPFN-2.5 (2025) xử lý 100.000 mẫu cùng 2.000 đặc trưng. "
        "TabPFN-3 (tháng 5/2026) hỗ trợ 1 triệu hàng với tối đa 200 đặc trưng. "
        "Trên bảng xếp hạng TabArena (tháng 10/2026), Prior Labs công bố TabPFN-3.5 vượt XGBoost "
        "ở cả phân loại lẫn hồi quy trên cấu hình mặc định và cấu hình tinh chỉnh kết hợp. "
        "LightGBM (Ke et al., 2017) giảm độ phức tạp xuống 20 lần cùng CatBoost trên dữ liệu phân loại."
    )
    dump_b = (
        "Hệ sinh thái học máy dạng bảng tiếp tục phân nhánh mạnh qua các họ kiến trúc mới. "
        "FT-Transformer (Gorishniy et al., 2021) mã hóa từng cột thành token riêng cho lớp chú ý. "
        "SAINT (Somepalli et al., 2021) bổ sung chú ý liên hàng cho tập 60.000 mẫu y tế. "
        "NODE (Popov et al., 2020) dùng cây quyết định khả vi sâu 6 tầng trên 12 tập chuẩn. "
        "TabNet (Arik & Pfister, 2021) chọn đặc trưng tuần tự theo bước trên 8 bộ dữ liệu công nghiệp. "
        "RealMLP (Holzmuller et al., 2024) và TabM (Gorishniy et al., 2025) bổ sung lớp tuyến tính "
        "nhân tử cùng chuẩn hóa số học trên OpenML-CC18 và Grinsztajn (2022) với 45 bộ dữ liệu."
    )
    topics = [
        ("nhà ga T1", "làm thủ tục hành lý", "14,5 phút", "9,2 phút", "4 quầy tự động"),
        ("cảng Hải Phòng", "thông quan container", "3,8 giờ", "2,1 giờ", "6 làn kiểm tra"),
        ("bệnh viện Chợ Rẫy", "tiếp nhận ngoại trú", "22,4 phút", "13,0 phút", "5 bàn phân loại"),
        ("kho Bình Dương", "soạn đơn điện tử", "41 giây", "26 giây", "3 băng chuyền"),
        ("trạm thu phí Long Thành", "qua làn ETC", "6,2 giây", "3,4 giây", "8 đầu đọc mới"),
        ("xưởng may Đồng Nai", "kiểm lỗi đường may", "7,4%", "3,1%", "12 camera quang học"),
        ("ngân hàng chi nhánh Quận 1", "duyệt hồ sơ vay", "48 giờ", "19 giờ", "2 vòng rà soát"),
        ("trường đại học Thủ Đức", "đăng ký tín chỉ", "18 phút", "4 phút", "3 máy chủ dự phòng"),
        ("nhà máy sữa Củ Chi", "đóng gói tiệt trùng", "11,2 phút", "6,5 phút", "4 dây chuyền"),
        ("bến xe Miền Đông", "xuất bến giờ cao điểm", "16 phút", "8 phút", "5 cổng điện tử"),
        ("trung tâm dữ liệu Hòa Lạc", "khôi phục bản sao lưu", "54 phút", "17 phút", "6 ổ NVMe"),
        ("phòng xét nghiệm Cần Thơ", "trả kết quả sinh hóa", "95 phút", "42 phút", "2 máy ly tâm"),
        ("tuyến buýt số 19", "giãn cách chuyến sáng", "15 phút", "9 phút", "7 xe điện"),
        ("nông trại Lâm Đồng", "tưới nhỏ giọt tự động", "420 lít", "275 lít", "9 cảm biến ẩm"),
        ("siêu thị Gò Vấp", "thanh toán cuối tuần", "11,8 phút", "5,6 phút", "6 máy tự quét"),
        ("bưu cục Đà Nẵng", "phân loại bưu kiện", "32 phút", "14 phút", "4 băng tải chia chọn"),
        ("xưởng lắp ráp Bắc Ninh", "hiệu chuẩn bo mạch", "88 giây", "49 giây", "5 khung đo"),
        ("trạm y tế Cao Lãnh", "đối soát hồ sơ tiêm", "19 phút", "7 phút", "3 máy quét mã"),
        ("công ty điện lực Huế", "xử lý sự cố hạ thế", "64 phút", "28 phút", "4 tổ trực lưu động"),
        ("thư viện Quốc gia", "mượn trả sách tự động", "9,4 phút", "2,8 phút", "5 ki-ốt RFID"),
        ("cơ sở chế biến Cà Mau", "cấp đông tôm xuất khẩu", "38 phút", "24 phút", "3 hầm gió"),
        ("phòng công chứng Quận 3", "trả hồ sơ nhà đất", "72 phút", "31 phút", "4 bàn tiếp dân"),
        ("trung tâm đăng kiểm Nha Trang", "kiểm định xe tải", "52 phút", "29 phút", "2 dây chuyền mới"),
    ]
    clean_paras = [
        f"Tại {loc}, nhóm ghi nhận quy trình {task} giảm trung vị từ {before} xuống {after} "
        f"sau khi triển khai {tool} trong đợt theo dõi 300 lượt thực tế."
        for loc, task, before, after, tool in topics
    ]
    short_doc = "\n\n".join([dump_a, dump_b] + clean_paras[:2])
    long_doc = "\n\n".join([dump_a, dump_b] + clean_paras)
    short_report = sa.audit_text(short_doc, lang="vi")
    long_report = sa.audit_text(long_doc, lang="vi")
    assert short_report["bands"]["evidence"]["starved_paragraphs"] == 0
    assert long_report["bands"]["evidence"]["starved_paragraphs"] == 0
    assert short_report["bands"]["evidence"]["catalog_dumps"] == 2
    assert long_report["bands"]["evidence"]["catalog_dumps"] == 2
    assert long_report["bands"]["evidence"]["points"] < short_report["bands"]["evidence"]["points"]
    assert short_report["bands"]["evidence"]["level"] == "MODERATE"
    assert long_report["bands"]["evidence"]["level"] == "LOW"


def test_hygiene_skips_phd_and_vi_dash_rate_exempts_en_dash() -> None:
    issues = sa.scan_hygiene_issues("Dr. Nguyen (Ph.D., 2024) reviewed the draft.")
    assert issues == []
    vi = "Học trong ngữ cảnh – ICL và tuyến Đà Nẵng – Hội An chạy trên 12 máy chủ."
    assert sa.audit_text(vi, lang="vi")["metrics"]["em_dash_per_100w"] == 0.0
