import os

os.environ.setdefault("TORCHDYNAMO_DISABLE", "1")
os.environ.setdefault("TORCH_COMPILE_DISABLE", "1")

from dataclasses import dataclass
from pathlib import Path
from ingestion.ocr import to_nfc, ocr_scan, cer_against_gold
import pymupdf
import pymupdf4llm
from docling.document_converter import DocumentConverter 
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
def dispatch_pdf(species: str, path: Path, converter: DocumentConverter) -> DispatcherResult:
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
                wr_md(md_file, t2_md)
                return DispatcherResult(
                    path.name, "page-0", species, "T2", True, t2_md, None, "FREE/sec"
                )
            return DispatcherResult(
                path.name, "page-0", species, "T3", False, None, "paid-stub", "PAID-stub"
            )    
        t1_md = pymupdf4llm.to_markdown(str(path), pages=[0])
        if gate_md(t1_md):
            wr_md(md_file, t1_md)
            return DispatcherResult(
                path.name, "page-0", species, "T1", True, t1_md, None, "FREE/ms"
            )
        t2_md = docling_to_markdown(path, converter)
        if gate_md(t2_md):
            wr_md(md_file, t2_md)
            return DispatcherResult(
                path.name, "page-0", species, "T2", True, t2_md, None, "FREE/sec"
            )
        return DispatcherResult(
            path.name, "page-0", species, "T3", False, None, "paid-stub", "PAID-stub"
        )



if __name__ == "__main__":
    converter = DocumentConverter()  # một lần, truyền vào mọi file
    ref = "HÓA ĐƠN NỘI BỘ - BẢN SCAN MỜ Laser CO2 Fractional 1 buổi Thành tiền: 4.500.000đ VAT 10% - không phải giá Excel 4.800.000 Máy photo cũ, chữ dính, OCR sẽ sai số."
    fixtures = [
        "clinic_scan_mo.pdf",
    ]
    print("source | species | tier | ok | cost | skip_reason")
    for name in fixtures:
        path = Path("data/raw/A7") / name
        result = dispatch_pdf(probe_pdf(path), path, converter)
        print(
            f"{result.source} | {result.species} | {result.tier} | "
            f"{result.ok} | {result.markdown} | {result.skip_reason}"
        )
        # gold chỉ để in — không đưa vào dispatch_pdf
        print("CER lab:", cer_against_gold(ref, result.markdown))
        


