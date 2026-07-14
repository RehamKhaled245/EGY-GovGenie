"""
Document Service — thin wrapper to call DMA standalone (without full pipeline).
Useful when a citizen already has a guidance plan but wants to re-check
their documents after updating their profile.

Usage:
    from govgenie.services.document_service import DocumentService
    svc = DocumentService()
    result = svc.check_documents("SVC-012", existing=["national_id"])
"""
from govgenie.agents.dma import DMAAgent
from govgenie.agents.state import GovGenieState
from shared.schemas.citizen import CitizenProfile
from govgenie.services.ds_insights_service import list_all_services


class DocumentService:
    """Standalone DMA caller — no need to run GPGA first."""

    def __init__(self):
        self.dma = DMAAgent()

    def check_documents(
        self,
        service: str,
        existing: list[str],
        location: str = "Egypt",
        language: str = "en",
    ) -> dict:
        """
        Check document status for a known service.

        Args:
            service: service_id from the DS data (e.g. "SVC-012")

        Returns dict with: required_docs, missing_docs, document_guidance
        """
        citizen = CitizenProfile(
            citizen_id="standalone",
            name="Citizen",
            location=location,
            language=language,
            existing_docs=existing,
        )
        state = GovGenieState(
            citizen=citizen,
            service_identified=service,
        )
        state = self.dma.run(state)
        return {
            "required_docs"    : state.required_docs,
            "missing_docs"     : state.missing_docs,
            "document_guidance": state.document_guidance,
            "errors"           : state.errors,
        }

    def list_services(self) -> list[str]:
        """
        Return all service identifiers DMA knows about — pulled live from
        the DS team's CSV (no hardcoded registry anymore).
        """
        return [s.service for s in list_all_services() if s is not None]