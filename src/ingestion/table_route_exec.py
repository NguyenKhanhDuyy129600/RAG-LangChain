"""Execution stage: build replacements and substitute tables in markdown."""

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

from ingestion.bundle import (
    BlockModel,
    BlockType,
    Bundle,
    bundle_path,
    load_bundle,
    md_sha256,
    now_iso,
    save_bundle,
)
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
class RouteResult:
    """Execution result: typed blocks plus joined markdown for review."""

    source_file: str
    tables: list[ProcessedTable]
    original_text: str
    blocks: list[BlockModel]
    routed_text: str
    output_path: Path | None = None


def load_sql_table_descriptions(db_path: str = DB_PATH) -> dict:
    """Load business descriptions for SQL tables from ``clinic.db``.

    Returns ``{table_name: {"description": ..., "columns": {...}}}``. This is
    not document provenance metadata; that lives in the bundle.
    """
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
    """Generate a table description with the LLM when none is stored."""
    payload = {
        "table_name": table_name,
        "columns": columns,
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
    """Persist an LLM-generated description only when the field is empty."""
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
    sql_table_descriptions: dict,
) -> str:
    if decision.route == TableRoute.SQL:
        table_name = decision.sql_table
        meta = sql_table_descriptions.get(table_name, {})

        cols_dict = meta.get("columns", {})
        if not cols_dict and table_name in SQL_SCHEMA:
            cols_dict = SQL_SCHEMA[table_name]["columns"]
        columns = list(cols_dict.keys())

        mapped_cols = map_df_columns_to_sql(df, cols_dict)

        # Sample labels use the original markdown column names, not SQL names.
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
            entry = sql_table_descriptions.setdefault(resolved_name, {})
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

    # Non-SQL/REVIEW tables are flattened into narrative text for vectors.
    rows_text = df.apply(
        lambda row: ", ".join(
            f"{col}: {val}" for col, val in row.items() if bool(pd.notna(val))
        ),
        axis=1,
    ).tolist()
    return "\n".join(rows_text)


def materialize_blocks(
    original_text: str,
    tables: list[ProcessedTable],
    *,
    page: int | None = None,
) -> list[BlockModel]:
    """Materialize blocks from original text and routed tables.

    Args:
        original_text: Source text containing the tables.
        tables: Routed table results with contracts and decisions.
        page: Optional page number for per-page routing.

    Returns:
        Ordered ``BlockModel`` list covering narrative gaps and table blocks.
    """
    ordered = sorted(tables, key=lambda t: t.contract.start)
    blocks: list[BlockModel] = []
    cursor = 0

    def _block(
        type_: BlockType,
        text_replaced: str,
        start: int,
        end: int,
        **kw: Any,
    ) -> BlockModel:
        return BlockModel(
            type=type_,
            text_replaced=text_replaced,
            start=start,
            end=end,
            page=page,
            **kw,        
        )

    for item in ordered:
        contract = item.contract
        decision = item.decision
        if contract.start < cursor:
            raise ValueError(
                f"Bảng overlap/không sort được tại {contract.start} (cursor={cursor})"
            )
        if cursor < contract.start:
            gap = original_text[cursor : contract.start]
            if gap:
                blocks.append(
                    _block("narrative", gap, cursor, contract.start)
                )

        if decision.route == TableRoute.SQL:
            blocks.append(
                _block(
                    "sql_catalog",
                    contract.replacement_text,
                    contract.start,
                    contract.end,
                    sql_table=decision.sql_table,
                    reason=decision.reason,
                )
            )
        elif decision.route == TableRoute.REVIEW:
            blocks.append(
                _block(
                    "review",
                    contract.replacement_text,
                    contract.start,
                    contract.end,
                    reason=decision.reason,
                    source_markdown=contract.table_markdown,
                )
            )
        else:
            blocks.append(
                _block(
                    "narrative",
                    contract.replacement_text,
                    contract.start,
                    contract.end,
                    reason=decision.reason,
                )
            )
        cursor = contract.end

    if cursor < len(original_text):
        tail = original_text[cursor:]
        if tail:
            blocks.append(
                _block("narrative", tail, cursor, len(original_text))
            )

    return blocks

def _route_tables_in_text(
    text: str,
    source_file: str,
    schema: dict[str, Any],
    sql_table_descriptions: dict,
    overrides: dict[str, dict[str, Any]] | None,
    *,
    page: int | None = None,
) -> list[ProcessedTable]:
    """Extract, route, and build replacements for every table in ``text``.

    Args:
        text: Markdown text to scan.
        source_file: Source filename for contracts.
        schema: Table schema definitions.
        sql_table_descriptions: Loaded SQL table metadata.
        overrides: Optional manual review overrides.
        page: Page number for per-page routing; ``None`` uses whole-text offsets.

    Returns:
        List of ``ProcessedTable`` with contracts and routing decisions.
    """
    tables_data = extract_markdown_tables_with_position(text)
    processed: list[ProcessedTable] = []
    for t_data in tables_data:
        df = t_data["df"]
        decision = route_table(df, schema)

        # Manual review overrides take precedence over route_table.
        key = f"{page}:{t_data['start']}" if page is not None else str(t_data["start"])
        ov = (overrides or {}).get(key)
        if ov:
            ov_route = ov.get("route")
            decision = RouteDecision(
                route=TableRoute(ov_route) if ov_route in ("sql", "review") else None,
                sql_table=ov.get("sql_table"),
                reason=ov.get("reason") or decision.reason,
            )

        replacement_text = build_replacement_text(decision, df, sql_table_descriptions)

        contract = MarkdownTableContract(
            source_file=source_file,
            start=t_data["start"],
            end=t_data["end"],
            table_markdown=t_data["table_markdown"],
            replacement_text=replacement_text,
        )
        processed.append(ProcessedTable(contract=contract, decision=decision))
    return processed


