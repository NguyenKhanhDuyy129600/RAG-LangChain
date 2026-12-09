"""Interactive CLI for testing the RAG answer pipeline."""

from ingestion.config import Settings
from pipeline.retriever import get_all_documents, get_retriever, load_store
from pipeline.service import answer_query

if __name__ == "__main__":
    store = load_store()
    vector_retriever = get_retriever(store)
    all_docs = get_all_documents(store)
    print(f"Loaded {len(all_docs)} docs from {Settings.CHROMA_PERSIST_DIR}")

    while True:
        query = input("Enter query: ")
        print("===========")
        result_response = answer_query(query, all_docs, vector_retriever)
        if result_response is None:
            print("(no answer)")
            continue
        tag = "===REDIS ANSWER HIT===" if result_response.cached else "===REDIS ANSWER MISS==="
        print(tag)
        print(result_response.rag_result.answer)
