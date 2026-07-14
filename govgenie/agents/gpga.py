"""
GPGA — Generative Procedure Guidance Agent
══════════════════════════════════════════
Owned by: Pair A

What it does:
  Takes a citizen's plain-language request and generates a personalized,
  step-by-step action plan using RAG over the government procedures knowledge base.

  Input  → GovGenieState (citizen_request, citizen profile, DS insights)
  Output → GovGenieState (guidance_plan, service_identified, sources added)

Flow:
  citizen_request
      ↓
  [identify_service_from_request] يدور مباشرة في داتا الـ DS الحقيقية
  (CSV) عن أقرب service_id — من غير أي mapping ثابت في الكود
      ↓
  [DS Insights lookup] fetches complexity_score / processing_time from DS team's data
      ↓
  [Retriever] searches FAISS for relevant procedure chunks
      ↓
  [RAGChain] builds prompt (request + retrieved context + DS insights)
      ↓
  [LLM] generates the step-by-step plan
      ↓
  state.guidance_plan updated

Usage:
    from govgenie.agents.gpga import GPGAgent
    from govgenie.agents.state import GovGenieState
    from shared.schemas.citizen import CitizenProfile

    agent = GPGAgent()   # create once
    state = GovGenieState(
        citizen_request="I want to start an import business in Cairo",
        citizen=CitizenProfile(citizen_id="c001", name="Ahmed", location="Cairo", language="en"),
    )
    state = agent.run(state)
    print(state.guidance_plan)
""""""
GPGA — Generative Procedure Guidance Agent
══════════════════════════════════════════
Owned by: Pair A

What it does:
  Takes a citizen's plain-language request and generates a personalized,
  step-by-step action plan using RAG over the government procedures knowledge base.

  Input  → GovGenieState (citizen_request, citizen profile, DS insights)
  Output → GovGenieState (guidance_plan, service_identified, sources added)

Flow:
  citizen_request
      ↓
  [identify_service_from_request] يدور مباشرة في داتا الـ DS الحقيقية
  (CSV) عن أقرب service_id — من غير أي mapping ثابت في الكود
      ↓
  [DS Insights lookup] fetches complexity_score / processing_time from DS team's data
      ↓
  [Retriever] searches FAISS for relevant procedure chunks
      ↓
  [RAGChain] builds prompt (request + retrieved context + DS insights)
      ↓
  [LLM] generates the step-by-step plan
      ↓
  state.guidance_plan updated

Usage:
    from govgenie.agents.gpga import GPGAgent
    from govgenie.agents.state import GovGenieState
    from shared.schemas.citizen import CitizenProfile

    agent = GPGAgent()   # create once
    state = GovGenieState(
        citizen_request="I want to start an import business in Cairo",
        citizen=CitizenProfile(citizen_id="c001", name="Ahmed", location="Cairo", language="en"),
    )
    state = agent.run(state)
    print(state.guidance_plan)
"""
from govgenie.agents.state import GovGenieState
from govgenie.rag.chain import RAGChain
from govgenie.core.llm import get_llm, extract_text
from govgenie.services.ds_insights_service import (
    get_ds_insights,
    identify_service_from_request,
)


