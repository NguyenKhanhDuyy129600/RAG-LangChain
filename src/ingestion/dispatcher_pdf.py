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
from typing import Any, Literal
   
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
    write_md_file,
    gate_markdown,
    has_tables,
)
from ingestion.bundle import PageModel, bundle_path, load_bundle, new_bundle, save_bundle
from ingestion.config import Settings


# =========================================================
# CONFIG
# =========================================================

REPORT_DIR = Path("data/reports")

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCES = {
    "public": _PROJECT_ROOT / "data/public/exports",
    "private": _PROJECT_ROOT / "data/private/exports",
}

PII_TYPES = {
    "PHONE_NUMBER",
    "EMAIL_ADDRESS",
    "PERSON",
    "ADDRESS",
}

# SoT for public clinic contacts; compare normalized forms, not raw spans.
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
        # Stitching requires the whole PDF; a one-page range has nothing to merge.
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


def llamaparse_page(
    path: Path,
    page_num: int,
    *,
    tier: str = "agentic",
    timeout_s: int = 180,
) -> NormalizedDocument | None:
    """T3 — paid fallback: run LlamaParse on a single page.

    Extracts the page to a temporary PDF (avoids parsing the whole file and
    wasting credits), uploads it, polls the parse job, and returns markdown.
    Returns None when the API key is missing, an error occurs, or the job
    times out; callers should fall back to skip.
    """
    if not Settings.LLAMA_CLOUD_API_KEY:
        return None

    import tempfile
    import time

    from llama_cloud.client import LlamaCloud

    # Extract one page to a temporary PDF file.
    tmp_path: Path | None = None
    try:
        with pymupdf.open(path) as doc:
            if page_num >= doc.page_count:
                return None
            tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
            tmp_path = Path(tmp.name)
            tmp.close()
            # pymupdf stubs may miss insert_pdf/save; keep the single-doc object Any.
            single: Any = pymupdf.open()
            try:
                single.insert_pdf(doc, from_page=page_num, to_page=page_num)
                single.save(tmp_path)
            finally:
                single.close()

        client = LlamaCloud(token=Settings.LLAMA_CLOUD_API_KEY)
        with open(tmp_path, "rb") as fh:
            uploaded = client.files.upload_file(upload_file=fh)

        job = client.v_2.parse_file(
            file_id=uploaded.id,
            tier=tier,  # type: ignore[arg-type]
            version="latest",
        )

        deadline = time.time() + timeout_s
        while time.time() < deadline:
            # expand='markdown' -> result.markdown is MarkdownResult{pages:[{markdown}]}.
            result = client.v_2.get_parse_job(job.id, expand="markdown")
            status = str(getattr(result.job, "status", "")).upper()
            if "COMPLETED" in status or "SUCCESS" in status:
                md_result = getattr(result, "markdown", None)
                pages = getattr(md_result, "pages", None) or []
                parts = []
                for p in pages:
                    text = getattr(p, "markdown", None)
                    if text is None and hasattr(p, "dict"):
                        text = p.dict().get("markdown")
                    if text:
                        parts.append(text)
                markdown = "\n\n".join(parts)
                if markdown.strip():
                    return NormalizedDocument(
                        markdown, str(path), page_num, "llamaparse"
                    )
                return None
            if "ERROR" in status or "FAILED" in status or "CANCELLED" in status:
                return None
            time.sleep(3)
        return None
    except Exception as e:
        print(f"T3 LlamaParse failed for page-{page_num} {path.name}: {e}")
        return None
    finally:
        if tmp_path and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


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

def accept_parsed_page(
    document: NormalizedDocument,
    path: Path,
    page_num: int,
    species: str,
    tier: str,
    cost: str,
    analyzer,
    pii_types,
    store: TokenMappingStore | None,
    *,
    public: bool = False,
    internal: bool = False,
) -> DispatcherResult:
    if document.document_type is None:
        document = replace(document, document_type="clinic_booking")

    if public or internal:
        # Public marketing and internal docs have no PII; skip PII processing
        # and quality_check while preserving legacy behavior.
        meta = IngestMetadata(
            source=path.name,
            unit=f"page-{page_num}",
            tier=tier,
            species=species,
            section="body",
            ingest_date=date.today(),
            pii_ok=True,
            mapping_key=None,
        )
        return ok_result(
            path, page_num, species, tier, document, cost, meta,
        )

    if store is None or analyzer is None or pii_types is None:
        raise ValueError(
            "private ingest requires analyzer/pii_types/store — "
            "pass public=True for public data"
        )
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
# DISPATCHER — PROCESS ONE PAGE
# =========================================================

def dispatch_scan(
    path: Path,
    page_num: int,
    converter: DocumentConverter,
    pii_types,
    analyzer,
    store: TokenMappingStore | None,
    *,
    public: bool = False,
    internal: bool = False,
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
        public=public,
        internal=internal,
    )


def t3_paid_page(
    path: Path,
    page_num: int,
    analyzer,
    pii_types,
    store: TokenMappingStore | None,
    *,
    public: bool = False,
    internal: bool = False,
) -> DispatcherResult:
    """T3 paid fallback (LlamaParse); output is normalized via accept_parsed_page."""
    document = llamaparse_page(path, page_num)
    if document and gate_markdown(document.text):
        return accept_parsed_page(
            document,
            path,
            page_num,
            "digital",
            "T3",
            "PAID/api",
            analyzer,
            pii_types,
            store,
            public=public,
            internal=internal,
        )
    return skip_result(
        path, page_num, "digital", "T3", "paid-failed", "PAID/api",
    )


