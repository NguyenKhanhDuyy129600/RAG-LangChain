from presidio_analyzer import AnalyzerEngine
from ingestion.normalized_document import NormalizedDocument
import os

os.environ.setdefault("TORCHDYNAMO_DISABLE", "1")
os.environ.setdefault("TORCH_COMPILE_DISABLE", "1")
# from presidio_analyzer.predefined_recognizers import PhoneRecognizer
from dataclasses import dataclass, replace
from pathlib import Path
from datetime import date
from collections import Counter
import json
   
import pymupdf
import pymupdf4llm

from docling.document_converter import DocumentConverter
from table_stitcher import stitch_tables
from ingestion.pii.validator import validate_candidate
from ingestion.ocr import ocr_scan
from ingestion.pii.analyzer import analyze_pii, configure_analyzer
from ingestion.pii.mapping import TokenMappingStore
from ingestion.pii.pipeline import process_pii_document
from ingestion.quality import IngestMetadata, quality_check
from ingestion.common import (
    cal_md,
    cal_pages_json,
    write_md_file,
    gate_markdown,
    has_tables,
)


# =========================================================
# CONFIG
# =========================================================

INPUT_DIR = Path("data/raw-intergration")
REPORT_DIR = Path("data/reports")

PII_TYPES = {
    "PHONE_NUMBER",
    "EMAIL_ADDRESS",
    "PERSON",
    "ADDRESS",
}

# SoT clinic public contacts — compare bằng dạng chuẩn hóa, không so raw span.
PUBLIC_HOTLINES = {
    "1800.0000",
    "1900.8811",
    "0972.411.411",
    "1900.7141",
    "028.7307.7141",
    "02873077141",
}
PUBLIC_EMAILS = {
    "support@clinic.example.org",
    "nhakhoadongnam@gmail.com",
}


def _phone_digits(value: str) -> str:
    return "".join(ch for ch in value if ch.isdigit())


PUBLIC_HOTLINE_DIGITS = {
    _phone_digits(item) for item in PUBLIC_HOTLINES
}
PUBLIC_EMAILS_NORMALIZED = {
    item.strip().lower() for item in PUBLIC_EMAILS
}


def _is_public_data_allowlisted(
    entity_type: str,
    detected: str,
    validation,
) -> bool:
    if entity_type == "PHONE_NUMBER":
        candidates = {_phone_digits(detected)}
        if validation is not None and validation.normalized:
            candidates.add(_phone_digits(validation.normalized))
        return bool(candidates & PUBLIC_HOTLINE_DIGITS)

    if entity_type == "EMAIL_ADDRESS":
        candidates = {detected.strip().lower()}
        if validation is not None and validation.normalized:
            candidates.add(validation.normalized.strip().lower())
        return bool(candidates & PUBLIC_EMAILS_NORMALIZED)

    return False


# =========================================================
# RESULT MODEL
# =========================================================

@dataclass
class DispatcherResult:
    source: str
    unit: str
    species: str
    tier: str
    ok: bool
    document: NormalizedDocument | None
    skip_reason: str | None
    cost: str
    has_pii: bool = False
    mapping_key: str | None = None
    metadata: IngestMetadata | None = None


# =========================================================
# CLASSIFICATION
# =========================================================

def list_pdf(path: Path) -> list[Path]:
    return sorted(path.glob("*.pdf"))


def classify_page(page) -> str:
    widgets = page.widgets()

    if widgets is not None and next(widgets, None) is not None:
        return "form"

    text = page.get_text().strip()
    images = page.get_images()

    if not text and images:
        return "scan"

    if not text and not images:
        return "broken"

    return "digital"


# =========================================================
# PARSER HELPERS
# =========================================================

def docling_to_markdown(
    path: Path,
    page_num: int,
    converter: DocumentConverter,
    *,
    stitch: bool = False,
) -> NormalizedDocument:
    if stitch:
        # Cả PDF rồi stitch — page_range 1 trang thì không có gì để ghép
        doc = stitch_tables(converter.convert(path).document)
    else:
        doc = converter.convert(
            path,
            page_range=(page_num + 1, page_num + 1),
        ).document

    return NormalizedDocument(
        doc.export_to_markdown(), str(path), page_num, "docling"
    )


def pymupdf4llm_to_document(
    path: Path,
    page_num: int,
) -> NormalizedDocument:
    markdown = pymupdf4llm.to_markdown(
        str(path),
        pages=[page_num],
    )
    if not isinstance(markdown, str):
        raise TypeError(
            f"pymupdf4llm returned {type(markdown).__name__}, expected str"
        )
    return NormalizedDocument(
        markdown, str(path), page_num, "pymupdf4llm"
    )


