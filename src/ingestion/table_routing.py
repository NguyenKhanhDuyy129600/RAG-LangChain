"""Route bảng markdown → Enum nhánh xử lý & tạo Contract."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from io import StringIO
from pathlib import Path
from typing import Any
import re

import pandas as pd
from markdown_it import MarkdownIt

from ingestion.sql_schema_aliases import SQL_SCHEMA

DEFAULT_MD_DIR = Path("data/processed")
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = str(_PROJECT_ROOT / "data" / "public" / "sql" / "clinic.db")


class TableRoute(str, Enum):
    SQL = "sql"
    REVIEW = "review"


@dataclass(frozen=True)
class MarkdownTableContract:
    source_file: str
    start: int
    end: int
    table_markdown: str
    replacement_text: str


@dataclass(frozen=True)
class RouteDecision:
    """route=None → không SQL/REVIEW → flatten narrative (vector mặc định)."""

    route: TableRoute | None
    sql_table: str | None = None
    reason: str | None = None


@dataclass(frozen=True)
class ProcessedTable:
    contract: MarkdownTableContract
    decision: RouteDecision


# --- 1. CÁC HÀM HELPER ---

def normalize_header(name: str) -> str:
    return " ".join(str(name).strip().lower().split())


def build_alias_lookup(columns: dict[str, list[str]]) -> dict[str, str]:
    lookup: dict[str, str] = {}
    for sql_col, aliases in columns.items():
        lookup[normalize_header(sql_col)] = sql_col
        for alias in aliases:
            lookup[normalize_header(alias)] = sql_col
    return lookup


def map_df_columns_to_sql(df: pd.DataFrame, columns: dict[str, list[str]]) -> dict[str, str]:
    """Output: {sql_col: markdown_col}"""
    lookup = build_alias_lookup(columns)
    mapped: dict[str, str] = {}
    for md_col in df.columns:
        sql_col = lookup.get(normalize_header(md_col))
        if sql_col is None:
            continue
        if sql_col not in mapped:
            mapped[sql_col] = str(md_col)
    return mapped


def _core_hit_status(mapped: dict[str, str], core: list[str]) -> str:
    core_set = set(core)
    matched_core = core_set.intersection(mapped.keys())
    if matched_core == core_set:
        return "full"
    if matched_core:
        return "some"
    return "none"


_PRICE_HEADER = re.compile(r"^\d{1,3}([.,]\d{3})+$")


def headers_look_like_data(df: pd.DataFrame) -> bool:
    """True khi 'header' thực ra là giá trị dữ liệu (mất hàng tên cột)."""
    for col in df.columns:
        name = str(col).strip()
        if _PRICE_HEADER.match(name):
            return True
    return False


# --- 2. HÀM ROUTE ---

def route_table(df: pd.DataFrame, schema: dict[str, Any] = SQL_SCHEMA) -> RouteDecision:
    full_hits: list[str] = []
    partial_reasons: list[str] = []

    for table_name, spec in schema.items():
        mapped = map_df_columns_to_sql(df, spec["columns"])
        status = _core_hit_status(mapped, spec["core"])
        if status == "full":
            full_hits.append(table_name)
        elif status == "some":
            missing = [c for c in spec["core"] if c not in mapped]
            if missing:
                partial_reasons.append(
                    f"Bảng {table_name}: thiếu cột {', '.join(missing)}"
                )
            else:
                partial_reasons.append(f"Bảng {table_name}: khớp một phần core")

    if len(full_hits) == 1:
        return RouteDecision(route=TableRoute.SQL, sql_table=full_hits[0], reason="Khớp đủ cột core")
    if len(full_hits) > 1:
        return RouteDecision(
            route=TableRoute.REVIEW,
            reason=f"Khớp nhiều bảng: {', '.join(full_hits)}",
        )
    if partial_reasons:
        return RouteDecision(route=TableRoute.REVIEW, reason="; ".join(partial_reasons))
    if headers_look_like_data(df):
        return RouteDecision(
            route=TableRoute.REVIEW,
            reason="Header giống dữ liệu (có thể mất tên cột)",
        )
    # Không phải SQL/REVIEW → exec sẽ flatten như narrative
    return RouteDecision(route=None, reason="Không khớp cột core nào")


# --- 3. TRÍCH XUẤT BẢNG + VỊ TRÍ ---

def extract_markdown_tables_with_position(markdown_text: str) -> list[dict]:
    pattern = re.compile(r"((?:^\|.*\|[ \t]*\n?)+)", re.MULTILINE)
    results = []
    for match in pattern.finditer(markdown_text):
        table_str = match.group(0)
        try:
            html = MarkdownIt("gfm-like").disable("linkify").render(table_str)
            df = pd.read_html(StringIO(html))[0]
        except Exception:
            continue
        results.append({
            "start": match.start(),
            "end": match.end(),
            "table_markdown": table_str,
            "df": df,
        })
    return results


if __name__ == "__main__":
    test_file = DEFAULT_MD_DIR / "services_hai_bang_khac_nghia.md"
    if test_file.exists():
        text = test_file.read_text(encoding="utf-8")
        for i, t_data in enumerate(extract_markdown_tables_with_position(text)):
            decision = route_table(t_data["df"])
            route_label = decision.route.value if decision.route else "narrative"
            print(
                f"[{i}] cols={list(t_data['df'].columns)} "
                f"→ {route_label} sql={decision.sql_table} ({decision.reason})"
            )
