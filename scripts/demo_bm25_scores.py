"""Demo BM25Okapi.get_scores — same scoring path as src/pipeline/retriever.py."""

from rank_bm25 import BM25Okapi

# --- toy corpus (3 chunks) ---
docs = [
    "Laser CO2 buổi lẻ giá 4.500.000 đồng tại tầng 2",
    "HIFU Face 600 line giá 8.900.000 đồng phòng tầng 3",
    "Chính sách cọc giữ máy 500.000 hoàn trong 24 giờ",
]

tokenized = [d.split() for d in docs]
bm25 = BM25Okapi(tokenized)

query = "giá Laser bao nhiêu"
q_tokens = query.split()
scores = bm25.get_scores(q_tokens)

print("Query:", query)
print("Tokens:", q_tokens)
print()
print(f"{'i':<3} {'score':>10}  doc")
print("-" * 60)
for i, (score, doc) in enumerate(zip(scores, docs)):
    print(f"{i:<3} {score:>10.4f}  {doc}")

ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)
print()
print("Ranked order (same as bm25_search):")
for rank, (i, score) in enumerate(ranked, start=1):
    print(f"  #{rank}  doc[{i}]  score={score:.4f}")
