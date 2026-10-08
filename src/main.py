from ingestion.config import Settings
from pipeline.generator import ask
from pipeline.reranker import reranker
from pipeline.retriever import (
    bm25_search,
    generate_fusion_queries,
    get_all_documents,
    get_retriever,
    load_store,
    rrf_fuse,
    search,
)
from pipeline.cache import (
    check_cacheRedis,
    setRedis
)

if __name__ == "__main__":
    store = load_store()
    vector_retriever = get_retriever(store)
    all_docs = get_all_documents(store)
    print(f"Loaded {len(all_docs)} docs from {Settings.CHROMA_PERSIST_DIR}")

    while True:
        query = input("Enter Question: ")
        print("===========")
        redisAnswer = check_cacheRedis(query, threshold = 0.95)
        if redisAnswer == None:
            hybrid_result = None
            fusion_qrs = generate_fusion_queries(query)
            for qr in fusion_qrs:
                list_bm25 = bm25_search(all_docs, qr)
                list_vector = search(vector_retriever, qr)
                hybrid_i = rrf_fuse(list_bm25, list_vector)
                if hybrid_result is None:
                    hybrid_result = hybrid_i
                else:
                    hybrid_result = rrf_fuse(hybrid_result, hybrid_i)

            rerank_result = reranker(hybrid_result, query)
            result_response = ask(rerank_result, query)
            print("===REDIS ANSWER MISS===")
            print("--- ANSWER ---")
            print(result_response)
            # print("--- CITATIONS ---", result_response.citations)
            setRedis(query ,result_response.answer)
        if type(redisAnswer) == str:
            print("===REDIS ANSWER HIT===")
            print(redisAnswer)