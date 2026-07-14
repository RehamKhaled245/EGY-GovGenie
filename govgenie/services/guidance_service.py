"""
Guidance Service — orchestrates the full GPGA → DMA → PFA pipeline.
This is the main entry point for the FastAPI endpoints and Streamlit UI.
It wires all three agents together in the correct order and returns
a clean response dictionary.

Usage:
    from govgenie.services.guidance_service import GuidanceService
    from shared.schemas.citizen import CitizenProfile

    service = GuidanceService()  # create once at startup
    result = service.process_request(
        citizen_request="I want to start an import business in Cairo",
        citizen=CitizenProfile(
            citizen_id="c001",
            name="Ahmed",
            location="Cairo",
            language="en",
            existing_docs=["national_id"],
        )
    )
"""
from govgenie.agents.state import GovGenieState
from govgenie.agents.gpga import GPGAgent
from govgenie.agents.dma import DMAAgent
from govgenie.agents.pfa import PFAgent
from shared.schemas.citizen import CitizenProfile
from govgenie.services.ds_insights_service import identify_service_from_request


class GuidanceService:
    """
    Orchestrates GPGA → DMA → PFA for a single citizen request.
    Instantiate once; call process_request() per request.
    """

    def __init__(self):
        self.gpga = GPGAgent()
        self.dma  = DMAAgent()
        self.pfa  = PFAgent()

    def process_request(
        self,
        citizen_request: str,
        citizen: CitizenProfile,
        service_override: str | None = None,
    ) -> dict:
        """
        Run the full agent pipeline for a citizen request.

        Args:
            citizen_request  : plain language request
            citizen          : CitizenProfile with location, language, existing_docs
            service_override : force a specific service_id (e.g. "SVC-001"),
                                skips auto-detection

        Returns:
            dict with all outputs from all three agents + any errors

        Note: DS insights (complexity_score, rejection_risk, etc.) are now
        loaded internally by GPGAgent.run() directly from the DS team's CSV
        (via ds_insights_service.get_ds_insights) — no separate loading step
        needed here anymore. They're surfaced below as top-level keys so the
        UI can display them directly instead of them staying buried inside
        state.ds_insights.
        """
        # Build initial state
        state = GovGenieState(
            citizen_request=citizen_request,
            citizen=citizen,
        )

        # Override service if forced (GPGA will still fetch matching DS insights)
        if service_override:
            state.service_identified = service_override

        # Run pipeline: GPGA → DMA → PFA
        print(f"\n[GuidanceService] Processing: '{citizen_request}'")
        print("[1/3] Running GPGA...")
        state = self.gpga.run(state)
        print("[2/3] Running DMA...")
        state = self.dma.run(state)
        print("[3/3] Running PFA...")
        state = self.pfa.run(state)
        print("[✓] Pipeline complete\n")

        # Surface DS insight fields individually so the UI doesn't have to
        # reach into a nested object — None when no service was identified.
        insights = state.ds_insights
        complexity_score = insights.complexity_score if insights else None
        avg_processing_days = insights.avg_processing_days if insights else None
        rejection_risk = insights.rejection_risk if insights else None
        common_rejection_reason = insights.common_rejection_reason if insights else None

        # Build response
        return {
            "service"                 : state.service_identified,
            "guidance_plan"           : state.guidance_plan,
            "required_docs"           : state.required_docs,
            "missing_docs"            : state.missing_docs,
            "document_guidance"       : state.document_guidance,
            "alert_message"           : state.alert_message,
            "application_id"          : state.application.app_id if state.application else None,
            "deadline"                : str(state.application.deadline) if state.application else None,
            "sources"                 : state.sources,
            "ds_insights_used"        : state.ds_insights is not None,
            "complexity_score"        : complexity_score,
            "avg_processing_days"     : avg_processing_days,
            "rejection_risk"          : rejection_risk,
            "common_rejection_reason" : common_rejection_reason,
            "used_web_search"         : state.used_web_search,
            "errors"                  : state.errors,
        }

    def _quick_identify(self, request: str) -> str | None:
        """
        Quick service identifier without running the full GPGA pipeline.
        Reads directly from the DS team's CSV — no hardcoded mapping.
        """
        return identify_service_from_request(request)