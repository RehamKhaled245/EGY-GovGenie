"""
Web Search Fallback
--------------------
بحث مجاني على الإنترنت (DuckDuckGo، بدون API key) يُستخدم فقط لما
الـ FAISS knowledge base الداخلية مالقاش تطابق كويس لطلب المواطن.

⚠️ أمان: النتائج بتتفلتر بصرامة لتقبل بس دومينات حكومية/رسمية معروفة.
أي نتيجة من مصدر مش موثوق بترفض تلقائيًا، حتى لو ظهرت في البحث.
"""
from ddgs import DDGS

# دومينات موثوقة بس. أي نتيجة من غير الدومينات دي بترفض تلقائيًا.
# ملحوظة: القائمة دي لازم تتراجع وتتزود بمعرفة فريقكم بالمواقع الحكومية الرسمية.
TRUSTED_DOMAINS = [
    "gov.eg",           # كل النطاقات الحكومية المصرية الرسمية
    "egypt.gov.eg",
    "sis.gov.eg",       # هيئة الاستعلامات
    "moh.gov.eg",       # وزارة الصحة
    "mfa.gov.eg",       # وزارة الخارجية
    "eda.gov.eg",
    "capmas.gov.eg",
    "id.gov.eg",
    "moic.gov.eg",
    "wikipedia.org",    # مصدر عام محايد كـ fallback فقط، مش رسمي لكن آمن
]


def _is_trusted(url: str) -> bool:
    """بيتأكد إن الرابط من دومين موثوق قبل ما نستخدمه في أي prompt."""
    if not url:
        return False
    url_lower = url.lower()
    return any(domain in url_lower for domain in TRUSTED_DOMAINS)


def search_egyptian_gov_services(query: str, max_results: int = 5) -> list[dict]:
    """
    يبحث عن مواقع حكومية مصرية رسمية متعلقة بطلب المواطن.
    بيرجع بس النتائج من دومينات موثوقة (TRUSTED_DOMAINS).
    بيرجع لستة فاضية لو مفيش نتائج موثوقة (أفضل من إننا نعرض مصدر خطير).
    """
    search_query = f"{query} site:gov.eg"
    try:
        with DDGS() as ddgs:
            raw_results = list(ddgs.text(search_query, max_results=max_results * 3))
    except Exception as e:
        print(f"[web_search] DuckDuckGo search failed: {e}")
        return []

    # فلترة صارمة: نرفض أي نتيجة مش من دومين موثوق
    trusted_results = [r for r in raw_results if _is_trusted(r.get("href", ""))]

    return trusted_results[:max_results]


def format_web_results_as_text(results: list[dict]) -> str:
    """يحول نتائج البحث لنص جاهز يتحط في الـ prompt."""
    if not results:
        return ""
    parts = []
    for i, r in enumerate(results, 1):
        title = r.get("title", "")
        body = r.get("body", "")
        href = r.get("href", "")
        parts.append(f"[Web Source {i}: {title}]\n{body}\n(Link: {href})")
    return "\n\n---\n\n".join(parts)