def skip_result(
    path: Path,
    page_num: int,
    species: str,
    tier: str,
    reason: str,
    cost: str,
    *,
    has_pii: bool = False,
    mapping_key: str | None = None,
    metadata: IngestMetadata | None = None,
) -> DispatcherResult:
    return DispatcherResult(
        source=path.name,
        unit=f"page-{page_num}",
        species=species,
        tier=tier,
        ok=False,
        document=None,
        skip_reason=reason,
        cost=cost,
        has_pii=has_pii,
        mapping_key=mapping_key,
        metadata=metadata,
    )


def ok_result(
    path: Path,
    page_num: int,
    species: str,
    tier: str,
    document: NormalizedDocument,
    cost: str,
    metadata: IngestMetadata,
    *,
    has_pii: bool = False,
    mapping_key: str | None = None,
) -> DispatcherResult:
    return DispatcherResult(
        source=path.name,
        unit=f"page-{page_num}",
        species=species,
        tier=tier,
        ok=True,
        document=document,
        skip_reason=None,
        cost=cost,
        has_pii=has_pii,
        mapping_key=mapping_key if mapping_key is not None else metadata.mapping_key,
        metadata=metadata,
    )


# def pii_skipped(
#     text: str,
#     path: Path,
#     species: str,
#     tier: str,
#     cost: str,
#     page_num: int,
#     analyzer,
#     pii_types,
# ) -> DispatcherResult | None:

#     candidates = analyze_pii(text, analyzer, list(PII_TYPES))

#     blocked_entities = []

#     for candidate in candidates:
#         if candidate.entity_type not in pii_types:
#             continue
#         print(
#             "Type:", candidate.entity_type,
#             "Score:", candidate.score,
#             "Detected:", repr(text[candidate.start:candidate.end])
#         )
#         detected = text[candidate.start:candidate.end]
#         validation = validate_candidate(text, candidate)

#         if validation is not None:
#             print(
#                 "Validation:",
#                 candidate.entity_type,
#                 validation.status,
#                 validation.detail,
#                 validation.reason,
#             )
#         else:
#             print("Validation: NOT_SUPPORTED", candidate.entity_type)

#         if _is_public_data_allowlisted(
#             candidate.entity_type,
#             detected,
#             validation,
#         ):
#             continue

#         blocked_entities.append(candidate)

#     if blocked_entities:
#         return skip_result(
#             path, page_num, species, tier, "pii", cost,
#         )

#     return None


def accept_parsed_page(
    document: NormalizedDocument,
    path: Path,
    page_num: int,
    species: str,
    tier: str,
    cost: str,
    analyzer,
    pii_types,
    store: TokenMappingStore,
) -> DispatcherResult:
    if document.document_type is None:
        document = replace(document, document_type="clinic_booking")

    pii = process_pii_document(document, analyzer, store, pii_types)

    if pii.review_required:
        return skip_result(
            path,
            page_num,
            species,
            tier,
            pii.reason or "pii",
            cost,
            has_pii=True,
        )

    if pii.document is None:
        return skip_result(
            path, page_num, species, tier, "pii", cost, has_pii=pii.has_pii,
        )

    if not quality_check(pii.document.text, 20, 0.1):
        return skip_result(
            path, page_num, species, tier, "quality", cost,
            has_pii=pii.has_pii,
            mapping_key=pii.mapping_key,
        )

    meta = IngestMetadata(
        source=path.name,
        unit=f"page-{page_num}",
        tier=tier,
        species=species,
        section="body",
        ingest_date=date.today(),
        pii_ok=True,
        mapping_key=pii.mapping_key,
    )
    return ok_result(
        path,
        page_num,
        species,
        tier,
        pii.document,
        cost,
        meta,
        has_pii=pii.has_pii,
        mapping_key=pii.mapping_key,
    )


# =========================================================
# DISPATCHER — XỬ LÝ MỘT TRANG
# =========================================================

def dispatch_scan(
    path: Path,
    page_num: int,
    converter: DocumentConverter,
    pii_types,
    analyzer,
    store: TokenMappingStore,
) -> DispatcherResult:
    scan_content = ocr_scan(path, page_num, converter)

    if not scan_content.text.strip():
        return skip_result(
            path, page_num, "scan", "T2", "ocr-empty", "FREE/sec",
        )

    return accept_parsed_page(
        scan_content,
        path,
        page_num,
        "scan",
        "T2",
        "FREE/sec",
        analyzer,
        pii_types,
        store,
    )


