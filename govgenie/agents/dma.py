"""
DMA — Document Management Agent
════════════════════════════════
Owned by: Pair B

What it does:
  Given a service and the citizen's existing documents, identifies which
  documents are required, which are missing, and generates plain-language
  instructions for how to obtain each missing document.

  Input  → GovGenieState (service_identified, citizen.existing_docs, ds_insights)
  Output → GovGenieState (required_docs, missing_docs, document_guidance added)

Flow:
  service_identified (SVC-XXX) + citizen.existing_docs
      ↓
  [get_required_documents] يجيب المستندات المطلوبة مباشرة من الـ CSV
  (عمود required_documents) — من غير أي registry ثابت في الكود
      ↓
  [get_service_name] يجيب اسم الخدمة (عربي/إنجليزي) للعرض في النص
      ↓
  [DS Insights] cross-check with missing_doc_flags from rejection model
      ↓
  [LLM] generate plain-language instructions for missing docs
      ↓
  state.missing_docs + state.document_guidance updated

Usage:
    from govgenie.agents.dma import DMAAgent
    state = dma_agent.run(state)   # after GPGA has run
"""
from langchain_core.messages import HumanMessage
from govgenie.agents.state import GovGenieState
from govgenie.core.llm import get_llm, extract_text
from govgenie.config.prompts import DMA_DOCUMENT_CHECK_PROMPT
from govgenie.services.ds_insights_service import get_required_documents, get_service_name


class DMAAgent:
    """
    Document Management Agent.
    Create one instance and call run() after GPGA has populated the state.
    """

    AGENT_NAME = "DMA"

    def __init__(self):
        self.llm = get_llm(temperature=0.2)  # Low temp = precise, factual output

    def run(self, state: GovGenieState) -> GovGenieState:
        """
        Identify required and missing documents, then generate retrieval guidance.

        Args:
            state: GovGenieState after GPGA has run (service_identified must be
                   a valid SVC-XXX id from the DS data)

        Returns:
            Updated GovGenieState with required_docs, missing_docs, document_guidance
        """
        service = state.service_identified

        # Step 1: Look up required documents directly from the DS CSV
        # (no more hardcoded registry — single source of truth is the CSV)
        required = get_required_documents(service) if service else []

        if not required:
            # Unknown service or general_inquiry — fall back to a safe default
            required = ["National ID"]

        state.required_docs = required

        # Step 2: Determine what the citizen already has
        existing = []
        if state.citizen and state.citizen.existing_docs:
            existing = [doc.lower().strip() for doc in state.citizen.existing_docs]

        # Step 3: Find missing documents
        missing = [doc for doc in required if doc.lower() not in existing]

        # Step 4: Cross-check with DS rejection model flags (if available)
        if state.ds_insights and state.ds_insights.missing_doc_flags:
            ds_flags = [f.lower() for f in state.ds_insights.missing_doc_flags]
            # Add any DS-flagged docs not already in missing list
            for flagged in ds_flags:
                if flagged not in [m.lower() for m in missing]:
                    missing.append(flagged)

        state.missing_docs = missing

        # Step 4.5: Determine response language from citizen profile
        language = state.citizen.language if state.citizen else "en"
        language_name = "Arabic" if language == "ar" else "English"

        # Get a human-readable service name (in the right language) for display
        if service:
            service_label = get_service_name(service, arabic=(language == "ar"))
        else:
            service_label = "الخدمة" if language == "ar" else "This Service"

        if not missing:
            state.document_guidance = (
                "✅ ممتاز! بناءً على بياناتك، كل المستندات المطلوبة متوفرة لديك. "
                "انتقلي لخطوة التقديم في خطة الإرشاد الخاصة بك."
                if language == "ar" else
                "✅ Great news! Based on your profile, you have all required documents. "
                "Proceed to the submission step in your guidance plan."
            )
            return state

        # Step 5: Generate plain-language instructions for each missing document
        location = state.citizen.location if state.citizen else "Egypt"

        try:
            prompt = DMA_DOCUMENT_CHECK_PROMPT.format(
                service=service_label,
                location=location,
                existing_docs=", ".join(existing) if existing else "None",
                required_docs=", ".join(required),
                missing_doc_flags=", ".join(missing),
                language=language_name,
            )
            response = self.llm.invoke([HumanMessage(content=prompt)])
            state.document_guidance = extract_text(response)
        except Exception as e:
            state.add_error(self.AGENT_NAME, f"LLM call failed: {str(e)}")
            # Fallback: plain list of missing docs without LLM explanation
            if language == "ar":
                state.document_guidance = (
                    f"المستندات الناقصة لخدمة {service_label}:\n"
                    + "\n".join(f"  • {doc}" for doc in missing)
                )
            else:
                state.document_guidance = (
                    f"Missing documents for {service_label}:\n"
                    + "\n".join(f"  • {doc}" for doc in missing)
                )

        return state