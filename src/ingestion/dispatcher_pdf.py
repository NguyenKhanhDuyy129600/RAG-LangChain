from presidio_analyzer import AnalyzerEngine
from ingestion.normalized_document import NormalizedDocument
import os

os.environ.setdefault("TORCHDYNAMO_DISABLE", "1")
os.environ.setdefault("TORCH_COMPILE_DISABLE", "1")
# from presidio_analyzer.predefined_recognizers import PhoneRecognizer
from dataclasses import dataclass
from pathlib import Path
from datetime import date
from collections import Counter
   
import pymupdf
import pymupdf4llm

from docling.document_converter import DocumentConverter
from ingestion.pii.pii_validator import validate_candidate
from ingestion.ocr import ocr_scan
from ingestion.pii.pii_analyzer import analyze_pii, configure_analyzer
from ingestion.quality import IngestMetadata, quality_check
from ingestion.common import (
    cal_md,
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
    "CREDIT_CARD",
}

# SoT clinic public contacts — compare bằng dạng chuẩn hóa, không so raw span.
PUBLIC_HOTLINES = {"1800.0000", "1900.8811"}
PUBLIC_EMAILS = {"support@clinic.example.org"}


def _phone_digits(value: str) -> str:
    return "".join(ch for ch in value if ch.isdigit())


PUBLIC_HOTLINE_DIGITS = {
    _phone_digits(item) for item in PUBLIC_HOTLINES
}
PUBLIC_EMAILS_NORMALIZED = {
    item.strip().lower() for item in PUBLIC_EMAILS
}


def _is_public_allowlisted(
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
    mapping_key: Path | None = None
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
) -> NormalizedDocument:

        result = converter.convert(
            path,
            page_range=(page_num + 1, page_num + 1),
        )

        markdown = result.document.export_to_markdown()

        return NormalizedDocument(
            markdown, str(path), page_num, "docling"  
        )


def pymupdf4llm_to_document(
    path: Path,
    page_num: int,
) -> NormalizedDocument:
    raw = pymupdf4llm.to_markdown(
        str(path),
        pages=[page_num],
    )
    if not isinstance(raw, str):
        raise TypeError(
            f"pymupdf4llm returned {type(raw).__name__}, expected str"
        )
    return NormalizedDocument(
        raw, str(path), page_num, "pymupdf4llm"
    )


def pii_skip_result(
    text: str,
    path: Path,
    species: str,
    tier: str,
    cost: str,
    page_num: int,
    analyzer,
    pii_types,
) -> DispatcherResult | None:

    entities = analyze_pii(text, analyzer, list(PII_TYPES))

    blocked_entities = []

    for entity in entities:
        if entity.entity_type not in pii_types:
            continue
        print(
            "Type:", entity.entity_type,
            "Score:", entity.score,
            "Detected:", repr(text[entity.start:entity.end])
        )
        detected = text[entity.start:entity.end]
        validation = validate_candidate(text, entity)

        if validation is not None:
            print(
                "Validation:",
                entity.entity_type,
                validation.status,
                validation.detail,
                validation.reason,
            )
        else:
            print("Validation: NOT_SUPPORTED", entity.entity_type)

        if _is_public_allowlisted(
            entity.entity_type,
            detected,
            validation,
        ):
            continue

        blocked_entities.append(entity)

    if blocked_entities:
        return DispatcherResult(
            path.name,
            f"page-{page_num}",
            species,
            tier,
            False,
            None,
            "pii",
            cost
        )

    return None


# =========================================================
# DISPATCHER — XỬ LÝ MỘT TRANG
# =========================================================

