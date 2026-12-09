"""Build a Chroma store from document chunks."""

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_ollama import OllamaEmbeddings

from ingestion.config import Settings


def build_store(chunks: list[Document]) -> Chroma:
    """Embed ``chunks`` and persist them to the configured Chroma directory."""
    embedding = OllamaEmbeddings(
        model=Settings.EMBEDDINGS_MODEL,
        base_url=Settings.OLLAMA_BASE_URL,
    )
    return Chroma.from_documents(chunks, embedding, persist_directory=Settings.CHROMA_PERSIST_DIR)


if __name__ == "__main__":
    from parser import parse_document
    from chunker import split_markdown

    folder = "data/raw"
    markdowns = parse_document(folder)
    all_chunks = []
    for markdown in markdowns:
        all_chunks.extend(split_markdown(markdown))
    embedder = build_store(all_chunks)
