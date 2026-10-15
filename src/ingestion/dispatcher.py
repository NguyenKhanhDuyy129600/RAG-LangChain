import os

os.environ.setdefault("TORCHDYNAMO_DISABLE", "1")
os.environ.setdefault("TORCH_COMPILE_DISABLE", "1")

from dataclasses import dataclass
from pathlib import Path
from ingestion.ocr import to_nfc, ocr_scan, cer_against_gold
from ingestion.pii import analyze_pii, has_pii
import pymupdf
import pymupdf4llm
from datetime import date
from docling.document_converter import DocumentConverter 
from presidio_analyzer import AnalyzerEngine
from ingestion.quality import IngestMetadata, quality_check


@dataclass
class DispatcherResult:
    source: str          # tên file
    unit: str            # "page-0"
    species: str         # "digital" | "scan" | "form" | "broken"
    tier: str            # "T0" | "T1" | "T2" | "T3"
    ok: bool
    markdown: str | None
    skip_reason: str | None
    cost: str 
    metadata: IngestMetadata | None = None


def list_pdf(path:  Path) -> list[Path]:
    return list(path.glob("*.pdf"))

def probe_pdf(pdf: Path) -> str:
    try: 
        with pymupdf.open(pdf) as doc:
            if doc.page_count == 0:
                return "broken"
            for page in doc:
                if next(page.widgets(), None) is not None:
                    return "form"
                text = page.get_text()
                images = page.get_images()   
                if not text and images:
                    return "scan"
                return "digital"         
    except Exception:   
        return "broken"
def cal_md(path:Path) -> Path:
    return Path("data/processed") / (path.stem +".md")

def wr_md(md_path:Path, content: str):
    path = Path(md_path)
    # 1. Tạo toàn bộ thư mục cha nếu chưa có
    path.parent.mkdir(parents=True, exist_ok=True)
    # 2. Ghi đè nội dung file
    path.write_text(content, encoding="utf-8")

def gate_md(content_md: str) -> bool:
    if not content_md.strip() or "<!-- Start of picture text -->" in content_md:
        return False
    return True

def docling_to_markdown(path: Path, converter: DocumentConverter):
    convert = converter.convert(path)
    contentMarkdown = convert.document.export_to_markdown()
    return contentMarkdown

def has_tables(path: Path) -> bool:
    with pymupdf.open(path) as doc:
        for page in doc:
            tab = page.find_tables().tables
            if tab:
                return True
        return False


def pii_skip_result(
    text: str,
    path: Path,
    species: str,
    tier: str,
    cost: str,
    analyzer,
    pii_types,
) -> DispatcherResult | None:
    """Có PII theo policy → chặn embed bot. Không PII → None (cho đi tiếp)."""
    entities = analyze_pii(text, analyzer)
    if has_pii(entities, pii_types):
        return DispatcherResult(
            path.name, "page-0", species, tier, False, None, "pii", cost
        )
    return None


def dispatch_pdf(
        species: str,
        path: Path,
        converter: DocumentConverter,
        pii_types,
        analyzer,
    ) -> DispatcherResult:

    md_file = cal_md(path)
    if species == "broken":
        return DispatcherResult(
            path.name, "page-0", species, "T0", False, None, "broken", "FREE/<10ms"
        )
    if species == "scan":
        scan_content = ocr_scan(path, converter)
        nfc = to_nfc(scan_content)
        if not nfc.strip():
            return DispatcherResult(
                path.name, "page-0", species, "T2", False, None, "ocr-empty", "FREE/sec"
            )
        blocked = pii_skip_result(
            nfc, path, species, "T2", "FREE/sec", analyzer, pii_types
        )
        if blocked is not None:
            return blocked
        if not quality_check(nfc, 20, 0.1):
            
            return DispatcherResult(
            path.name, "page-0", species, "T2", False, None, "quality", "FREE/sec"
        )
        meta = IngestMetadata(
                source = path.name,
                unit="page-0",
                tier="T2",
                species = species,
                section = "body",
                ingest_date=date.today(),
                pii_ok=True
            )    
        return DispatcherResult(
            path.name, "page-0", species, "T2",
            True, nfc, None, "FREE/sec",
            metadata = meta
        )
    if species == "form":
        return DispatcherResult(
            path.name, "page-0", species, "T0", False, None, "form", "FREE/<10ms"
        )
    if species == "digital":
        if has_tables(path):
            t2_md = docling_to_markdown(path, converter)
            if gate_md(t2_md):
                blocked = pii_skip_result(
                    t2_md, path, species, "T2", "FREE/sec", analyzer, pii_types
                )
                if blocked is not None:
                    return blocked
                if not quality_check(t2_md, 20, 0.1):
                    return DispatcherResult(
                    path.name, "page-0", species, "T2", False, None, "quality", "FREE/sec"
                )         
                wr_md(md_file, t2_md)
                meta = IngestMetadata(
                    source = path.name,
                    unit="page-0",
                    tier="T2",
                    species = species,
                    section = "body",
                    ingest_date=date.today(),
                    pii_ok=True
                )     
                return DispatcherResult(
                    path.name, "page-0", species, "T2",
                    True, t2_md, None, "FREE/sec", metadata=meta
                )
            return DispatcherResult(
                path.name, "page-0", species, "T3", False, None, "paid-stub", "PAID-stub"
            )
        t1_md = pymupdf4llm.to_markdown(str(path), pages=[0])
        if gate_md(t1_md):
            blocked = pii_skip_result(
                t1_md, path, species, "T1", "FREE/ms", analyzer, pii_types
            )
            if blocked is not None:
                return blocked
            if not quality_check(t1_md, 20, 0.1):
                return DispatcherResult(
                path.name, "page-0", species, "T1", False, None, "quality", "FREE/ms"
            )      
            meta = IngestMetadata(
                source = path.name,
                unit="page-0",
                tier="T1",
                species = species,
                section = "body",
                ingest_date=date.today(),
                pii_ok=True
                ) 
            wr_md(md_file, t1_md)
            return DispatcherResult(
                path.name, "page-0", species, "T1", True, t1_md, None, "FREE/ms", metadata = meta
            )
        t2_md = docling_to_markdown(path, converter)
        if gate_md(t2_md):
            blocked = pii_skip_result(
                t2_md, path, species, "T2", "FREE/sec", analyzer, pii_types
            )
            if blocked is not None:
                return blocked
            if not quality_check(t2_md, 20, 0.1):
                return DispatcherResult(
                path.name, "page-0", species, "T2", False, None, "quality", "FREE/sec"
            )    
            wr_md(md_file, t2_md)
            meta = IngestMetadata(
                source = path.name,
                unit="page-0",
                tier="T2",
                species = species,
                section = "body",
                ingest_date=date.today(),
                pii_ok=True
                ) 
            return DispatcherResult(
                path.name, "page-0", species, "T2", True, t2_md, None, "FREE/sec", metadata=meta
            )
        return DispatcherResult(
            path.name, "page-0", species, "T3", False, None, "paid-stub", "PAID-stub"
        )


if __name__ == "__main__":
    from pydantic import ValidationError

    try:
        IngestMetadata(
            source="test.pdf",
            unit="page-0",
            tier="T1",
            species="digital",
            section="body",
            ingest_date=date.today()
            # Cố tình thiếu pii_ok
        )
    except ValidationError:
        print("A9 Metadata Validation: PASS")
    else:
        print("A9 Metadata Validation: FAIL")
