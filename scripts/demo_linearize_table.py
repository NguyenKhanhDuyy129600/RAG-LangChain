"""PDF.3 demo: Docling table object -> labeled records. No Markdown parsing."""

import os

os.environ.setdefault("TORCHDYNAMO_DISABLE", "1")
os.environ.setdefault("TORCH_COMPILE_DISABLE", "1")

from pathlib import Path

from docling.document_converter import DocumentConverter

PDF = Path("data/raw/A3/clinic_bang_gia_khong_vien.pdf")
OUT = Path("data/processed/clinic_bang_gia_khong_vien.records.md")


def linearize_simple_table(df, columns=None) -> list[str]:
    if columns is None:
        columns = list(df.columns)
    records = []
    for _, row in df.iterrows():
        record = ",".join(f"{col}: {row[col]}" for col in columns)
        records.append(record)
    return records


if __name__ == "__main__":
    converter = DocumentConverter()
    result = converter.convert(PDF, page_range=(1, 1))
    doc = result.document
    if not doc.tables:
        print("No table object found.")
    else:
        df = doc.tables[0].export_to_dataframe(doc=doc)
        records = linearize_simple_table(df)
        text = "\n\n".join(records)
        OUT.write_text(text, encoding="utf-8")
        print(text)
        print("---")
        print(f"wrote {OUT} ({len(records)} records)")
