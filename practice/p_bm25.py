from rank_bm25 import BM25Okapi
# 3 "chunk" giả trong kho
chunks_list = [
    "Laser Fractional gia 4500000",
    "Skin Cleaning 800000 nan mun",
    "Gio mo cua 9h den 21h",
]
# --- Bước 1: tách mỗi câu thành list từ ---
tokenized_chunks_list = []
for doc in chunks_list:
    words = doc.split()          # "a b c" → ["a", "b", "c"]
    tokenized_chunks_list.append(words)
# --- Bước 2: tạo máy chấm điểm BM25 ---
bm25 = BM25Okapi(tokenized_chunks_list)
# --- Bước 3: tách query thành từ, lấy điểm từng chunk ---
query = "nan mu"
query_words = query.split()
scores = bm25.get_scores(query_words)   # 1 điểm cho mỗi chunk (theo thứ tự chunks_list)
# --- Bước 4: ghép (điểm, câu) rồi xếp điểm cao → thấp ---
pairs = []
i = 0
for doc in chunks_list:
    pairs.append((scores[i], doc))
    i = i + 1
pairs.sort(reverse=True)
print("Điểm từng chunk (cao → thấp):")
for score, doc in pairs:
    print(score, "→", doc)
print("---")
print("Top 1:", pairs[0][0])
