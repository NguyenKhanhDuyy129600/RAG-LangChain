import os

os.environ.setdefault("TORCHDYNAMO_DISABLE", "1")
os.environ.setdefault("TORCH_COMPILE_DISABLE", "1")

from dataclasses import dataclass
from pathlib import Path
from ingestion.ocr import to_nfc, ocr_scan, cer_against_gold
from ingestion.pii import analyze_pii, has_pii
import pymupdf
import pymupdf4llm
from docling.document_converter import DocumentConverter 
from presidio_analyzer import AnalyzerEngine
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
        return DispatcherResult(
            path.name, "page-0", species, "T2", True, nfc, None, "FREE/sec"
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
                wr_md(md_file, t2_md)
                return DispatcherResult(
                    path.name, "page-0", species, "T2", True, t2_md, None, "FREE/sec"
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
            wr_md(md_file, t1_md)
            return DispatcherResult(
                path.name, "page-0", species, "T1", True, t1_md, None, "FREE/ms"
            )
        t2_md = docling_to_markdown(path, converter)
        if gate_md(t2_md):
            blocked = pii_skip_result(
                t2_md, path, species, "T2", "FREE/sec", analyzer, pii_types
            )
            if blocked is not None:
                return blocked
            wr_md(md_file, t2_md)
            return DispatcherResult(
                path.name, "page-0", species, "T2", True, t2_md, None, "FREE/sec"
            )
        return DispatcherResult(
            path.name, "page-0", species, "T3", False, None, "paid-stub", "PAID-stub"
        )


if __name__ == "__main__":
    # Chạy từ repo root hoặc src/: tìm data/raw
    root = Path(__file__).resolve().parents[2]
    converter = DocumentConverter()
    analyzer = AnalyzerEngine()
    # Không đưa PERSON: NER en bắt nhầm tiếng Việt → false positive.
    pii_types = {
        "PHONE_NUMBER",
        "EMAIL_ADDRESS",
        "CREDIT_CARD",
    }
    fixtures = [
        root / "data/raw/A8/clinic_phieu_khach_co_pii.pdf",
    ]
    print("source | species | tier | ok | skip_reason")
    for path in fixtures:
        result = dispatch_pdf(
            probe_pdf(path), path, converter, pii_types, analyzer
        )
        print(
            f"{result.source} | {result.species} | {result.tier} | "
            f"{result.ok} | {result.skip_reason}"
        )

    # Đối chứng không PII: text SOP sạch (không SĐT/email) — không dùng
    # clinic_digital_simple.pdf vì footer hotline cũng bị coi là PHONE_NUMBER.
    clean_text = (
        "SOP check-in may HIFU. "
        "Kiem tra phieu dong thuan da ky. "
        "Thieu chu ky thi khong vao phong may."
    )
    clean_path = root / "data/raw/A0/clinic_digital_simple.pdf"
    blocked = pii_skip_result(
        clean_text, clean_path, "digital", "T1", "FREE/ms", analyzer, pii_types
    )
    if blocked is None:
        print("clean_text | — | — | True | None")
    else:
        print(
            f"clean_text | {blocked.species} | {blocked.tier} | "
            f"{blocked.ok} | {blocked.skip_reason}"
        )
