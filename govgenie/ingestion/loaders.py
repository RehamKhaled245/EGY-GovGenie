"""
Document Loaders — read raw files from data/raw/ into LangChain Documents.

Supported formats: PDF, TXT, Markdown, CSV.
Add more formats here as needed (e.g. DOCX, HTML).

CSV files with a "rag_context_text" column (e.g. egy_govgenie_unified_services.csv,
egy_govgenie_faq_embedding_docs.csv) are loaded row-by-row: that column becomes the
searchable text, and every other column is kept as metadata (fees, required_documents,
service_id, etc.) so agents like DMA can use it later.

Usage:
    from govgenie.ingestion.loaders import load_all_documents
    docs = load_all_documents()
"""
from pathlib import Path
from typing import List

import pandas as pd
from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from govgenie.config.settings import settings


def load_pdf(file_path: str | Path) -> List[Document]:
    """Load a PDF file — each page becomes one Document."""
    loader = PyPDFLoader(str(file_path))
    return loader.load()


def load_text(file_path: str | Path) -> List[Document]:
    """Load a plain text or markdown file."""
    loader = TextLoader(str(file_path), encoding="utf-8")
    return loader.load()


def load_csv(file_path: str | Path) -> List[Document]:
    """
    Load a CSV file — each row becomes one Document.

    If a "rag_context_text" column exists (our unified services / FAQ exports),
    that column is used as the Document's searchable text, and every other
    column is kept as metadata (fees, required_documents, service_id, etc.).

    Otherwise, falls back to joining all columns into one text block per row.
    """
    df = pd.read_csv(file_path, encoding="utf-8-sig")
    documents: List[Document] = []

    has_rag_column = "rag_context_text" in df.columns

    for _, row in df.iterrows():
        row_dict = row.to_dict()

        if has_rag_column:
            page_content = str(row_dict.pop("rag_context_text"))
        else:
            page_content = "\n".join(
                f"{col}: {val}" for col, val in row_dict.items() if pd.notna(val)
            )

        # Keep every remaining column as metadata — drop NaN/empty values
        metadata = {k: v for k, v in row_dict.items() if pd.notna(v)}
        metadata["source"] = str(file_path)

        documents.append(Document(page_content=page_content, metadata=metadata))

    return documents


def load_all_documents(subfolder: str = "") -> List[Document]:
    """
    Load every supported file from data/raw/ (or a subfolder of it).

    Args:
        subfolder: e.g. "regulations" or "procedures". Empty = load all.

    Returns:
        List of LangChain Document objects with metadata (source path, page).
    """
    base = Path(settings.raw_data_path)
    search_path = base / subfolder if subfolder else base

    if not search_path.exists():
        raise FileNotFoundError(f"Raw data path not found: {search_path}")

    documents: List[Document] = []
    supported = {
        ".pdf": load_pdf,
        ".txt": load_text,
        ".md": load_text,
        ".csv": load_csv,
    }

    for file_path in sorted(search_path.rglob("*")):
        suffix = file_path.suffix.lower()
        if suffix in supported:
            print(f"Loading: {file_path.name}")
            try:
                docs = supported[suffix](file_path)
                # Tag each document with its source file for citation later
                # (load_csv already sets "source"; this keeps PDF/TXT consistent)
                for doc in docs:
                    doc.metadata.setdefault("source", str(file_path))
                documents.extend(docs)
            except Exception as e:
                print(f"  ⚠️  Skipped {file_path.name}: {e}")

    print(f"\nLoaded {len(documents)} documents from {search_path}")
    return documents