import pymupdf
import pandas as pd
from pathlib import Path


def stitch_tables(pdf_file: Path)-> list[pd.DataFrame]:
    with pymupdf.open(pdf_file) as doc:
        all_tables = []
        for page_num in range(doc.page_count):
            page = doc[page_num]
            tabs = page.find_tables().tables
            if not tabs:
                continue

            for tab in tabs:
                df = tab.to_pandas()
                if not all_tables:
                    all_tables.append(df)
                else:
                    previous_df = all_tables[-1]
                    if list(df.columns) == list(previous_df.columns):
                        all_tables[-1] = pd.concat([previous_df, df], ignore_index=True)
                    else:
                        # Nếu khác -> Đây là bảng mới, thêm vào danh sách
                        all_tables.append(df)
    return all_tables
if __name__ == "__main__":
    pdf_path = Path("data/raw/fixture_stitch_table_3_trang.pdf")
    tables = stitch_tables(pdf_path)
    print(f"Tìm thấy {len(tables)} bảng.")
    for i, tab in enumerate(tables):
        print(f"--- Bảng {i+1} ---")
        print(tab)
