"""
RAG Chain — the full Retrieve → Prompt → Generate pipeline.
This is what GPGA calls. Given a query + optional DS context, it:
  1. Retrieves relevant procedure chunks from FAISS
  2. If the FAISS match is weak (score above threshold), falls back to a
     free web search (DuckDuckGo) over official Egyptian government sites
  3. Builds the prompt using the template from prompts.py
  4. Calls the LLM and returns the generated guidance text

Usage:
    from govgenie.rag.chain import RAGChain
    chain = RAGChain()
    response = chain.run(
        citizen_request="I want to start an import business",
        location="Cairo",
        language="en",
        ds_insights=insights_object,   # optional, from DS team
    )
"""
from langchain_core.messages import SystemMessage, HumanMessage
from govgenie.core.llm import get_llm, extract_text
from govgenie.rag.retriever import Retriever
from govgenie.rag.web_search import search_egyptian_gov_services, format_web_results_as_text
from govgenie.config.prompts import GPGA_SYSTEM_PROMPT, GPGA_GUIDANCE_PROMPT
from shared.schemas.contract import DSInsights

# L2 distance threshold: scores above this mean FAISS didn't find a real
# match, so we fall back to web search. Calibrated from real observed scores
# (~11-15 for correct matches, ~17+ for unrelated results).
FAISS_SCORE_THRESHOLD = 14.0


class RAGChain:
    """
    Stateless RAG chain — safe to call many times from one instance.
    Create once at startup, call run() per citizen request.
    """

    def __init__(self):
        self.llm = get_llm(temperature=0.3)
        self.retriever = Retriever(k=4)

    def run(
        self,
        citizen_request: str,
        location: str = "Egypt",
        language: str = "en",
        ds_insights: DSInsights | None = None,
    ) -> dict:
        """
        Run the full RAG pipeline for a citizen's request.

        Args:
            citizen_request : plain language request, e.g. "start import business"
            location        : citizen's city/governorate
            language        : "en" or "ar"
            ds_insights     : DS model outputs (optional — uses defaults if None)

        Returns:
            dict with keys:
              - "guidance"     : the generated step-by-step plan (str)
              - "sources"      : list of source document metadata
              - "ds_used"      : whether real DS insights were used (bool)
              - "used_web_search" : whether the answer came from web search fallback (bool)
        """
        # Search using the citizen's raw request only — mixing in `location`
        # (e.g. "Cairo") pollutes the embedding and produces false negatives,
        # especially with Arabic queries. Location context is added to the
        # LLM prompt separately (via GPGA_GUIDANCE_PROMPT's `location` field),
        # not into the search query itself.

        # Step 1: Check how good the local FAISS match is
        best_score = self.retriever.get_best_score(citizen_request)
        used_web_search = False

        if best_score > FAISS_SCORE_THRESHOLD:
            # FAISS didn't find a real match — fall back to free web search
            web_results = search_egyptian_gov_services(citizen_request)
            if web_results:
                retrieved_context = format_web_results_as_text(web_results)
                used_web_search = True
                sources = [
                    {"source": r.get("href", "unknown"), "preview": r.get("title", "")}
                    for r in web_results
                ]
            else:
                # Web search also failed — fall back to whatever FAISS had anyway
                retrieved_context = self.retriever.retrieve_as_text(citizen_request)
                raw_docs = self.retriever.retrieve(citizen_request)
                sources = [
                    {"source": d.metadata.get("source", "unknown"),
                     "preview": d.page_content[:120] + "..."}
                    for d in raw_docs
                ]
        else:
            # Good local match — use FAISS as normal
            retrieved_context = self.retriever.retrieve_as_text(citizen_request)
            raw_docs = self.retriever.retrieve(citizen_request)
            sources = [
                {"source": d.metadata.get("source", "unknown"),
                 "preview": d.page_content[:120] + "..."}
                for d in raw_docs
            ]

        # Step 2: Build prompts — use DS insights if available, else safe defaults
        if ds_insights:
            complexity = ds_insights.complexity_score
            days = ds_insights.avg_processing_days
            risk = ds_insights.rejection_risk
            pitfall = ds_insights.common_rejection_reason or "None identified"
            ds_used = True
        else:
            # Fallback defaults when DS outputs aren't ready yet
            complexity, days, risk, pitfall = 0.5, 14, 0.2, "Incomplete documentation"
            ds_used = False

        system_msg = SystemMessage(
            content=GPGA_SYSTEM_PROMPT.format(language=language)
        )

        # If we used web search, add a note so the LLM tells the citizen
        # clearly this info came from an external search, not the verified
        # internal knowledge base.
        context_for_prompt = retrieved_context
        if used_web_search:
            note = (
                "\n\n[NOTE: The above context came from a live web search, "
                "not the verified internal knowledge base. Clearly tell the "
                "citizen to double-check details on the official government "
                "website before relying on them.]"
                if language != "ar" else
                "\n\n[ملحوظة: المعلومات دي من بحث حي على الإنترنت، مش من "
                "قاعدة بياناتنا الداخلية الموثقة. وضّحي للمواطن إنه لازم "
                "يتأكد من التفاصيل من الموقع الرسمي للجهة الحكومية.]"
            )
            context_for_prompt = retrieved_context + note

        human_msg = HumanMessage(
            content=GPGA_GUIDANCE_PROMPT.format(
                location=location,
                citizen_request=citizen_request,
                retrieved_context=context_for_prompt,
                complexity_score=round(complexity, 2),
                avg_processing_days=days,
                rejection_risk=round(risk, 2),
                common_rejection_reason=pitfall,
            )
        )

        # Step 3: Call LLM
        response = self.llm.invoke([system_msg, human_msg])
        guidance_text = extract_text(response)

        return {
            "guidance": guidance_text,
            "sources": sources,
            "ds_used": ds_used,
            "used_web_search": used_web_search,
        }