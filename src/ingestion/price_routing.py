from __future__ import annotations
from pathlib import Path
import pandas as pd
from langchain_core.documents import Document


def read_excel(path: Path, sheet_name: str, k: int) -> pd.DataFrame:    
    return pd.read_excel(path, sheet_name=sheet_name, header=k, engine="openpyxl")

def read_pms_csv(path: Path)  -> pd.DataFrame:
    return pd.read_csv(path ,encoding="utf-8-sig", sep=None, engine="python")

def lookup_price(df, query: str, name_col: str) -> dict | None:
    mask = df[name_col].str.contains(query, case = False, na=False, regex=False)
    hits = df[mask]
    if not hits.empty:
        return hits.iloc[0].to_dict()
    return None

def records_to_documents(records, source, text_fields) -> list[Document]:
    docs = []
    for record in records:
        page_content = " | ".join(f"{f}: {record[f]}" for f in text_fields)
        metadata = {
            "source": str(source),
            "kind": "price_row",
            "sku": record["sku"]}
        docs.append(Document(page_content=page_content, metadata=metadata))
    return docs

if __name__ == "__main__":
    path = Path("data/raw/A5/clinic_bang_gia_dich_vu.xlsx")
    df = read_excel(path, "Bang_gia_dang_ban", 2)
    df2 = read_excel(path, "Da_ngung_ban", 2)
    # 1) Lookup fact
    row = lookup_price(df, "Laser CO2", "ten_hien_thi")
    row2 = lookup_price(df2, "Meso Premium", "ten_hien_thi")
    print(row["gia_niem_yet"])
    print(row2)