def dispatch_digital(
    path: Path,
    page_num: int,
    converter: DocumentConverter,
    pii_types,
    analyzer,
    store: TokenMappingStore,
) -> DispatcherResult:
    # PDF có bảng -> Docling + table-stitcher (multi-page)
    if has_tables(path, page_num):
        document = docling_to_markdown(
            path, page_num, converter, stitch=True
        )
        if not gate_markdown(document.text):
            return skip_result(
                path, page_num, "digital", "T3", "paid-stub", "PAID-stub",
            )
        return accept_parsed_page(
            document,
            path,
            page_num,
            "digital",
            "T2",
            "FREE/sec",
            analyzer,
            pii_types,
            store,
        )

    # Không có bảng -> PyMuPDF4LLM
    document = pymupdf4llm_to_document(path, page_num)
    if gate_markdown(document.text):
        return accept_parsed_page(
            document,
            path,
            page_num,
            "digital",
            "T1",
            "FREE/ms",
            analyzer,
            pii_types,
            store,
        )

    # T1 không đạt -> fallback Docling
    document = docling_to_markdown(path, page_num, converter)
    if gate_markdown(document.text):
        return accept_parsed_page(
            document,
            path,
            page_num,
            "digital",
            "T2",
            "FREE/sec",
            analyzer,
            pii_types,
            store,
        )

    return skip_result(
        path, page_num, "digital", "T3", "paid-stub", "PAID-stub",
    )


def dispatch_pdf(
    species: str,
    path: Path,
    page_num: int,
    converter: DocumentConverter,
    pii_types,
    analyzer,
    store: TokenMappingStore,
) -> DispatcherResult:
    if species == "broken":
        return skip_result(
            path, page_num, species, "T0", "broken", "FREE/<10ms",
        )

    if species == "form":
        return skip_result(
            path, page_num, species, "T0", "form", "FREE/<10ms",
        )

    if species == "scan":
        return dispatch_scan(
            path, page_num, converter, pii_types, analyzer, store,
        )

    if species == "digital":
        return dispatch_digital(
            path, page_num, converter, pii_types, analyzer, store,
        )

    raise ValueError(f"Unsupported species: {species}")


# =========================================================
# REPORT HELPERS
# =========================================================

def md_safe(value) -> str:
    """Escape giá trị để không phá bảng Markdown."""
    if value is None:
        return "-"
    return str(value).replace("|", "\\|").replace("\n", " ")


def write_ledger_report(
    file_path: Path,
    rows: list[dict],
) -> None:

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report_path = (
        REPORT_DIR / f"{file_path.stem}_ledger.md"
    )

    lines = [
        f"# Ingestion Ledger — {file_path.name}",
        "",
        "| Unit | Species | Tier | Status | Reason | Cost |",
        "|---|---|---|---|---|---|",
    ]

    for row in rows:
        lines.append(
            f"| {md_safe(row['unit'])} "
            f"| {md_safe(row['species'])} "
            f"| {md_safe(row['tier'])} "
            f"| {md_safe(row['status'])} "
            f"| {md_safe(row['skip_reason'])} "
            f"| {md_safe(row['cost'])} |"
        )

    counts = Counter(row["status"] for row in rows)

    lines.extend([
        "",
        "## Summary",
        "",
        f"- Total units: {len(rows)}",
        f"- PASS: {counts['PASS']}",
        f"- SKIP: {counts['SKIP']}",
        f"- ERROR: {counts['ERROR']}",
        f"- UNSUPPORTED: {counts['UNSUPPORTED']}",
        "",
    ])

    report_path.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )


def make_error_row(
    unit: str,
    error_name: str,
) -> dict:
    return {
        "unit": unit,
        "species": "unknown",
        "tier": "-",
        "ok": False,
        "status": "ERROR",
        "cost": "-",
        "skip_reason": error_name,
    }


# =========================================================
# BUILD LEDGER — XỬ LÝ MỘT FILE PDF
# =========================================================

