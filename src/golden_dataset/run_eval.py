from pathlib import Path
import json
import pandas as pd
from eval.generate_qa import append_pretty_json
from pipeline.reranker import reranker
from pipeline.generator import ask
from pipeline.retriever import (
    bm25_search, 
    generate_fusion_queries, 
    get_all_documents, 
    get_retriever, 
    load_store, 
    rrf_fuse, 
    search
)
from datasets import Dataset
from ragas import evaluate

# 🔴 FIX 1: Import đúng tên của RAGAS metrics (không có dấu _ ở đầu)
from ragas.metrics import (
    _answer_relevance,
    _context_precision,
    _context_recall,
    _faithfulness,
)

file_path = Path("src/golden_dataset/clinic_qa.jsonl")
file_path.parent.mkdir(parents=True, exist_ok=True)
pathRAG = Path("src/golden_dataset/clinic_RAG.jsonl")
pathRAG.parent.mkdir(parents=True, exist_ok=True)


def setResponseRag(retrieved_context: list[str], question: str, answer_RAG: str, ground_truth: str) -> None:
    record = {
        "question": question,
        "contexts": retrieved_context,
        "answer": answer_RAG,
        "ground_truth": ground_truth
    }
    append_pretty_json(pathRAG, record)


def collect_rag_predictions(file_path: Path) -> None:
    text = file_path.read_text(encoding="utf-8").strip()
    decoder = json.JSONDecoder()    
    idx = 0
    store = load_store()
    vector_retriever = get_retriever(store)
    all_docs = get_all_documents(store)
    count = 0
    
    while idx < len(text):
        if count > 5:  # Đang test 5 câu mẫu
            break
        obj, end = decoder.raw_decode(text, idx)
        question = obj.get("question", "").strip()
        ground_truth = obj.get("ground_truth", "").strip()
        idx = end
        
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
        retrieved_context = [c.page_content for c in rerank_result]
        
        setResponseRag(retrieved_context, question, result_response.answer, ground_truth)
        count += 1
        
        while idx < len(text) and text[idx].isspace():
            idx += 1


# 🔵 BƯỚC MỚI: Hàm đọc kết quả RAG đã thu thập và chạy RAGAS
def runEvaluationDataSet(path_rag_file: Path):
    print("--> Bắt đầu load dữ liệu từ clinic_RAG.jsonl...")Ư
    
    questions = []
    answers = []
    contexts = []
    ground_truths = []
    
    text = path_rag_file.read_text(encoding="utf-8").strip()
    decoder = json.JSONDecoder()
    idx = 0
    
    # Parse file JSONL/Pretty-JSON đệm
    while idx < len(text):
        obj, end = decoder.raw_decode(text, idx)
        questions.append(obj.get("question", ""))
        answers.append(obj.get("answer", ""))
        contexts.append(obj.get("contexts", []))
        ground_truths.append(obj.get("ground_truth", ""))
        idx = end
        while idx < len(text) and text[idx].isspace():
            idx += 1

    # Dựng dict khớp 4 field yêu cầu của RAGAS
    data_dict = {
        "question": questions,
        "answer": answers,
        "contexts": contexts,
        "ground_truth": ground_truths
    }

    # 1. Chuyển thành Hugging Face Dataset
    eval_dataset = Dataset.from_dict(data_dict)
    
    print("--> Đang gửi dữ liệu tới RAGAS Evaluator (LLM Judge)...")
    
    # 2. Chạy RAGAS Evaluate
    results = evaluate(
        dataset=eval_dataset,
        metrics=[
            _faithfulness,
            _answer_relevance,
            _context_precision,
            _context_recall,
        ],
        show_progress=True
    )
    
    print("\n=================== RAGAS EVALUATION RESULT ===================")
    print(results)
    print("===============================================================\n")

    # 3. Xuất kết quả ra file CSV để phân tích từng câu
    df = results.to_pandas()
    output_csv = path_rag_file.parent / "ragas_evaluation_report.csv"
    df.to_csv(output_csv, index=False, encoding="utf-8-sig")
    print(f"--> Đã lưu báo cáo đánh giá chi tiết vào: {output_csv}")


if __name__ == "__main__":
    # Bước 1: Thu thập predictions từ RAG Pipeline và lưu vào file đệm
    # print("=== STEP 1: Running RAG Pipeline Inferences ===")
    # collect_rag_predictions(file_path)
    
    # Bước 2: Đọc file đệm và chạy RAGAS Evaluation
    print("\n=== STEP 2: Running RAGAS Evaluation ===")
    runEvaluationDataSet(pathRAG)