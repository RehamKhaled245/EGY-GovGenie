"""
PFA — Proactive Follow-up Agent
════════════════════════════════
Owned by: Pair C

What it does:
  Monitors the status of a citizen's application and generates proactive
  alert messages — deadline warnings, missing document reminders, and
  status update notifications.

  Input  → GovGenieState (application state, missing_docs, language, ds_insights)
  Output → GovGenieState (alert_message added)

Two modes:
  1. Initial alert  → generated right after DMA runs (before submission)
     "You are missing 2 documents. Your deadline is in 5 days."
  2. Status update  → called when application status changes
     "Your application has been approved. Pick up your document at..."

Usage:
    from govgenie.agents.pfa import PFAgent
    state = pfa_agent.run(state)   # after DMA has run
    state = pfa_agent.status_update(state, old_status="pending", new_status="approved")
"""
from datetime import datetime, timedelta
from langchain_core.messages import HumanMessage
from govgenie.agents.state import GovGenieState
from govgenie.core.llm import get_llm, extract_text
from govgenie.config.prompts import PFA_ALERT_PROMPT, PFA_STATUS_UPDATE_PROMPT
from shared.schemas.application import ApplicationState
from govgenie.services.ds_insights_service import get_service_name


class PFAgent:
    """
    Proactive Follow-up Agent.
    Create one instance and call run() after DMA has populated the state.
    """

    AGENT_NAME = "PFA"
    URGENT_DAYS_THRESHOLD = 3  # Deadlines within 3 days trigger urgent flag

    def __init__(self):
        self.llm = get_llm(temperature=0.4)  # Slightly higher for more natural alerts

    def run(self, state: GovGenieState) -> GovGenieState:
        """
        Generate initial proactive alert based on current application state.

        Args:
            state: GovGenieState after DMA has run

        Returns:
            Updated GovGenieState with alert_message set
        """
        # Create an ApplicationState if one doesn't exist yet
        if not state.application:
            state.application = self._create_initial_application(state)

        language = state.citizen.language if state.citizen else "en"
        service_label = self._get_service_label(state.application.service, language)

        try:
            deadline_str = (
                state.application.deadline.strftime("%Y-%m-%d %H:%M")
                if state.application.deadline
                else "Not set"
            )
            prompt = PFA_ALERT_PROMPT.format(
                app_id=state.application.app_id,
                service=service_label,
                status=state.application.status,
                deadline=deadline_str,
                missing_docs=(
                    ", ".join(state.missing_docs)
                    if state.missing_docs else "None"
                ),
                language=language,
            )
            response = self.llm.invoke([HumanMessage(content=prompt)])
            state.alert_message = extract_text(response)
        except Exception as e:
            state.add_error(self.AGENT_NAME, f"Alert generation failed: {str(e)}")
            state.alert_message = self._fallback_alert(state)

        return state

    def status_update(
        self,
        state: GovGenieState,
        old_status: str,
        new_status: str,
    ) -> GovGenieState:
        """
        Generate a notification message when application status changes.
        Call this whenever the DS system or backend updates an application's status.

        Args:
            state      : current GovGenieState
            old_status : previous status string
            new_status : updated status string

        Returns:
            Updated GovGenieState with new alert_message
        """
        if state.application:
            state.application.status = new_status
            state.application.last_updated = datetime.now()

        language = state.citizen.language if state.citizen else "en"
        service = state.service_identified or "government service"
        service_label = self._get_service_label(service, language)

        try:
            prompt = PFA_STATUS_UPDATE_PROMPT.format(
                service=service_label,
                old_status=old_status,
                new_status=new_status,
                language=language,
            )
            response = self.llm.invoke([HumanMessage(content=prompt)])
            state.alert_message = extract_text(response)
        except Exception as e:
            state.add_error(self.AGENT_NAME, f"Status update failed: {str(e)}")
            state.alert_message = (
                f"Your application status has changed from '{old_status}' to '{new_status}'."
            )

        return state

    def check_deadline_urgency(self, state: GovGenieState) -> bool:
        """Returns True if the application deadline is within the urgent threshold."""
        if not state.application or not state.application.deadline:
            return False
        days_left = (state.application.deadline - datetime.now()).days
        return 0 <= days_left <= self.URGENT_DAYS_THRESHOLD

    # ── Private helpers ───────────────────────────────────────────────────────

    def _get_service_label(self, service_id: str, language: str) -> str:
        """
        بيرجع اسم خدمة مفهوم (عربي/إنجليزي) بدل الـ SVC-XXX الخام.
        بيرجع الـ ID نفسه كـ fallback لو الخدمة مش موجودة في الـ CSV.
        """
        if not service_id:
            return "الخدمة" if language == "ar" else "This Service"
        return get_service_name(service_id, arabic=(language == "ar"))

    def _create_initial_application(self, state: GovGenieState) -> ApplicationState:
        """
        Create an ApplicationState for a new citizen request.

        Deadline is calculated from DS insights when available:
          - avg_processing_days: baseline expected time for the government
            process itself.
          - complexity_score / rejection_risk: add a buffer so citizens with
            harder, higher-risk services get more preparation time before
            the "urgent" window kicks in.
          - Falls back to a flat 30-day window when DS insights aren't
            available for this service yet.
        """
        import uuid

        citizen_id = state.citizen.citizen_id if state.citizen else "unknown"
        service = state.service_identified or "general_inquiry"

        deadline_days = self._calculate_deadline_days(state)

        return ApplicationState(
            app_id=f"APP-{str(uuid.uuid4())[:8].upper()}",
            citizen_id=citizen_id,
            service=service,
            status="missing_docs" if state.missing_docs else "pending",
            deadline=datetime.now() + timedelta(days=deadline_days),
            missing_docs=state.missing_docs,
        )

    def _calculate_deadline_days(self, state: GovGenieState) -> int:
        """
        بيحسب عدد الأيام المناسبة لفترة المهلة، مبني على DS insights لو متاحة.
        كل ما الخدمة أعقد أو خطر رفضها أعلى، كل ما كانت فترة الاستعداد أطول.
        """
        insights = state.ds_insights
        if not insights:
            return 30  # Fallback: no DS data available for this service yet

        base_days = insights.avg_processing_days or 14
        complexity_buffer = int(insights.complexity_score * 14)   # up to +14 days
        risk_buffer = int(insights.rejection_risk * 7)            # up to +7 days

        return base_days + complexity_buffer + risk_buffer

    def _fallback_alert(self, state: GovGenieState) -> str:
        """Plain-text fallback when LLM call fails."""
        language = state.citizen.language if state.citizen else "en"
        parts = ["📋 Application Summary\n"]
        if state.application:
            service_label = self._get_service_label(state.application.service, language)
            parts.append(f"Service  : {service_label}")
            parts.append(f"Status   : {state.application.status}")
            if state.application.deadline:
                days_left = (state.application.deadline - datetime.now()).days
                urgency = "⚠️ URGENT — " if days_left <= self.URGENT_DAYS_THRESHOLD else ""
                parts.append(f"Deadline : {urgency}{days_left} days remaining")
        if state.missing_docs:
            parts.append(f"\nMissing Documents ({len(state.missing_docs)}):")
            for doc in state.missing_docs:
                parts.append(f"  • {doc.replace('_', ' ').title()}")
        return "\n".join(parts)