def dispatch_pdf(
    species: str,
    path: Path,
    page_num: int,
    converter: DocumentConverter,
    pii_types,
    analyzer,
) -> DispatcherResult:

    unit = f"page-{page_num}"

    # -------------------------
    # BROKEN
    # -------------------------

    if species == "broken":
        return DispatcherResult(
            path.name, unit, species,
            "T0", False, None,
            "broken", "FREE/<10ms",
        )

    # -------------------------
    # FORM
    # -------------------------

    if species == "form":
        return DispatcherResult(
            path.name, unit, species,
            "T0", False, None,
            "form", "FREE/<10ms",
        )

    # -------------------------
    # SCAN
    # -------------------------

    if species == "scan":
        scan_content = ocr_scan(path, page_num, converter)
        nfc = scan_content.text

        if not nfc.strip():
            return DispatcherResult(
                path.name, unit, species,
                "T2", False, None,
                "ocr-empty", "FREE/sec",
            )

        blocked = pii_skip_result(
            nfc, path, species, "T2",
            "FREE/sec", page_num, analyzer, pii_types,
        )

        if blocked is not None:
            return blocked

        if not quality_check(nfc, 20, 0.1):
            return DispatcherResult(
                path.name, unit, species,
                "T2", False, None,
                "quality", "FREE/sec",
            )

        meta = IngestMetadata(
            source=path.name,
            unit=unit,
            tier="T2",
            species=species,
            section="body",
            ingest_date=date.today(),
            pii_ok=True,
        )

        return DispatcherResult(
            path.name, unit, species,
            "T2", True, scan_content,
            None, "FREE/sec",
            metadata=meta,
        )

    # -------------------------
    # DIGITAL
    # -------------------------

    if species == "digital":

        # PDF có bảng -> Docling
        if has_tables(path, page_num):
            document = docling_to_markdown(
                path, page_num, converter
            )
            t2_md = document.text
            if not gate_markdown(t2_md):
                return DispatcherResult(
                    path.name, unit, species,
                    "T3", False, None,
                    "paid-stub", "PAID-stub",
                )

            blocked = pii_skip_result(
                t2_md, path, species, "T2",
                "FREE/sec", page_num, analyzer, pii_types,
            )

            if blocked is not None:
                return blocked

            if not quality_check(t2_md, 20, 0.1):
                return DispatcherResult(
                    path.name, unit, species,
                    "T2", False, None,
                    "quality", "FREE/sec",
                )

            meta = IngestMetadata(
                source=path.name,
                unit=unit,
                tier="T2",
                species=species,
                section="body",
                ingest_date=date.today(),
                pii_ok=True,
            )

            return DispatcherResult(
                path.name, unit, species,
                "T2", True, document,
                None, "FREE/sec",
                metadata=meta,
            )

        # Không có bảng -> PyMuPDF4LLM
        document = pymupdf4llm_to_document(path, page_num)
        t1_md = document.text

        if gate_markdown(t1_md):

            blocked = pii_skip_result(
                t1_md, path, species, "T1",
                "FREE/ms", page_num, analyzer, pii_types,
            )

            if blocked is not None:
                return blocked

            if not quality_check(t1_md, 20, 0.1):
                return DispatcherResult(
                    path.name, unit, species,
                    "T1", False, None,
                    "quality", "FREE/ms",
                )

            meta = IngestMetadata(
                source=path.name,
                unit=unit,
                tier="T1",
                species=species,
                section="body",
                ingest_date=date.today(),
                pii_ok=True,
            )

            return DispatcherResult(
                path.name, unit, species,
                "T1", True, document,
                None, "FREE/ms",
                metadata=meta,
            )

        # T1 không đạt -> fallback Docling
        document = docling_to_markdown(
            path, page_num, converter
        )
        t2_md = document.text
        if gate_markdown(t2_md):

            blocked = pii_skip_result(
                t2_md, path, species, "T2",
                "FREE/sec", page_num, analyzer, pii_types,
            )

            if blocked is not None:
                return blocked

            if not quality_check(t2_md, 20, 0.1):
                return DispatcherResult(
                    path.name, unit, species,
                    "T2", False, None,
                    "quality", "FREE/sec",
                )

            meta = IngestMetadata(
                source=path.name,
                unit=unit,
                tier="T2",
                species=species,
                section="body",
                ingest_date=date.today(),
                pii_ok=True,
            )

            return DispatcherResult(
                path.name, unit, species,
                "T2", True, document,
                None, "FREE/sec",
                metadata=meta,
            )

        return DispatcherResult(
            path.name, unit, species,
            "T3", False, None,
            "paid-stub", "PAID-stub",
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
) -> list[dict]:

    rows = []
    contents = []

    # Đường dẫn Markdown đầu ra của PDF này
    md_path = cal_md(file_path)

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
                    )
                    print(
                        file_path.name,
                        result.unit,
                        "status:", "PASS" if result.ok else "SKIP",
                        "reason:", result.skip_reason,
                        "tier:", result.tier
                    )

                    # Chỉ gom trang đã PASS
                    if result.ok and result.document:
                        contents.append(
                            f"<!-- page-{page_num} -->\n\n"
                            f"{result.document.text}"
                        )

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

    elif md_path.exists():
        # Xóa output cũ nếu không có trang PASS
        md_path.unlink()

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
    run_batch(folder=INPUT_DIR, pii_types=PII_TYPES, converter=converter, analyzer=analyzer)
    print("Starting P2 ingestion batch...")
