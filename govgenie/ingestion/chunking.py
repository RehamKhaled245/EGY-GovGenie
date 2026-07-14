"""
Text Chunking — splits large documents into smaller overlapping chunks.

Why chunk? LLMs have a context limit. A 50-page law document won't fit in
one prompt. We split it into ~500-word chunks, embed each chunk, and at
query time only retrieve the 3-4 most relevant ones.

Overlap (100 tokens) means the boundary between two chunks doesn't cut
a sentence in half and lose meaning.

Usage:
    from govgenie.ingestion.chunking import chunk_documents
    chunks = chunk_documents(documents)
"""
from typing import List
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


def chunk_documents(
    documents: List[Document],
    chunk_size: int = 500,
    chunk_overlap: int = 100,
) -> List[Document]:
    """
    Split a list of Documents into smaller overlapping chunks.

    Args:
        documents   : output from loaders.py
        chunk_size  : target chunk size in characters (~500 chars ≈ 100 words)
        chunk_overlap: how many characters to repeat between adjacent chunks

    Returns:
        List of smaller Document chunks ready for embedding.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        # Try to split on paragraph, then sentence, then word boundaries
        separators=["\n\n", "\n", ".", "،", " ", ""],
    )

    chunks = splitter.split_documents(documents)
    print(f"Split {len(documents)} documents → {len(chunks)} chunks")
    return chunks
