import sqlite3
from pathlib import Path

from pipeline.retriever import load_store

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "public" / "sql" / "clinic.db"
SCORE_THRESHOLD = 1.0
TOP_K = 7


def lookup_service(service: str = "", service_id: str = "") -> dict:
    """Resolve a service by exact ID or by semantic recall.

    Args:
        service: Free-text service description used for vector recall.
        service_id: Exact service identifier. When provided, this takes
            precedence over ``service``.

    Returns:
        Exact mode returns one service record with price details. Recall mode
        returns candidate matches without prices so callers can confirm the
        service before quoting it.
    """
    # Exact mode: return the authoritative SQL row for a known service_id.
    if service_id:
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute(
                "SELECT service_id, service_name, price_vnd, unit FROM services WHERE service_id = ?",
                (service_id,)
            )
            row = cur.fetchone()

        if row is None:
            return {"status": "not_found", "service_id": service_id}
        return {
            "status": "success",
            "service_id": row["service_id"],
            "service_name": row["service_name"],
            "price_vnd": row["price_vnd"],
            "unit": row["unit"],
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