def process_markdown_file(
    md_path: Path,
    schema: dict[str, Any] = SQL_SCHEMA,
    overrides: dict[str, dict[str, Any]] | None = None,
) -> list[ProcessedTable]:
    """Legacy path: route tables across the whole markdown file as one text."""
    sql_table_descriptions = load_sql_table_descriptions()
    text = md_path.read_text(encoding="utf-8")
    return _route_tables_in_text(
        text, md_path.name, schema, sql_table_descriptions, overrides
    )


def update_bundle_blocks(
    md_path: Path,
    block_models: list[BlockModel],
    md_text: str,
) -> Path:
    """Route stage: write ``blocks[]`` into the bundle for ``md_path``.

    Updates an existing bundle's blocks and ``created_by.route`` timestamp. If
    no bundle exists, creates a minimal bundle without pages; chunking still
    runs but page metadata will be missing.
    """
    path = bundle_path(md_path.stem)
    digest = md_sha256(md_text)
    if path.exists():
        bundle = load_bundle(path)
        if bundle.md_sha256 and bundle.md_sha256 != digest:
            print(
                f"Cảnh báo: {md_path.name} md_sha256 lệch bundle "
                f"({bundle.md_sha256[:8]} != {digest[:8]}) — md đã đổi sau parse?"
            )
        bundle.blocks = block_models
        bundle.created_by["route"] = now_iso()
    else:
        print(f"Cảnh báo: không thấy bundle cho {md_path.name}; tạo minimal không pages")
        bundle = Bundle(
            doc_id=md_path.stem,
            source_file=md_path.name,
            md_sha256=digest,
            created_by={"parse": None, "route": now_iso()},
            pages=[],
            blocks=block_models,
        )
    return save_bundle(bundle, path)


def route_document(
    md_path: Path,
    schema: dict[str, Any] = SQL_SCHEMA,
    *,
    write: bool = True,
) -> RouteResult:
    """Route stage: route each table, materialize blocks, and update the bundle.

    Args:
        md_path: Markdown file to route.
        schema: Table schema definitions.
        write: When True, also write ``<stem>.routed.md`` (does not overwrite
            the source markdown).

    Returns:
        ``RouteResult`` with typed blocks and joined routed text.
    """
    original_text = md_path.read_text(encoding="utf-8")

    # When a bundle exists, route per page so block.page is known directly
    # without mapping offsets back from the joined markdown.
    bpath = bundle_path(md_path.stem)
    bundle = load_bundle(bpath) if bpath.exists() else None
    overrides = bundle.overrides if bundle else {}
    sql_table_descriptions = load_sql_table_descriptions()

    block_models: list[BlockModel] = []
    tables: list[ProcessedTable] = []

    if bundle and bundle.pages:
        if bundle.md_sha256 and bundle.md_sha256 != md_sha256(original_text):
            print(
                f"Cảnh báo: {md_path.name} md_sha256 lệch bundle — "
                "pages trong bundle có thể không khớp md hiện tại"
            )
        for p in bundle.pages:
            procs = _route_tables_in_text(
                p.text, md_path.name, schema, sql_table_descriptions, overrides,
                page=p.page,
            )
            tables.extend(procs)
            block_models.extend(
                materialize_blocks(p.text, procs, page=p.page)
            )
    else:
        # Fallback: no bundle -> route the whole markdown file at once.
        procs = _route_tables_in_text(
            original_text, md_path.name, schema, sql_table_descriptions, overrides
        )
        tables = procs
        block_models.extend(materialize_blocks(original_text, procs))

    blocks = block_models
    routed_text = "".join(block.text_replaced for block in blocks)
    update_bundle_blocks(md_path, block_models, original_text)

    written_path: Path | None = None
    if write:
        routed_path = md_path.with_name(md_path.stem + ".routed.md")
        routed_path.write_text(routed_text, encoding="utf-8")
        written_path = routed_path

    return RouteResult(
        source_file=md_path.name,
        tables=tables,
        original_text=original_text,
        blocks=blocks,
        routed_text=routed_text,
        output_path=written_path,
    )


if __name__ == "__main__":
    demo = DEFAULT_MD_DIR / "services_hai_bang_khac_nghia.md"
    result = route_document(demo, write=False)
    print(f"=== {result.source_file} blocks={len(result.blocks)} write=False")
    for i, block in enumerate(result.blocks):
        preview = block.text_replaced.replace("\n", " ")[:80]
        print(
            f"[{i}] type={block.type}"
            f" sql_table={block.sql_table}"
            f" reason={block.reason}"
            f"\n    text[:80]={preview!r}"
        )
    joined = "".join(b.text_replaced for b in result.blocks)
    print("join == routed_text?", joined == result.routed_text)