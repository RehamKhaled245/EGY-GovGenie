"""
FAISS Vector Store wrapper — save, load, and search the knowledge base.

FAISS stores document chunks as vectors on disk.
Once built by indexer.py, it is loaded here and queried by the retriever.

Usage:
    from govgenie.core.vectorstore import VectorStoreManager
    vs = VectorStoreManager()
    vs.load()
    results = vs.similarity_search("how to register a business", k=4)
"""
import os
from pathlib import Path
from typing import List

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from govgenie.core.embeddings import get_embeddings
from govgenie.config.settings import settings


class VectorStoreManager:
    """Manages the FAISS vector store — build, save, load, search."""

    def __init__(self):
        self.embeddings = get_embeddings()
        self.store_path = Path(settings.vector_db_path)
        self.index_name = "govgenie_index"
        self.vectorstore: FAISS | None = None

    def build(self, documents: List[Document]) -> None:
        """
        Build a new FAISS index from a list of LangChain Document objects.
        Call this once after ingestion, not on every run.
        """
        print(f"Building FAISS index from {len(documents)} chunks...")
        self.vectorstore = FAISS.from_documents(documents, self.embeddings)
        self._save()
        print(f"Index saved to {self.store_path}")

    def load(self) -> None:
        """Load an existing FAISS index from disk."""
        index_file = self.store_path / f"{self.index_name}.faiss"
        if not index_file.exists():
            raise FileNotFoundError(
                f"No FAISS index found at {self.store_path}.\n"
                f"Run the ingestion pipeline first:\n"
                f"  python -m govgenie.ingestion.indexer"
            )
        self.vectorstore = FAISS.load_local(
            str(self.store_path),
            self.embeddings,
            index_name=self.index_name,
            allow_dangerous_deserialization=True,
        )
        print(f"FAISS index loaded from {self.store_path}")

    def similarity_search(self, query: str, k: int = 4) -> List[Document]:
        """
        Retrieve the top-k most relevant document chunks for a query.
        k=4 is a good default — enough context without overloading the prompt.
        """
        if self.vectorstore is None:
            raise RuntimeError("Vector store not loaded. Call load() first.")
        return self.vectorstore.similarity_search(query, k=k)

    def _save(self) -> None:
        self.store_path.mkdir(parents=True, exist_ok=True)
        self.vectorstore.save_local(str(self.store_path), index_name=self.index_name)
