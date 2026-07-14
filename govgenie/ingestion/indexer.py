"""
Indexer — orchestrates the full ingestion pipeline.

Run this ONCE whenever you add new documents to data/raw/.
It loads → chunks → embeds → saves the FAISS index.

Usage (from repo root):
    python -m govgenie.ingestion.indexer
    python -m govgenie.ingestion.indexer --subfolder regulations
"""
import argparse
from govgenie.ingestion.loaders import load_all_documents
from govgenie.ingestion.chunking import chunk_documents
from govgenie.core.vectorstore import VectorStoreManager


def run_ingestion(subfolder: str = "") -> None:
    """Full pipeline: load → chunk → embed → save index."""
    print("=" * 50)
    print("EGY-GovGenie Ingestion Pipeline")
    print("=" * 50)

    # Step 1: Load raw documents
    print("\n[1/3] Loading documents...")
    documents = load_all_documents(subfolder=subfolder)
    if not documents:
        print("No documents found. Add files to data/raw/ and try again.")
        return

    # Step 2: Split into chunks
    print("\n[2/3] Chunking documents...")
    chunks = chunk_documents(documents)

    # Step 3: Build and save FAISS index
    print("\n[3/3] Building FAISS index...")
    vs_manager = VectorStoreManager()
    vs_manager.build(chunks)

    print("\n✅ Ingestion complete!")
    print(f"   Documents loaded : {len(documents)}")
    print(f"   Chunks created   : {len(chunks)}")
    print(f"   Index saved to   : {vs_manager.store_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build FAISS index from raw documents")
    parser.add_argument("--subfolder", default="", help="Subfolder inside data/raw/ to index")
    args = parser.parse_args()
    run_ingestion(subfolder=args.subfolder)
