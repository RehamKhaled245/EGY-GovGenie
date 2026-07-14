"""
Follow-up Service — standalone PFA caller for status updates.

Called by any background job or webhook when an application status changes.

Usage:
    from govgenie.services.followup_service import FollowUpService
    svc = FollowUpService()
    alert = svc.send_status_update(app_id="APP-001", new_status="approved")
"""
from datetime import datetime
from govgenie.agents.pfa import PFAgent
from govgenie.agents.state import GovGenieState
from shared.schemas.application import ApplicationState
from shared.schemas.citizen import CitizenProfile


class FollowUpService:
    """Standalone PFA caller for status-change notifications."""

    def __init__(self):
        self.pfa = PFAgent()

    def send_status_update(
        self,
        app_id: str,
        service: str,
        citizen_id: str,
        old_status: str,
        new_status: str,
        language: str = "en",
        location: str = "Egypt",
    ) -> dict:
        """
        Generate a status-change notification for a citizen.

        Returns dict with: alert_message, app_id, new_status
        """
        application = ApplicationState(
            app_id=app_id,
            citizen_id=citizen_id,
            service=service,
            status=old_status,
            last_updated=datetime.now(),
        )
        citizen = CitizenProfile(
            citizen_id=citizen_id,
            name="Citizen",
            location=location,
            language=language,
        )
        state = GovGenieState(
            citizen=citizen,
            service_identified=service,
            application=application,
        )
        state = self.pfa.status_update(state, old_status, new_status)
        return {
            "app_id"       : app_id,
            "new_status"   : new_status,
            "alert_message": state.alert_message,
            "errors"       : state.errors,
        }
