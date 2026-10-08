from langchain_core.documents import Document
from langchain_text_splitters import MarkdownHeaderTextSplitter
from ingestion.parser import parse_document

def split_markdown (markdown: str)-> list[Document]:
    split = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("#","H1"),("##","H2"),("###","H3"),("####","H4"),("#####","H5"),("######","H6")],
        strip_headers=False,   # giữ dòng tiêu đề trong page_content để được embed
    )
    chunks = split.split_text(markdown)
    return chunks

if __name__ == "__main__":
    folder = "data/raw"
    markdowns = parse_document(folder)   # list[str], mỗi phần tử = markdown 1 PDF
    for markdown in markdowns:
        result = split_markdown(markdown)
        print(len(result))               # số chunk của file này
        print(result[0])                 # chunk đầu để soi metadata
