"""Chunking: split routed bundle blocks into parent/child Documents."""

from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

from ingestion.bundle import Bundle, bundle_path, load_bundle
from ingestion.quality import IngestMetadata
from ingestion.table_route_exec import route_document


def split_parents(doc: Document) -> list[Document]:
    """Split a document into parent sections by markdown headings."""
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
    source = doc.metadata.get("source", "unknown")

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
    """Split a parent document into smaller child chunks."""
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
            "child_id": f"{parent_id}::child{j}"
        }
        children.append(
            Document(
                page_content=piece,
                metadata=meta
            )
        )
    return children


def build_parent_child(docs: list[Document]) -> tuple[list[Document], list[Document]]:
    """Build parent and child document lists from raw documents."""
    parents: list[Document] = []
    children: list[Document] = []
    for doc in docs:
        for parent in split_parents(doc):
            parents.append(parent)
            children.extend(split_children(parent))
    return parents, children


def documents_from_blocks(
    bundle: Bundle | dict,
    default_meta: IngestMetadata | None = None,
) -> tuple[list[Document], list[Document], dict[str, Document]]:
    """Convert bundle blocks into parent/child Documents.

    Args:
        bundle: Bundle model or dict to chunk.
        default_meta: Optional ingest metadata merged into every document.

    Returns:
        ``(parents, children, parent_store)`` where ``parent_store`` maps
        ``parent_id`` to its parent Document.
    """
    if isinstance(bundle, dict):
        bundle = Bundle.model_validate(bundle)

    doc_id = bundle.doc_id
    pages_meta = {p.page: p.metadata for p in bundle.pages}
    base_meta = (
        default_meta.model_dump(mode="json") if default_meta is not None else {}
    )

    parents: list[Document] = []
    children: list[Document] = []

    # Enumerate before skipping review blocks so parent_id stays stable.
    for bi, block in enumerate(bundle.blocks or []):
        if block.type == "review":
            continue

        page_meta = (
            pages_meta.get(block.page) if block.page is not None else None
        ) or {}
        metadata = {**base_meta, **page_meta}
        metadata["doc_id"] = doc_id
        metadata["source"] = page_meta.get("source") or doc_id
        metadata["block_type"] = block.type
        if block.page is not None:
            metadata["page"] = block.page
        if block.sql_table:
            metadata["sql_table"] = block.sql_table
        if block.reason:
            metadata["route_reason"] = block.reason

        if block.type == "sql_catalog":
            # One SQL block becomes one parent (no heading split) so metadata
            # stays intact for catalog retrieval.
            metadata["parent_id"] = f"{doc_id}::b{bi}::p0"
            parent = Document(page_content=block.text_replaced, metadata=metadata)
            parents.append(parent)
            children.extend(split_children(parent))
            continue

        # Narrative blocks are split by their internal markdown headings.
        seed = Document(page_content=block.text_replaced, metadata=metadata)
        for j, parent in enumerate(split_parents(seed)):
            parent_meta = {
                **parent.metadata,
                "parent_id": f"{doc_id}::b{bi}::p{j}",
            }
            parent = Document(
                page_content=parent.page_content,
                metadata=parent_meta,
            )
            parents.append(parent)
            children.extend(split_children(parent))

    parent_store = {p.metadata["parent_id"]: p for p in parents}
    return parents, children, parent_store


def chunk_bundle(
    bundle_path_: Path | str,
    default_meta: IngestMetadata | None = None,
) -> tuple[list[Document], list[Document], dict[str, Document]]:
    """Chunk a bundle JSON file into parent/child Documents."""
    return documents_from_blocks(load_bundle(Path(bundle_path_)), default_meta)


def chunk_after_execute(
    md_path: Path,
    ingest_meta: IngestMetadata,
    *,
    write: bool = False,
) -> tuple[list[Document], list[Document], dict[str, Document]]:
    """Compatibility wrapper: run routing, then chunk the resulting bundle."""
    route_document(md_path, write=write)
    return documents_from_blocks(load_bundle(bundle_path(md_path.stem)), ingest_meta)


if __name__ == "__main__":
    from ingestion.bundle import bundle_path

    md_path = Path("data/processed/services_hai_bang_khac_nghia.md")
    parents, children, store = chunk_bundle(bundle_path(md_path.stem))

    sql_parents = [p for p in parents if p.metadata.get("sql_table")]
    narr_parents = [p for p in parents if not p.metadata.get("sql_table")]
    print(
        f"parents={len(parents)} children={len(children)} "
        f"sql_parents={len(sql_parents)} narrative_parents={len(narr_parents)}"
    )
    if sql_parents:
        print("sample sql meta:", {
            k: sql_parents[0].metadata.get(k)
            for k in ("block_type", "sql_table", "parent_id", "source")
        })
    if narr_parents:
        print("sample narrative meta:", {
            k: narr_parents[0].metadata.get(k)
            for k in ("block_type", "sql_table", "parent_id", "source")
        })
    if children:
        c0 = children[0]
        p = store[c0.metadata["parent_id"]]
        print("lookup ok?", c0.page_content[:40] in p.page_content)