def build_ledger(
    file_path: Path,
    pii_types,
    converter,
    analyzer,
    store: TokenMappingStore,
) -> list[dict]:

    rows = []
    contents = []
    pages = []

    # Đường dẫn Markdown đầu ra của PDF này
    md_path = cal_md(file_path)
    pages_path = cal_pages_json(file_path)

    try:
        with pymupdf.open(file_path) as doc:

            total_page = doc.page_count

            if total_page == 0:
                rows.append(
                    make_error_row("-", "empty-pdf")
                )

            for page_num in range(total_page):

                try:
                    species = classify_page(
                        doc[page_num]
                    )

                    result = dispatch_pdf(
                        species=species,
                        analyzer=analyzer,
                        page_num=page_num,
                        path=file_path,
                        pii_types=pii_types,
                        converter=converter,
                        store=store,
                    )
                    print(
                        file_path.name,
                        result.unit,
                        "status:", "PASS" if result.ok else "SKIP",
                        "reason:", result.skip_reason,
                        "tier:", result.tier
                    )

                    # Chỉ gom trang đã PASS — giữ cấu trúc trước index
                    if result.ok and result.document:
                        contents.append(
                            f"<!-- page-{page_num} -->\n\n"
                            f"{result.document.text}"
                        )
                        pages.append({
                            "text": result.document.text,
                            "metadata": {
                                "source": result.source,
                                "page": page_num,
                                "mapping_key": result.mapping_key,
                            },
                        })

                    rows.append({
                        "unit": result.unit,
                        "species": result.species,
                        "tier": result.tier,
                        "ok": result.ok,
                        "status": (
                            "PASS" if result.ok else "SKIP"
                        ),
                        "cost": result.cost,
                        "skip_reason": result.skip_reason,
                        "mapping_key": result.mapping_key,
                        "has_pii": result.has_pii,
                    })

                except Exception as e:
                    # Một trang lỗi không làm dừng PDF
                    rows.append(
                        make_error_row(
                            f"page-{page_num}",
                            type(e).__name__,
                        )
                    )

    except Exception as e:
        # PDF hỏng, không mở được
        rows.append(
            make_error_row(
                "-",
                type(e).__name__,
            )
        )

    # -------------------------
    # GHI MARKDOWN NỘI DUNG
    # -------------------------

    if contents:
        write_md_file(
            md_path,
            "\n\n---\n\n".join(contents),
        )
        pages_path.parent.mkdir(parents=True, exist_ok=True)
        pages_path.write_text(
            json.dumps(pages, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    else:
        if md_path.exists():
            # Xóa output cũ nếu không có trang PASS
            md_path.unlink()
        if pages_path.exists():
            pages_path.unlink()

    # -------------------------
    # GHI LEDGER
    # -------------------------

    write_ledger_report(file_path, rows)

    return rows


# =========================================================
# BATCH — XỬ LÝ TOÀN BỘ FOLDER
# =========================================================

def run_batch(
    folder: Path,
    pii_types,
    converter,
    analyzer,
    store: TokenMappingStore,
) -> None:

    if not folder.is_dir():
        raise FileNotFoundError(
            f"Không tìm thấy folder: {folder}"
        )

    all_rows = []
    file_summaries = []

    files = sorted(
        p for p in folder.iterdir()
        if p.is_file()
    )

    for file_path in files:

        print(f"\nĐang xử lý: {file_path.name}")

        if file_path.suffix.lower() != ".pdf":

            rows = [{
                "unit": "-",
                "species": "unsupported",
                "tier": "-",
                "ok": False,
                "status": "UNSUPPORTED",
                "cost": "-",
                "skip_reason": "not-pdf",
            }]

            write_ledger_report(file_path, rows)

        else:
            rows = build_ledger(
                file_path,
                pii_types,
                converter,
                analyzer,
                store,
            )

        counts = Counter(
            row["status"] for row in rows
        )

        file_summaries.append({
            "file": file_path.name,
            "pass": counts["PASS"],
            "skip": counts["SKIP"],
            "error": counts["ERROR"],
            "unsupported": counts["UNSUPPORTED"],
        })

        for row in rows:
            all_rows.append({
                "file": file_path.name,
                **row,
            })

        print(
            f"PASS={counts['PASS']} | "
            f"SKIP={counts['SKIP']} | "
            f"ERROR={counts['ERROR']} | "
            f"UNSUPPORTED={counts['UNSUPPORTED']}"
        )

    # -------------------------
    # BATCH REPORT
    # -------------------------

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report_path = REPORT_DIR / "P2_batch_report.md"

    lines = [
        "# P2 — Batch Ingestion Report",
        "",
        f"- Input folder: `{folder}`",
        f"- Total files: {len(files)}",
        "",
        "## File Summary",
        "",
        "| File | PASS | SKIP | ERROR | UNSUPPORTED |",
        "|---|---:|---:|---:|---:|",
    ]

    for item in file_summaries:
        lines.append(
            f"| {md_safe(item['file'])} "
            f"| {item['pass']} "
            f"| {item['skip']} "
            f"| {item['error']} "
            f"| {item['unsupported']} |"
        )

    totals = Counter(
        row["status"] for row in all_rows
    )

    lines.extend([
        "",
        "## Total Summary",
        "",
        f"- PASS: {totals['PASS']}",
        f"- SKIP: {totals['SKIP']}",
        f"- ERROR: {totals['ERROR']}",
        f"- UNSUPPORTED: {totals['UNSUPPORTED']}",
        "",
        "> PASS/SKIP/ERROR tính theo trang PDF; "
        "UNSUPPORTED tính theo file.",
        "",
    ])

    report_path.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    print(f"\nBatch report: {report_path}")
# =========================================================
# MAIN
# =========================================================

if __name__ == "__main__":
    analyzer = configure_analyzer(AnalyzerEngine())
    converter = DocumentConverter()
    store = TokenMappingStore(Path("data/private/pii_mapping"))
    run_batch(
        folder=INPUT_DIR,
        pii_types=PII_TYPES,
        converter=converter,
        analyzer=analyzer,
        store=store,
    )
    print("Starting P2 ingestion batch...")
