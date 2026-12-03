from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import OllamaEmbeddings
from langchain_openai import ChatOpenAI
from ingestion.config import Settings
from rank_bm25 import BM25Okapi
import json


llm = ChatOpenAI(
        model=Settings.LLM_MODEL,
        api_key=Settings.OPENAI_API_KEY,
        temperature=Settings.TEMPERATURE,
        streaming=True,
    )

def load_store(collection_name: str = "user_store") -> Chroma:
    embedding = OllamaEmbeddings(
        base_url=Settings.OLLAMA_BASE_URL,
        model=Settings.EMBEDDINGS_MODEL,
    )
    return Chroma(
        collection_name=collection_name,
        embedding_function=embedding,
        persist_directory=Settings.CHROMA_PERSIST_DIR,
    )


def get_retriever(store: Chroma, k: int | None = None):
    return store.as_retriever(search_kwargs={"k": k or Settings.RETRIEVE_K})


def search(retriever, query: str) -> list[Document]:
    docs = retriever.invoke(query)
    return docs

def get_all_documents(store: Chroma) -> list[Document]:
    data = store.get()
    texts = data["documents"]
    metas = data["metadatas"]

    result = []
    i = 0
    for text in texts:
        meta = metas[i]
        if meta is None:
            meta = {}
        result.append(Document(page_content=text, metadata=meta))
        i = i + 1
    return result


def bm25_search(
    docs: list[Document], ## input doc list, input: câu hỏi, top-N env, -> output: list chunk, tách token
    query: str,
    top_n: int | None = None,
) -> list[Document]:
    top_n = Settings.RETRIEVE_K if top_n is None else top_n
    tokenized_chunks_list = []
    for doc in docs:
        words = doc.page_content.split()
        tokenized_chunks_list.append(words)
    #{"a", "b", "c"}
    bm25 = BM25Okapi(tokenized_chunks_list)
    scores = bm25.get_scores(query.split())

    pairs = []
    i = 0
    for doc in docs:
        pairs.append((scores[i], doc))
        i += 1
    pairs.sort(key=lambda item: item[0], reverse=True)

    result = []
    for score, doc in pairs[:top_n]:
        result.append(doc)
    return result


def rrf_fuse(
    list_vector: list[Document],
    list_bm25: list[Document],
    top_n: int | None = None,
) -> list[Document]:
    top_n = Settings.RETRIEVE_K if top_n is None else top_n
    scores = {}
    by_key = {}

    rank = 1
    for doc in list_vector:
        content = doc.page_content
        scores[content] = scores.get(content, 0) + 1 / (60 + rank)
        by_key[content] = doc
        rank += 1

    rank = 1
    for doc in list_bm25:
        content = doc.page_content
        scores[content] = scores.get(content, 0) + 1 / (60 + rank)
        by_key[content] = doc
        rank += 1

    pairs = []
    for content, score in scores.items():
        pairs.append((score, content))
    pairs.sort(reverse=True)

    result = []
    for score, content in pairs[:top_n]:
        result.append(by_key[content])
    return result


def generate_hyde_doc(query: str) -> str:
    system_prompt = (
        "Make short fake answer for question. Truth not needed. Use Vietnamese to Respone"
    )
    response = llm.invoke(
        [
            SystemMessage(system_prompt),
            HumanMessage(content=f"Question: {query}"),
        ]
    )
    return response.content

def generate_fusion_queries(query: str) -> list[str]:
    queries = []
    system_prompt = (
        "Paraphrase user question. Same meaning only. No sub-questions. No answer. No explain."
        "Return ONLY JSON array of Vietnamese strings. No markdown. No extra text."
        "Format: [\"bien the 1\", \"bien the 2\", \"bien the 3\", \"bien the 4\"]"
    )
    response = llm.invoke(
        [
            SystemMessage(system_prompt),
            HumanMessage(content=f"Question: {query}"),
        ]
    )
    raw = response.content
    queries = json.loads(raw)
    return queries


def decompose_query (query: str) -> list:
    subs = []
    system_prompt = (
    "You decompose the user question into independent sub-questions. Do NOT answer. Return ONLY a JSON array of question strings..."
)
    response = llm.invoke([
        SystemMessage(system_prompt),
        HumanMessage(content=f"Question: {query}"),
    ])
    raw = response.content
    subs = json.loads(raw)
    return subs 



if __name__ == "__main__":
    while True:
      query = input("Enter Question: ")
      query_plit = generate_fusion_queries(query)
      print(query_plit)
        