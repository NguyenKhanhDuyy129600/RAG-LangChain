from pydantic import BaseModel
from pipeline.generator import RagAnswer, ask
from pipeline.reranker import reranker
from pipeline.retriever import bm25_search, generate_fusion_queries, rrf_fuse, search
from pipeline.cache import check_cacheRedis, setRedis

class AnswerResponse(BaseModel):
    cached: bool
    rag_result: RagAnswer

def answer_query(question: str, all_docs, vector_retriever) -> AnswerResponse | None:
    redisAnswer = check_cacheRedis(question, threshold = 0.95)
    if redisAnswer == None:
        hybrid_result = None
        fusion_qrs = generate_fusion_queries(question)
        for qr in fusion_qrs:
            list_bm25 = bm25_search(all_docs, qr)
            list_vector = search(vector_retriever, qr)
            hybrid_i = rrf_fuse(list_bm25, list_vector)
            if hybrid_result is None:
                hybrid_result = hybrid_i
            else:
                hybrid_result = rrf_fuse(hybrid_result, hybrid_i)

        rerank_result = reranker(hybrid_result, question)
        result_response = ask(rerank_result, question)
        setRedis(question, result_response.answer)
        return AnswerResponse(cached=False, rag_result=result_response)
    if type(redisAnswer) == str:
        result_response = RagAnswer(answer=redisAnswer, citations=[])
        return AnswerResponse(cached=True, rag_result=result_response)
    return None
