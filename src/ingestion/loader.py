"""Legacy directory loader scratch file.

NOTE: This file references ``split_documents`` which is not defined/imported.
It is kept for reference only and is not part of the production pipeline.
"""

from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader

loader = DirectoryLoader(
    path="./data/raw",
    glob="**/*.pdf",
    loader_cls=PyPDFLoader,
    show_progress=True,
    use_multithreading=True,
)
docs = loader.load()
chunks = split_documents(docs)
print(f"{len(docs)} pages -> {len(chunks)} chunks")

print(docs)
print(len(docs))

for doc in docs[:5]:
    print(doc.metadata.get("category"), "→", doc.page_content[:80])

loader = DirectoryLoader(
    path="./data/raw",
    glob="**/*.*",
    show_progress=True,
    use_multithreading=True,
    loader_cls=PyPDFLoader,
)

docs = loader.load()
chunks = split_documents(docs)

print(f"{len(docs)} pages -> {len(chunks)} chunks")
