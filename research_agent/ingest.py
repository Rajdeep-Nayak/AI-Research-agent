"""Index the PDFs, Markdown and text files in docs/ into a local Chroma store.

    python -m research_agent.ingest
"""

import os

from research_agent.config import settings


def load_documents(folder: str):
    from langchain_community.document_loaders import PyPDFLoader, TextLoader

    docs = []
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if name.lower().endswith(".pdf"):
            docs.extend(PyPDFLoader(path).load())
        elif name.lower().endswith((".md", ".txt")) and name.lower() != "readme.md":
            docs.extend(TextLoader(path, encoding="utf-8").load())
    return docs


def main() -> None:
    from langchain_chroma import Chroma
    from langchain_openai import OpenAIEmbeddings
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    docs = load_documents(settings.docs_dir)
    if not docs:
        print(f"No PDF, .md or .txt files found in {settings.docs_dir}/")
        return
    chunks = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150).split_documents(docs)
    Chroma.from_documents(
        chunks,
        OpenAIEmbeddings(model=settings.embedding_model),
        persist_directory=settings.chroma_dir,
    )
    print(f"Indexed {len(chunks)} chunks from {len(docs)} pages into {settings.chroma_dir}/")


if __name__ == "__main__":
    main()