def dispatch_digital(
    path: Path,
    page_num: int,
    converter: DocumentConverter,
    pii_types,
    analyzer,
    store: TokenMappingStore | None,
    *,
    public: bool = False,
    internal: bool = False,
) -> DispatcherResult:
    # PDFs with tables -> Docling + table-stitcher (multi-page).
    if has_tables(path, page_num):
        document = docling_to_markdown(
            path, page_num, converter, stitch=True
        )
        if not gate_markdown(document.text):
            return t3_paid_page(
                path, page_num, analyzer, pii_types, store,
                public=public, internal=internal,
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
            public=public,
            internal=internal,
        )

    # No tables -> PyMuPDF4LLM first.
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
            public=public,
            internal=internal,
        )

    # T1 failed the gate -> fall back to Docling.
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
            public=public,
            internal=internal,
        )

    return t3_paid_page(
        path, page_num, analyzer, pii_types, store,
        public=public, internal=internal,
    )


def dispatch_pdf(
    species: str,
    path: Path,
    page_num: int,
    converter: DocumentConverter,
    pii_types,
    analyzer,
    store: TokenMappingStore | None,
    *,
    public: bool = False,
    internal: bool = False,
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
            public=public, internal=internal,
        )

    if species == "digital":
        return dispatch_digital(
            path, page_num, converter, pii_types, analyzer, store,
            public=public, internal=internal,
        )

    raise ValueError(f"Unsupported species: {species}")


# =========================================================
# REPORT HELPERS
# =========================================================

def md_safe(value) -> str:
    """Escape a value so it cannot break a Markdown table cell."""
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
# BUILD LEDGER — PROCESS ONE PDF FILE
# =========================================================

def build_ledger(
    file_path: Path,
    converter: DocumentConverter,
    *,
    pii_types=None,
    analyzer=None,
    store: TokenMappingStore | None = None,
    public: bool = False,
    internal: bool = False,
) -> list[dict]:

    rows = []
    contents = []
    pages = []

    # Markdown output path and bundle path for this PDF.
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
                        store=store,
                        public=public,
                        internal=internal,
                    )
                    print(
                        file_path.name,
                        result.unit,
                        "status:", "PASS" if result.ok else "SKIP",
                        "reason:", result.skip_reason,
                        "tier:", result.tier
                    )

                    # Only collect PASS pages, preserving order before indexing.
                    if result.ok and result.document:
                        contents.append(
                            f"\n\n"
                            f"{result.document.text}"
                        )
                        page_meta: dict = (
                            result.metadata.model_dump(mode="json")
                            if result.metadata
                            else {"source": result.source}
                        )
                        page_meta["page"] = page_num
                        page_meta["visibility"] = "public" if public else "private"
                        pages.append({
                            "text": result.document.text,
                            "metadata": page_meta,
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
                    # A single-page failure must not stop the whole PDF.
                    rows.append(
                        make_error_row(
                            f"page-{page_num}",
                            type(e).__name__,
                        )
                    )

    except Exception as e:
        # PDF could not be opened or is corrupt.
        rows.append(
            make_error_row(
                "-",
                type(e).__name__,
            )
        )

    # -------------------------
    # WRITE MARKDOWN CONTENT
    # -------------------------

    if contents:
        md_text = "\n\n---\n\n".join(contents)
        write_md_file(md_path, md_text)
        bundle = new_bundle(
            doc_id=file_path.stem,
            md_text=md_text,
            pages=[
                PageModel(
                    page=int(p["metadata"].get("page", i)),
                    text=p["text"],
                    metadata=p["metadata"],
                )
                for i, p in enumerate(pages)
            ],
            source_file=file_path.name,
            source_path=file_path,
        )
        save_bundle(bundle)

    else:
        if md_path.exists():
            # Remove stale outputs when no page passed.
            md_path.unlink()
        stale_bundle = bundle_path(file_path.stem)
        if stale_bundle.exists():
            stale_bundle.unlink()

    # -------------------------
    # WRITE LEDGER
    # -------------------------

    write_ledger_report(file_path, rows)

    return rows



# =========================================================
# BATCH — PROCESS THE ENTIRE FOLDER
# =========================================================

def run_batch(
    folder: Path,
    pii_types,
    converter,
    analyzer,
    store: TokenMappingStore,
    *,
    public: bool = False,
    internal: bool = False,
) -> None:

    if not folder.is_dir():
        raise FileNotFoundError(f"Folder not found: {folder}")

    all_rows = []
    file_summaries = []

    files = sorted(
        p for p in folder.iterdir()
        if p.is_file()
    )

    for file_path in files:

        print(f"\nProcessing: {file_path.name}")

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
                converter,
                pii_types=pii_types,
                analyzer=analyzer,
                store=store,
                public=public,
                internal=internal,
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
        "> PASS/SKIP/ERROR are counted per PDF page; "
        "UNSUPPORTED is counted per file.",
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
    import argparse

    parser = argparse.ArgumentParser(description="Ingest PDFs by source.")
    parser.add_argument(
        "--source",
        choices=sorted(SOURCES),
        default="public",
        help="public -> data/public/exports, private -> data/private/exports",
    )
    args = parser.parse_args()

    analyzer = configure_analyzer(AnalyzerEngine())
    converter = DocumentConverter()
    store = TokenMappingStore(Path("data/private/pii_mapping"))
    run_batch(
        folder=SOURCES[args.source],
        pii_types=PII_TYPES,
        converter=converter,
        analyzer=analyzer,
        store=store,
        public=(args.source == "public"),
        internal=(args.source == "private"),
    )
    print(f"Starting P2 ingestion batch [{args.source}]...")
