def rrf_fuse(docs_a, docs_b, top_n=3):
    scores = {}

    rank = 1
    for doc in docs_a:
        scores[doc] = scores.get(doc, 0) + 1 / (60 + rank)
        rank = rank + 1

    rank = 1
    for doc in docs_b:
        scores[doc] = scores.get(doc, 0) + 1 / (60 + rank)
        rank = rank + 1

    pairs = []
    for doc, score in scores.items():
        pairs.append((score, doc))

    pairs.sort(reverse=True)

    result = []
    for score, doc in pairs[:top_n]:
        result.append(doc)
    return result

if __name__ == "__main__":
    print(rrf_fuse(["X", "Y", "Z"], ["Y", "X", "W"], top_n=4))