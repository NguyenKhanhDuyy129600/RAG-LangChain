from langchain_core.documents import Document
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

def split_parents(doc: Document) -> list[Document]:
    header_to_split_on = [
        ("#", "H1"),
        ("##", "H2"),
        ("###", "H3"),
    ]
    splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=header_to_split_on,
        strip_headers=False
    )
    parent_sections = splitter.split_text(doc.page_content)
    source = doc.metadata.get("source", "unknow")

    parents: list[Document] = []

    for i, section in enumerate(parent_sections):
        merged_metadata = {**doc.metadata, **section.metadata}
        merged_metadata["parent_id"] = f"{source}::parent{i}"
        parents.append(
            Document(
                page_content=section.page_content,
                metadata=merged_metadata
            )
        )

    return parents


def split_children(parent: Document) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=400, 
        chunk_overlap=50,
        separators=["\n\n", "\n", ". ", " ", ""]
        ) 
    parent_id = parent.metadata["parent_id"]
    pieces = splitter.split_text(text=parent.page_content)
    children: list[Document] = []
    for j, piece in enumerate(pieces):
        meta = {
            **parent.metadata,
            "parent_id": parent_id,
            "child_id": f"{parent_id}:: child{j}"
        }
        children.append(
            Document(
                page_content=piece,
                metadata=meta
            )
        )
    return children

def build_parent_child(docs: list[Document]) -> tuple[list[Document], list[Document]]:
    parents: list[Document] = []
    children: list[Document] = []
    for doc in docs:
        for parent in split_parents(doc):
            parents.append(parent)
            children.extend(split_children(parent))
    return parents, children

if __name__ == "__main__":
    from pathlib import Path
    md_path = Path("data/processed/quy_trinh_kham_benh.md")
    text = md_path.read_text(encoding="utf-8")
    doc = Document(
        page_content=text,
        metadata={"source": md_path.name, "visibility": "public"},
    )
    parents, children = build_parent_child([doc])
    print(f"parents={len(parents)} children={len(children)}")
    for parent in parents:
        pid = parent.metadata["parent_id"]
        kids = [c for c in children if c.metadata["parent_id"] == pid]
        print(f"\n===== PARENT {pid} =====")
        print(parent.page_content)
        print(f"--- {len(kids)} children ---")
        for i, child in enumerate(kids):
            print(f"\n--- child[{i}] {child.metadata.get('child_id')} ---")
            print(child.page_content)


