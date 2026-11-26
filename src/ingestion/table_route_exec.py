"""Execution: build replacement → thay bảng đúng vị trí trong file markdown gốc."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast
import json
import sqlite3

import pandas as pd
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field, SecretStr

from ingestion.config import Settings
from ingestion.sql_schema_aliases import SQL_SCHEMA
from ingestion.table_routing import (
    DB_PATH,
    DEFAULT_MD_DIR,
    MarkdownTableContract,
    ProcessedTable,
    RouteDecision,
    TableRoute,
    extract_markdown_tables_with_position,
    map_df_columns_to_sql,
    route_table,
)

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
REVIEW_QUEUE_PATH = _PROJECT_ROOT / "data" / "processed" / "review_queue.json"
FALLBACK_TABLE_DESCRIPTION = "Bảng dữ liệu SQL"
REVIEW_PLACEHOLDER = "[BẢNG DỮ LIỆU CẦN KIỂM TRA LẠI - KHÔNG KHẢ DỤNG]"

_TABLE_DESC_SYSTEM = (
    "Bạn mô tả ngắn một bảng SQL cho catalog RAG phòng khám.\n"
    "Chỉ dùng thông tin được cung cấp; không bịa cột/dữ liệu.\n"
    "Viết 1–2 câu tiếng Việt, nêu mục đích nghiệp vụ của bảng."
)


class TableDescriptionOut(BaseModel):
    description: str = Field(min_length=1, description="Mô tả nghiệp vụ ngắn của bảng")


@dataclass(frozen=True)
class MarkdownExecuteResult:
    """Kết quả execution: markdown đã thay bảng theo route."""

    source_file: str
    tables: list[ProcessedTable]
    original_text: str
    routed_text: str
    output_path: Path | None = None


def load_table_metadata(db_path: str = DB_PATH) -> dict:
    """Load metadata từ SQLite."""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT table_name, business_description, columns_description FROM table_metadata"
        )
        rows = cursor.fetchall()
        metadata = {}
        for row in rows:
            table_name, desc, cols_json = row
            try:
                columns = json.loads(cols_json) if cols_json else {}
            except Exception:
                columns = {}
            metadata[table_name] = {"description": desc, "columns": columns}
        conn.close()
        return metadata
    except Exception as e:
        print(f"Lỗi load metadata (có thể chưa tạo DB): {e}")
        return {}


def generate_table_description_with_llm(
    table_name: str,
    columns: list[str],
    sample_rows: list[str],
    *,
    fallback: str = FALLBACK_TABLE_DESCRIPTION,
) -> str:
    """Khi thiếu business_description: gọi LLM với thông tin tối thiểu."""
    payload = {
        "table_name": table_name,
        "columns": columns,
        "sample_rows": sample_rows[:2],
    }
    model_name = Settings.MEDIUM_LLM_MODEL or Settings.LLM_MODEL
    if not model_name or not Settings.OPENAI_API_KEY:
        return fallback

    try:
        llm = ChatOpenAI(
            model=model_name,
            api_key=cast(SecretStr, Settings.OPENAI_API_KEY),
            temperature=0,  # pyright: ignore[reportCallIssue]
        )
        structured = llm.with_structured_output(TableDescriptionOut)
        result = structured.invoke(
            [
                SystemMessage(content=_TABLE_DESC_SYSTEM),
                HumanMessage(
                    content=(
                        "Viết mô tả bảng từ JSON sau:\n"
                        f"{json.dumps(payload, ensure_ascii=False)}"
                    )
                ),
            ]
        )
        if isinstance(result, TableDescriptionOut):
            text = result.description.strip()
        elif isinstance(result, dict):
            text = str(result.get("description") or "").strip()
        else:
            text = ""
        return text or fallback
    except Exception as e:
        print(f"Lỗi LLM mô tả bảng {table_name}: {e}")
        return fallback


def save_table_description_if_empty(
    table_name: str,
    description: str,
    db_path: str = DB_PATH,
) -> bool:
    """Persist mô tả LLM chỉ khi business_description đang trống."""
    text = (description or "").strip()
    if not table_name or not text or text == FALLBACK_TABLE_DESCRIPTION:
        return False

    try:
        conn = sqlite3.connect(db_path)
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO table_metadata (table_name, business_description, columns_description)
                VALUES (?, ?, NULL)
                ON CONFLICT(table_name) DO UPDATE SET
                    business_description = excluded.business_description
                WHERE table_metadata.business_description IS NULL
                   OR trim(table_metadata.business_description) = ''
                """,
                (table_name, text),
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()
    except Exception as e:
        print(f"Lỗi lưu description bảng {table_name}: {e}")
        return False