class GPGAgent:
    """
    Generative Procedure Guidance Agent.
    Create one instance and call run() for each citizen request.
    """

    AGENT_NAME = "GPGA"

    def __init__(self):
        # RAGChain loads the FAISS index and LLM client once
        self.rag_chain = RAGChain()

    def run(self, state: GovGenieState) -> GovGenieState:
        """
        Process citizen request and populate state.guidance_plan.

        Args:
            state: GovGenieState with citizen_request filled in

        Returns:
            Updated GovGenieState with guidance_plan, service_identified,
            ds_insights, sources, and used_web_search
        """
        if not state.citizen_request:
            state.add_error(self.AGENT_NAME, "citizen_request is empty")
            return state

        # Determine location and language from citizen profile
        location = state.citizen.location if state.citizen else "Egypt"
        language = state.citizen.language if state.citizen else "en"

        # Identify which service this request maps to — reads directly
        # from the DS team's CSV, no hardcoded mapping in this file.
        ds_service_id = identify_service_from_request(state.citizen_request)
        if ds_service_id:
            state.service_identified = ds_service_id
            try:
                state.ds_insights = get_ds_insights(ds_service_id)
            except Exception as e:
                state.add_error(self.AGENT_NAME, f"Failed to fetch DS insights: {str(e)}")
                state.ds_insights = None
        else:
            state.service_identified = "general_inquiry"
            state.ds_insights = None

        try:
            # Run the RAG pipeline
            result = self.rag_chain.run(
                citizen_request=state.citizen_request,
                location=location,
                language=language,
                ds_insights=state.ds_insights,
            )
            state.guidance_plan = result["guidance"]
            state.sources = result["sources"]
            state.used_web_search = result.get("used_web_search", False)

        except FileNotFoundError:
            # FAISS index not built yet — return a graceful fallback
            state.add_error(
                self.AGENT_NAME,
                "Knowledge base not found. Run ingestion pipeline first."
            )
            state.guidance_plan = self._fallback_guidance(
                state.citizen_request, location, language
            )
            state.used_web_search = False

        except Exception as e:
            state.add_error(self.AGENT_NAME, f"Unexpected error: {str(e)}")

        return state

    def _fallback_guidance(self, request: str, location: str, language: str) -> str:
        """
        When no knowledge base exists yet (e.g. week 1 of development),
        the LLM still generates guidance from its own training knowledge.
        This is clearly labelled as unverified so citizens aren't misled.
        """
        from langchain_core.messages import HumanMessage

        llm = get_llm()
        msg = HumanMessage(content=(
            f"A citizen in {location} wants to: '{request}'\n\n"
            f"Provide a general step-by-step guide in {language}. "
            f"Start your response with: '⚠️ Note: This is general guidance only. "
            f"Please verify all steps with official government sources.'"
        ))
        response = llm.invoke([msg])
        return extract_text(response)

from govgenie.agents.state import GovGenieState
from govgenie.rag.chain import RAGChain
from govgenie.core.llm import get_llm, extract_text
from govgenie.services.ds_insights_service import (
    get_ds_insights,
    identify_service_from_request,
)


class GPGAgent:
    """
    Generative Procedure Guidance Agent.
    Create one instance and call run() for each citizen request.
    """

    AGENT_NAME = "GPGA"

    def __init__(self):
        # RAGChain loads the FAISS index and LLM client once
        self.rag_chain = RAGChain()

    def run(self, state: GovGenieState) -> GovGenieState:
        """
        Process citizen request and populate state.guidance_plan.

        Args:
            state: GovGenieState with citizen_request filled in

        Returns:
            Updated GovGenieState with guidance_plan, service_identified,
            ds_insights, and sources
        """
        if not state.citizen_request:
            state.add_error(self.AGENT_NAME, "citizen_request is empty")
            return state

        # Determine location and language from citizen profile
        location = state.citizen.location if state.citizen else "Egypt"
        language = state.citizen.language if state.citizen else "en"

        # Identify which service this request maps to — reads directly
        # from the DS team's CSV, no hardcoded mapping in this file.
        ds_service_id = identify_service_from_request(state.citizen_request)

        if ds_service_id:
            state.service_identified = ds_service_id
            try:
                state.ds_insights = get_ds_insights(ds_service_id)
            except Exception as e:
                state.add_error(self.AGENT_NAME, f"Failed to fetch DS insights: {str(e)}")
                state.ds_insights = None
        else:
            state.service_identified = "general_inquiry"
            state.ds_insights = None

        try:
            # Run the RAG pipeline
            result = self.rag_chain.run(
                citizen_request=state.citizen_request,
                location=location,
                language=language,
                ds_insights=state.ds_insights,
            )
            state.guidance_plan = result["guidance"]
            state.sources = result["sources"]

        except FileNotFoundError:
            # FAISS index not built yet — return a graceful fallback
            state.add_error(
                self.AGENT_NAME,
                "Knowledge base not found. Run ingestion pipeline first."
            )
            state.guidance_plan = self._fallback_guidance(
                state.citizen_request, location, language
            )
        except Exception as e:
            state.add_error(self.AGENT_NAME, f"Unexpected error: {str(e)}")

        return state

    def _fallback_guidance(self, request: str, location: str, language: str) -> str:
        """
        When no knowledge base exists yet (e.g. week 1 of development),
        the LLM still generates guidance from its own training knowledge.
        This is clearly labelled as unverified so citizens aren't misled.
        """
        from langchain_core.messages import HumanMessage

        llm = get_llm()
        msg = HumanMessage(content=(
            f"A citizen in {location} wants to: '{request}'\n\n"
            f"Provide a general step-by-step guide in {language}. "
            f"Start your response with: '⚠️ Note: This is general guidance only. "
            f"Please verify all steps with official government sources.'"
        ))
        response = llm.invoke([msg])
        return extract_text(response)