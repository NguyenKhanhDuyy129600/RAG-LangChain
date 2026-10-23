import os


os.environ.setdefault("TORCHDYNAMO_DISABLE", "1")
os.environ.setdefault("TORCH_COMPILE_DISABLE", "1")

from dataclasses import dataclass
from pathlib import Path
from ingestion.ocr import to_nfc, ocr_scan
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
    unit: str            # f"page-{page_num}"
    species: str         # "digital" | "scan" | "form" | "broken"
    tier: str            # "T0" | "T1" | "T2" | "T3"
    ok: bool
    markdown: str | None
    skip_reason: str | None
    cost: str
    metadata: IngestMetadata | None = None


def list_pdf(path: Path) -> list[Path]:
    return list(path.glob("*.pdf"))


def classify_page(page) -> str:
    if next(page.widgets(), None) is not None:
        return "form"

    text = page.get_text().strip()
    images = page.get_images()

    if not text and images:
        return "scan"

    if not text and not images:
        return "broken"

    return "digital"

def cal_md(path: Path, page_num: int) -> Path:
    # Sửa lại để tên file có số trang, tránh ghi đè
    return Path("data/processed") / f"{path.stem}_page_{page_num}.md"


def wr_md(md_path: Path, content: str):
    path = Path(md_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def gate_md(content_md: str) -> bool:
    if not content_md.strip() or "<!-- Start of picture text -->" in content_md:
        return False
    return True


def docling_to_markdown(path: Path, page_num: int, converter: DocumentConverter) -> str:
    try:
        result = converter.convert(
            path,
            page_range=(page_num + 1, page_num + 1)
        )
        return result.document.export_to_markdown()

    except Exception as e:
        print(f"Lỗi trang {page_num}: {e}")
        return ""# Trả về chuỗi rỗng nếu lỗi để pipeline không bị sập


def has_tables(file_path: Path, page_num: int) -> bool:
    with pymupdf.open(file_path) as doc:
        tab = doc[page_num].find_tables().tables
        return bool(tab)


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
    """Có PII theo policy → chặn embed bot. Không PII → None (cho đi tiếp)."""
    entities = analyze_pii(text, analyzer)
    if has_pii(entities, pii_types):
        return DispatcherResult(
            path.name, f"page-{page_num}", species, tier, False, None, "pii", cost
        )
    return None


def dispatch_pdf(
    species: str,
    path: Path,
    page_num: int,
    converter: DocumentConverter,
    pii_types,
    analyzer,
) -> DispatcherResult:

    if species == "broken":
        return DispatcherResult(
            path.name, f"page-{page_num}", species, "T0", False, None, "broken", "FREE/<10ms"
        )

    if species == "scan":
        scan_content = ocr_scan(path, page_num, converter)
        nfc = to_nfc(scan_content)
        if not nfc.strip():
            return DispatcherResult(
                path.name, f"page-{page_num}", species, "T2", False, None, "ocr-empty", "FREE/sec"
            )
        blocked = pii_skip_result(
            nfc, path, species, "T2", "FREE/sec", page_num, analyzer, pii_types
        )
        if blocked is not None:
            return blocked
        if not quality_check(nfc, 20, 0.1):
            return DispatcherResult(
                path.name, f"page-{page_num}", species, "T2", False, None, "quality", "FREE/sec"
            )
        meta = IngestMetadata(
            source=path.name,
            unit=f"page-{page_num}",
            tier="T2",
            species=species,
            section="body",
            ingest_date=date.today(),
            pii_ok=True
        )
        return DispatcherResult(
            path.name, f"page-{page_num}", species, "T2",
            True, nfc, None, "FREE/sec",
            metadata=meta
        )

    if species == "form":
        return DispatcherResult(
            path.name, f"page-{page_num}", species, "T0", False, None, "form", "FREE/<10ms"
        )

    if species == "digital":
        md_file = cal_md(path, page_num) # Chuyển lên đây vì đã có page_num
        if has_tables(path, page_num):
            t2_md = docling_to_markdown(path, page_num, converter)
            if gate_md(t2_md):
                blocked = pii_skip_result(
                    t2_md, path, species, "T2", "FREE/sec", page_num, analyzer, pii_types
                )
                if blocked is not None:
                    return blocked
                if not quality_check(t2_md, 20, 0.1):
                    return DispatcherResult(
                        path.name, f"page-{page_num}", species, "T2", False, None, "quality", "FREE/sec"
                    )
                wr_md(md_file, t2_md)
                meta = IngestMetadata(
                    source=path.name,
                    unit=f"page-{page_num}",
                    tier="T2",
                    species=species,
                    section="body",
                    ingest_date=date.today(),
                    pii_ok=True
                )
                return DispatcherResult(
                    path.name, f"page-{page_num}", species, "T2",
                    True, t2_md, None, "FREE/sec", metadata=meta
                )
            return DispatcherResult(
                path.name, f"page-{page_num}", species, "T3", False, None, "paid-stub", "PAID-stub"
            )
        t1_md = pymupdf4llm.to_markdown(str(path), pages=[page_num])
        if gate_md(t1_md):
            blocked = pii_skip_result(
                t1_md, path, species, "T1", "FREE/ms", page_num, analyzer, pii_types
            )
            if blocked is not None:
                return blocked
            if not quality_check(t1_md, 20, 0.1):
                return DispatcherResult(
                    path.name, f"page-{page_num}", species, "T1", False, None, "quality", "FREE/ms"
                )
            meta = IngestMetadata(
                source=path.name,
                unit=f"page-{page_num}",
                tier="T1",
                species=species,
                section="body",
                ingest_date=date.today(),
                pii_ok=True
            )
            wr_md(md_file, t1_md)
            return DispatcherResult(
                path.name, f"page-{page_num}", species, "T1", True, t1_md, None, "FREE/ms", metadata=meta
            )

        t2_md = docling_to_markdown(path, page_num, converter)
        if gate_md(t2_md):
            blocked = pii_skip_result(
                t2_md, path, species, "T2", "FREE/sec", page_num, analyzer, pii_types
            )
            if blocked is not None:
                return blocked
            if not quality_check(t2_md, 20, 0.1):
                return DispatcherResult(
                    path.name, f"page-{page_num}", species, "T2", False, None, "quality", "FREE/sec"
                )
            wr_md(md_file, t2_md)
            meta = IngestMetadata(
                source=path.name,
                unit=f"page-{page_num}",
                tier="T2",
                species=species,
                section="body",
                ingest_date=date.today(),
                pii_ok=True
            )
            return DispatcherResult(
                path.name, f"page-{page_num}", species, "T2", True, t2_md, None, "FREE/sec", metadata=meta
            )
        return DispatcherResult(
            path.name, f"page-{page_num}", species, "T3", False, None, "paid-stub", "PAID-stub"
        )


def build_ledger(file_path: Path, pii_types, converter, analyzer) -> list[dict]:
    rows = []
    with pymupdf.open(file_path) as doc:
        total_page = doc.page_count
        if total_page == 0:
            return rows
        for page_num in range(total_page):
            species = classify_page(doc[page_num])

            result = dispatch_pdf(
                species=species,
                analyzer=analyzer,
                page_num=page_num,
                path=file_path,
                pii_types=pii_types,
                converter=converter
            )

            rows.append({
                "unit": result.unit,
                "tier": result.tier,
                "ok": result.ok,
                "cost": result.cost,
                "skip_reason": result.skip_reason
            })
    return rows


if __name__ == "__main__":
    import pandas as pd
    path = Path(r"D:\AI BUILDING\RAG LangChain\rag-clinic\data\raw\A10_Fixture_7_Trang.pdf")
    PII_TYPES = {
        "PHONE_NUMBER",
        "EMAIL_ADDRESS",
        "CREDIT_CARD",
    }

    # Lưu ý: Khởi tạo Analyzer và Converter hơi tốn thời gian, nhưng phải có để chạy
    analyzer = AnalyzerEngine()
    converter = DocumentConverter()

    print("Đang chạy Ledger, vui lòng chờ...")
    ledger = build_ledger(path, PII_TYPES, converter, analyzer)
    
    df = pd.DataFrame(ledger)
    
    print(df)
    
    print("\n--- THỐNG KÊ THEO TIER ---")
    print(df.groupby("tier").agg(
        pages=("unit", "count"),
        passed=("ok", "sum")
    ))
