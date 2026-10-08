"""Tables ingest — A3 viết lại: extract_pdf_tables. A4 (HTML/DOCX/XLSX) sau."""

from __future__ import annotations

import os
import pymupdf
from pathlib import Path
from docx import Document
from docx.table import Table
os.environ.setdefault("TORCHDYNAMO_DISABLE", "1")
os.environ.setdefault("TORCH_COMPILE_DISABLE", "1")
import pandas as pd
from docling.document_converter import DocumentConverter

def extract_pdf_tables(path: Path, converter: DocumentConverter) -> pd.DataFrame:
    with pymupdf.open(path) as doc:
        frames = []
        header = None
        for page in doc:
            tables = page.find_tables(strategy="lines").tables
            if not tables:
                continue
            tab = tables[0]
            if header is None:
                df = tab.to_pandas()
                header = df.columns
            else: 
                raw = tab.extract()
                df = pd.DataFrame(raw, columns=header)

            frames.append(df)
        if frames:
            return pd.concat(frames, ignore_index=True)        
    result = converter.convert(path)
    return result.document.tables[0].export_to_dataframe(doc=result.document)
def docx_table_to_df(table: Table) -> pd.DataFrame:
    rows = [[cell.text for cell in row.cells] for row in table.rows]
    return pd.DataFrame(rows[1:], columns=rows[0])

def extract_table(path: Path) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix == ".html":
        dfs = pd.read_html(path)
        for df in dfs:
            text = df.astype(str).to_string()
            has_laser = "Laser" in text
            has_price = "4.500.000" in text
            is_deposit = "Cọc" in text and "Mốc" in text
            if has_laser and has_price and not is_deposit:
                return df
        raise ValueError(f"Không tìm thấy bảng giá trong {path}")
    elif suffix == ".docx":
        doc = Document(path)
        for block in doc.iter_inner_content():
            if isinstance(block, Table):
                df = docx_table_to_df(block)
                if "Liều" in df.astype(str).to_string():
                    return df
                continue
        raise ValueError(f"Không tìm thấy bảng Tuần/Liều trong {path}")
    elif suffix == ".xlsx":
        df = pd.read_excel(
            path, 
            sheet_name="Bang_gia_merged",
            header=1,
            engine="openpyxl"
        )
        return df
    elif suffix == ".pdf":
        converter = DocumentConverter()
        return extract_pdf_tables(path, converter)

if __name__ == "__main__":
    cases = [
        (Path("data/raw/A4/clinic_bang_gia_web.html"), "html", lambda df: "4.500.000" in df.astype(str).values),
        (
            Path("data/raw/A4/clinic_phac_do_co_bang.docx"),
            "docx",
            lambda df: "Tuần" in df.astype(str).to_string() and "Liều" in df.astype(str).to_string(),
        ),
        (
            Path("data/raw/A4/clinic_bang_gia_merged_cell.xlsx"),
            "xlsx",
            lambda df: (df["Giá lẻ"] == 4800000).any() if "Giá lẻ" in df.columns else False,
        ),
    ]
    for path, fmt, gold_fn in cases:
        df = extract_table(path)
        gold_ok = bool(gold_fn(df))
        print(f"{path.name} | {fmt} | n_rows={len(df)} | gold_ok={gold_ok}")
        print(df)
        print("---")