def build_replacement_text(
    decision: RouteDecision,
    df: pd.DataFrame,
    table_metadata: dict,
) -> str:
    if decision.route == TableRoute.SQL:
        table_name = decision.sql_table
        meta = table_metadata.get(table_name, {})

        cols_dict = meta.get("columns", {})
        if not cols_dict and table_name in SQL_SCHEMA:
            cols_dict = SQL_SCHEMA[table_name]["columns"]
        columns = list(cols_dict.keys())

        mapped_cols = map_df_columns_to_sql(df, cols_dict)

        # Label mẫu = tên cột markdown gốc (không dùng tên cột SQL).
        sample_rows = []
        for _, row in df.head(2).iterrows():
            row_items = []
            for _sql_col, md_col in mapped_cols.items():
                val = row.get(md_col)
                if bool(pd.notna(val)):
                    row_items.append(f"{md_col}: {val}")
            sample_rows.append(" - " + ", ".join(row_items))

        sample_str = "\n".join(sample_rows)

        description = (meta.get("description") or "").strip()
        if not description:
            resolved_name = table_name or "unknown"
            description = generate_table_description_with_llm(
                table_name=resolved_name,
                columns=columns,
                sample_rows=sample_rows,
            )
            saved = save_table_description_if_empty(resolved_name, description)
            entry = table_metadata.setdefault(resolved_name, {})
            entry["description"] = description
            if saved:
                print(f"Đã lưu LLM description vào table_metadata[{resolved_name}]")

        return (
            f"[BẢNG DỮ LIỆU SQL: {table_name}]\n"
            f"Mô tả: {description}\n"
            f"Các cột: {', '.join(columns)}\n"
            f"Dữ liệu mẫu:\n{sample_str}\n"
            f"(Hệ thống sẽ truy vấn SQL để lấy dữ liệu chính xác)"
        )

    if decision.route == TableRoute.REVIEW:
        return REVIEW_PLACEHOLDER

    # Không SQL/REVIEW → flatten narrative (vector mặc định)
    rows_text = df.apply(
        lambda row: ", ".join(
            f"{col}: {val}" for col, val in row.items() if bool(pd.notna(val))
        ),
        axis=1,
    ).tolist()
    return "\n".join(rows_text)


def append_review_queue(
    *,
    source_file: str,
    start: int,
    end: int,
    table_markdown: str,
    reason: str,
    queue_path: Path = REVIEW_QUEUE_PATH,
) -> None:
    """Ghi vết bảng cần review ra review_queue.json (append)."""
    item = {
        "source_file": source_file,
        "start": start,
        "end": end,
        "table_markdown": table_markdown,
        "reason": reason,
    }
    queue_path.parent.mkdir(parents=True, exist_ok=True)
    existing: list[dict[str, Any]] = []
    if queue_path.exists():
        try:
            raw = json.loads(queue_path.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                existing = raw
        except Exception as e:
            print(f"Lỗi đọc {queue_path}: {e}; tạo queue mới")

    existing.append(item)
    queue_path.write_text(
        json.dumps(existing, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def apply_table_replacements(
    markdown_text: str,
    contracts: list[MarkdownTableContract],
) -> str:
    """Thay bảng theo contract; replace từ cuối → đầu để giữ offset."""
    result = markdown_text
    for contract in sorted(contracts, key=lambda c: c.start, reverse=True):
        slice_text = result[contract.start : contract.end]
        if slice_text != contract.table_markdown:
            raise ValueError(
                f"Offset lệch khi replace {contract.source_file} "
                f"[{contract.start}:{contract.end}]: slice không khớp table_markdown"
            )
        result = (
            result[: contract.start] + contract.replacement_text + result[contract.end :]
        )
    return result


def process_markdown_file(
    md_path: Path,
    schema: dict[str, Any] = SQL_SCHEMA,
) -> list[ProcessedTable]:
    table_metadata = load_table_metadata()
    text = md_path.read_text(encoding="utf-8")
    tables_data = extract_markdown_tables_with_position(text)

    processed_tables: list[ProcessedTable] = []
    for t_data in tables_data:
        df = t_data["df"]
        decision = route_table(df, schema)
        replacement_text = build_replacement_text(decision, df, table_metadata)

        contract = MarkdownTableContract(
            source_file=md_path.name,
            start=t_data["start"],
            end=t_data["end"],
            table_markdown=t_data["table_markdown"],
            replacement_text=replacement_text,
        )

        if decision.route == TableRoute.REVIEW:
            append_review_queue(
                source_file=md_path.name,
                start=t_data["start"],
                end=t_data["end"],
                table_markdown=t_data["table_markdown"],
                reason=decision.reason or "Cần review",
            )

        processed_tables.append(ProcessedTable(contract=contract, decision=decision))

    return processed_tables


def execute_markdown_file(
    md_path: Path,
    schema: dict[str, Any] = SQL_SCHEMA,
    *,
    write: bool = True,
) -> MarkdownExecuteResult:
    """Route từng bảng → thay đúng vị trí bảng trong file gốc (in-place)."""
    original_text = md_path.read_text(encoding="utf-8")
    tables = process_markdown_file(md_path, schema)
    contracts = [item.contract for item in tables]
    routed_text = apply_table_replacements(original_text, contracts)

    written_path: Path | None = None
    if write:
        md_path.write_text(routed_text, encoding="utf-8")
        written_path = md_path

    return MarkdownExecuteResult(
        source_file=md_path.name,
        tables=tables,
        original_text=original_text,
        routed_text=routed_text,
        output_path=written_path,
    )


def execute_markdown_folder(
    md_dir: Path = DEFAULT_MD_DIR,
    schema: dict[str, Any] = SQL_SCHEMA,
    *,
    pattern: str = "*.md",
) -> list[MarkdownExecuteResult]:
    """Chạy execution in-place cho mọi file markdown khớp pattern."""
    results: list[MarkdownExecuteResult] = []
    for md_path in sorted(md_dir.glob(pattern)):
        if not md_path.is_file():
            continue
        results.append(execute_markdown_file(md_path, schema, write=True))
    return results


if __name__ == "__main__":
    results = execute_markdown_folder(DEFAULT_MD_DIR)
    for result in results:
        if not result.tables:
            print(f"=== {result.source_file}: không còn bảng pipe (đã xử lý hoặc không có)")
            continue
        print(f"=== {result.source_file} (in-place)")
        for p in result.tables:
            route_label = p.decision.route.value if p.decision.route else "narrative"
            print(
                f"  route={route_label}"
                f" sql={p.decision.sql_table}"
                f" reason={p.decision.reason}"
            )
        print()