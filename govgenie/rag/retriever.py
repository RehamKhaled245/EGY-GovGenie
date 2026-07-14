"""
Retriever — queries the FAISS index and returns relevant document chunks.
This is a thin wrapper around VectorStoreManager that keeps the retriever
as a reusable object (loaded once, queried many times — not reloaded per request).

Usage:
    from govgenie.rag.retriever import Retriever
    retriever = Retriever()
    results = retriever.retrieve("how to register import business Cairo")
"""
import re
from typing import List
from langchain_core.documents import Document
from govgenie.core.vectorstore import VectorStoreManager

# Metadata fields checked for literal keyword overlap with the query.
# These come straight from our CSV columns (load_csv keeps every column as metadata).
_NAME_FIELDS = ("service_name", "service_name_ar", "english_keywords", "arabic_keywords")


def _tokenize(text: str) -> set[str]:
    """Lowercase word tokens, Arabic + Latin, 2+ chars."""
    return set(re.findall(r"[\w\u0600-\u06FF]{2,}", str(text).lower()))


class Retriever:
    """
    Loads the FAISS index once and exposes a retrieve() method.
    Instantiate once per application startup, not per request.
    """

    def __init__(self, k: int = 4):
        """
        Args:
            k: number of chunks to retrieve per query.
               4 is a safe default — enough context, fits in most prompts.
        """
        self.k = k
        self._vs = VectorStoreManager()
        self._vs.load()

    def _keyword_overlap_score(self, query_tokens: set[str], doc: Document) -> int:
        """
        Count literal keyword overlap between the query and a document's service
        name / keyword metadata.

        Why: pure semantic similarity can confuse services that share a common
        word — e.g. a query about "بطاقة الرقم القومي" (national ID card) can
        rank "البطاقة الضريبية" (tax card) highly too, since both contain
        "بطاقة" (card) and have similar operational tags. Literal name overlap
        is a cheap, reliable tie-breaker for exactly this kind of confusion.
        """
        haystack = " ".join(str(doc.metadata.get(f, "")) for f in _NAME_FIELDS)
        return len(query_tokens & _tokenize(haystack))

    def retrieve(self, query: str, k: int | None = None) -> List[Document]:
        """
        Retrieve the most relevant document chunks for a query.

        Casts a wider net (k=15+) than requested, then re-ranks by literal
        keyword overlap with the service name — falling back to plain semantic
        ranking if nothing overlaps literally (so this never makes results worse,
        only more precise when it can be).

        Args:
            query: citizen's request or any search string
            k    : override default number of results

        Returns:
            List of Document objects with .page_content and .metadata
        """
        target_k = k or self.k
        broad_results = self._vs.similarity_search(query, k=max(target_k * 4, 15))

        query_tokens = _tokenize(query)
        reranked = sorted(
            broad_results,
            key=lambda d: self._keyword_overlap_score(query_tokens, d),
            reverse=True,
        )

        # Only trust the re-ranking if at least the top result actually matched
        # a real keyword — otherwise the original semantic order is just as good.
        if reranked and self._keyword_overlap_score(query_tokens, reranked[0]) > 0:
            return reranked[:target_k]
        return broad_results[:target_k]

    def retrieve_as_text(self, query: str, k: int | None = None) -> str:
        """
        Retrieve chunks and join them into a single string.
        Use this when you need to inject context directly into a prompt.
        """
        docs = self.retrieve(query, k=k)
        parts = []
        for i, doc in enumerate(docs, 1):
            source = doc.metadata.get("source", "unknown")
            parts.append(f"[Source {i}: {source}]\n{doc.page_content}")
        return "\n\n---\n\n".join(parts)

    def get_best_score(self, query: str) -> float:
        """
        بيرجع أفضل L2 distance score لأقرب نتيجة في FAISS.
        رقم صغير = تطابق قوي. رقم كبير = تطابق ضعيف/مفيش تطابق حقيقي.
        بيرجع infinity لو الـ index فاضي (يعني هينفعنا نلجأ لبحث خارجي فورًا).

        هذا الرقم يُستخدم في RAGChain.run() لتحديد هل نعتمد على الداتا
        الداخلية (FAISS) أو نلجأ لبحث خارجي على الإنترنت.
        """
        results = self._vs.vectorstore.similarity_search_with_score(query, k=1)
        if not results:
            return float("inf")
        return results[0][1]