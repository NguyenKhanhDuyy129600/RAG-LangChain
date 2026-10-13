#!/usr/bin/env python3
"""Sổ giờ học — hook ghi mốc thời gian cho rule `study-pacing` đọc.

Script CHỈ ghi dữ liệu, không quyết định gì. Mọi chính sách (ngưỡng cảnh báo,
thang chặn, giao thức tái nhập) nằm trong `.cursor/rules/study-pacing.mdc`.

Ngày học tính theo mốc 12:00 trưa: block 21:30 → 01:30 đếm là MỘT ngày học,
nhãn theo ngày bắt đầu — khớp lịch sinh hoạt đêm.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
# Đuôi .txt, nội dung là JSON: giữ file luôn đọc được kể cả khi `.cursorignore` chặn `*.json`.
LEDGER_PATH = REPO_ROOT / "roadmap_docs" / "STUDY_LEDGER.txt"

STUDY_DAY_CUTOVER_HOUR = 12
NEW_BLOCK_GAP_MINUTES = 90
MIN_MINUTES_FOR_STUDY_DAY = 10
# Ngày tải nặng để tính nghỉ chống burnout.
MIN_MINUTES_FOR_STREAK_DAY = 60
# Nghỉ chống burnout khi chuỗi ngày nặng đạt ngưỡng (user chốt 2026-10-12: 5).
MAX_HEAVY_STREAK_BEFORE_REST = 5
STREAK_KINDS = frozenset({"session", "build"})

AGENT_WRITTEN_FIELDS = (
    "kind",
    "label",
    "gate_score",
    "sleep_hours",
    "recall_ok",
    "exercise",
)

DEFAULT_LEDGER = {
    "version": 1,
    "note": (
        "Hook tự ghi: wall_minutes, blocks, current_block, derived. "
        "AI ghi tay: kind/label/gate_score/sleep_hours/recall_ok/next_first_action."
    ),
    "config": {
        "study_day_cutover_hour": STUDY_DAY_CUTOVER_HOUR,
        "new_block_gap_minutes": NEW_BLOCK_GAP_MINUTES,
        "min_minutes_for_study_day": MIN_MINUTES_FOR_STUDY_DAY,
        "min_minutes_for_streak_day": MIN_MINUTES_FOR_STREAK_DAY,
        "max_heavy_streak_before_rest": MAX_HEAVY_STREAK_BEFORE_REST,
        "streak_kinds": sorted(STREAK_KINDS),
        "break_due_minutes": 75,
        "sleep_window_start": "02:00",
        "week_shape": "4 session + 1 build + 2 rest",
        "two_blocks_per_day": True,
        "exercise_between_blocks": True,
        "exercise_min_minutes": 25,
        "exercise_proof": "photo_in_chat",
    },
    "experiment": {
        "phase": "baseline",
        "heavy_block_cap_minutes": 240,
        "week_started": None,
        "history": [],
    },
    "current_block": None,
    "days": {},
    "derived": {},
    "next_first_action": None,
}


def study_day_of(ts: datetime) -> str:
    anchor = ts if ts.hour >= STUDY_DAY_CUTOVER_HOUR else ts - timedelta(days=1)
    return anchor.strftime("%Y-%m-%d")


def blank_day() -> dict:
    day = {"wall_minutes": 0, "closed_minutes": 0, "blocks": 0, "warn_level_max": 0}
    day.update({field: None for field in AGENT_WRITTEN_FIELDS})
    return day


def load_ledger() -> dict:
    fresh = json.loads(json.dumps(DEFAULT_LEDGER))
    if not LEDGER_PATH.exists():
        return fresh
    try:
        data = json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError, ValueError):
        return fresh
    if not isinstance(data, dict):
        return fresh
    for key, value in fresh.items():
        data.setdefault(key, value)
    return data


def counted_as_study(days: dict, key: str) -> bool:
    """Ngày thực sự có học ≥10 phút — dùng cho chuỗi duy trì và gap tái nhập."""
    entry = days.get(key)
    if not isinstance(entry, dict) or entry.get("kind") == "rest":
        return False
    if entry.get("kind") not in STREAK_KINDS:
        return False
    return entry.get("wall_minutes", 0) >= MIN_MINUTES_FOR_STUDY_DAY


def counted_as_heavy(days: dict, key: str) -> bool:
    """Ngày học nặng ≥60 phút — chỉ dùng để tính nghỉ chống burnout."""
    entry = days.get(key)
    if not isinstance(entry, dict) or entry.get("kind") == "rest":
        return False
    kind = entry.get("kind")
    if kind not in STREAK_KINDS:
        return False
    return entry.get("wall_minutes", 0) >= MIN_MINUTES_FOR_STREAK_DAY


def recompute_derived(ledger: dict, today: str) -> None:
    days = ledger["days"]
    cfg = ledger.get("config") if isinstance(ledger.get("config"), dict) else {}
    heavy_min = int(cfg.get("min_minutes_for_streak_day", MIN_MINUTES_FOR_STREAK_DAY))
    rest_after = int(cfg.get("max_heavy_streak_before_rest", MAX_HEAVY_STREAK_BEFORE_REST))

    cursor = datetime.strptime(today, "%Y-%m-%d")
    study_streak = 0
    while counted_as_study(days, cursor.strftime("%Y-%m-%d")):
        study_streak += 1
        cursor -= timedelta(days=1)

    cursor = datetime.strptime(today, "%Y-%m-%d")
    heavy_streak = 0
    while counted_as_heavy(days, cursor.strftime("%Y-%m-%d")):
        heavy_streak += 1
        cursor -= timedelta(days=1)

    last_non_study = None
    probe = datetime.strptime(today, "%Y-%m-%d") - timedelta(days=1)
    for _ in range(60):
        key = probe.strftime("%Y-%m-%d")
        if not counted_as_study(days, key):
            last_non_study = key
            break
        probe -= timedelta(days=1)

    gap = None
    probe = datetime.strptime(today, "%Y-%m-%d") - timedelta(days=1)
    for step in range(1, 366):
        if counted_as_study(days, probe.strftime("%Y-%m-%d")):
            gap = step
            break
        probe -= timedelta(days=1)

    ledger["derived"] = {
        "study_day": today,
        "streak_study_days": study_streak,
        "streak_heavy_days": heavy_streak,
        "study_streak_rule": (
            f"kind in {sorted(STREAK_KINDS)} và "
            f"wall_minutes>={MIN_MINUTES_FOR_STUDY_DAY}"
        ),
        "heavy_streak_rule": (
            f"kind in {sorted(STREAK_KINDS)} và wall_minutes>={heavy_min}"
        ),
        "last_non_study_day": last_non_study,
        "days_since_previous_study": gap,
        "reentry_protocol_due": bool(gap and gap >= 2),
        "rest_day_overdue": heavy_streak >= rest_after,
        "max_heavy_streak_before_rest": rest_after,
    }


def update(event: str, now: datetime) -> None:
    ledger = load_ledger()
    today = study_day_of(now)
    day = ledger["days"].setdefault(today, blank_day())
    for key, value in blank_day().items():
        day.setdefault(key, value)

    stamp = now.isoformat(timespec="seconds")
    block = ledger.get("current_block")

    def open_block() -> dict:
        day["blocks"] += 1
        return {
            "study_day": today,
            "started_at": stamp,
            "last_activity_at": stamp,
            "elapsed_minutes": 0,
            "prompt_count": 0,
        }

    if not isinstance(block, dict) or block.get("study_day") != today:
        block = open_block()
    else:
        idle = now - datetime.fromisoformat(block["last_activity_at"])
        if idle > timedelta(minutes=NEW_BLOCK_GAP_MINUTES):
            day["closed_minutes"] += block.get("elapsed_minutes", 0)
            block = open_block()

    block["last_activity_at"] = stamp
    started = datetime.fromisoformat(block["started_at"])
    block["elapsed_minutes"] = max(0, int((now - started).total_seconds() // 60))
    if event == "beforeSubmitPrompt":
        block["prompt_count"] += 1

    day["wall_minutes"] = day["closed_minutes"] + block["elapsed_minutes"]
    ledger["current_block"] = block
    recompute_derived(ledger, today)

    LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
    LEDGER_PATH.write_text(
        json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def main() -> int:
    sys.stdin.read()  # hook gửi JSON qua stdin; sổ giờ không cần nội dung
    event = sys.argv[1] if len(sys.argv) > 1 else "unknown"
    try:
        update(event, datetime.now())
    except Exception as exc:  # fail open: sổ giờ lỗi không được chặn phiên học
        print(f"study_clock: {exc}", file=sys.stderr)
    print("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
