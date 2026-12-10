import sqlite3
from pathlib import Path

from pipeline.retriever import load_store

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "public" / "sql" / "clinic.db"
SCORE_THRESHOLD = 1.0
TOP_K = 7


def lookup_service(service: str = "", service_id: str = "") -> dict:
    """Look up dental services. Three modes:

    - No arguments: list the full service catalog with prices —
      use for questions like "có những dịch vụ nào".
    - Pass ``service`` (free-text name, e.g. "teeth cleaning") to get
      candidate matches with IDs and descriptions — no prices.
    - Pass ``service_id`` (exact ID returned by this tool) to get the
      authoritative record including the price.

    Never invent a service_id; always resolve a name via ``service``
    first.

    Args:
        service: Free-text service name for candidate recall.
        service_id: Exact service identifier; takes precedence over
            ``service`` when both are given.

    Returns:
        List mode returns all services with prices. Recall mode returns
        candidate matches without prices. Exact mode returns one service
        record with price details.
    """
    # List mode: no arguments -> full catalog from the services table.
    if not service and not service_id:
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT service_id, service_name, category, price_vnd, unit, "
                "duration_minutes FROM services ORDER BY category, service_name"
            ).fetchall()
        return {
            "status": "success",
            "services": [dict(r) for r in rows],
        }

    # Exact mode: return the authoritative SQL row for a known service_id.
    if service_id:
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute(
                "SELECT service_id, service_name, category, description, "
                "price_vnd, unit, duration_minutes "
                "FROM services WHERE service_id = ?",
                (service_id,)
            )
            row = cur.fetchone()

        if row is None:
            return {"status": "not_found", "service_id": service_id}
        return {
            "status": "success",
            "service_id": row["service_id"],
            "service_name": row["service_name"],
            "category": row["category"],
            "description": row["description"],
            "price_vnd": row["price_vnd"],
            "unit": row["unit"],
            "duration_minutes": row["duration_minutes"],
        }

    # Recall mode: return candidates only; pricing stays out of this path.
    if service:
        store = load_store("service_catalog")
        vectors = store.similarity_search_with_score(service, TOP_K)

        candidates = []
        for doc, score in vectors:
            if score > SCORE_THRESHOLD:
                continue
            meta = doc.metadata
            candidates.append({
                "service_id": meta["service_id"],
                "service_name": meta["service_name"],
                "category": meta["category"],
                "description": meta["description"],
            })

        # Recall metadata has no duration — join the services table so
        # candidates still carry it without exposing prices.
        if candidates:
            ids = [c["service_id"] for c in candidates]
            placeholders = ",".join("?" for _ in ids)
            with sqlite3.connect(DB_PATH) as conn:
                conn.row_factory = sqlite3.Row
                dur_rows = conn.execute(
                    f"SELECT service_id, duration_minutes FROM services "
                    f"WHERE service_id IN ({placeholders})",
                    ids,
                ).fetchall()
            durations = {r["service_id"]: r["duration_minutes"] for r in dur_rows}
            for c in candidates:
                c["duration_minutes"] = durations.get(c["service_id"])

        if not candidates:
            return {"status": "not_found", "candidates": []}
        return {"status": "success", "candidates": candidates}

    return {"status": "not_found", "candidates": []}


if __name__ == "__main__":
    print("--- exact ---")
    print(lookup_service("", "DV_IMPLANT"))
    print(lookup_service("", "DV_KHONG_CO"))
    print("--- recall ---")
    print(lookup_service("cạo vôi"))
    print(lookup_service("trồng răng"))
    print(lookup_service("dịch vụ xyz không tồn tại"))
