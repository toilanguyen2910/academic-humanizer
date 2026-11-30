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
    assert result["risk_level"] == "LOW"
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
    assert "Phantom, 2025" in res["missing_in_references"]
    assert not any(x == "2024" for x in res["missing_in_references"])
    assert "[3]" in res["uncited_references"]
    assert sa.audit_citations("No bibliography here (Smith, 2024) and (2024).") == {
        "missing_in_references": [],
        "uncited_references": [],
    }


def test_punctuation_entropy_zero_on_empty_or_plain_words() -> None:
    assert sa._punctuation_entropy("") == 0.0
    assert sa._punctuation_entropy("Words without punctuation") == 0.0
    assert sa._punctuation_entropy("Wait: really? Yes, indeed; three items.") > 1.2


def test_vietnamese_v13_to_v15_flags_cliches_preserves_tech_terms() -> None:
    cliche_text = (
        "Giải pháp này được xem là bước đột phá đánh dấu bước ngoặt và mở ra kỷ nguyên mới. "
        "Chuyên gia cho rằng mô hình này là một trong những công cụ tốt nhất, qua đó khẳng định tương lai tươi sáng."
    )
    tech_text = (
        "Nhóm tiến hành tối ưu hóa thuật toán sắp xếp và triển khai hệ thống trên máy chủ Apache "
        "nhằm nâng cao tốc độ phản hồi truy vấn."
    )
    cliche_ids = {t["pattern_id"] for t in sa.scan_ai_tells(cliche_text, lang="vi")}
    assert {"V13", "V14", "V15"}.issubset(cliche_ids)
    assert sa.scan_ai_tells(tech_text, lang="vi") == []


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
    assert len(tells) == 2
    assert all(t["pattern_id"] == "8" for t in tells)




