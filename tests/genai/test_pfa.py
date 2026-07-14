"""
Tests for PFA — run with: pytest tests/genai/test_pfa.py
"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import MagicMock
from govgenie.agents.pfa import PFAgent
from govgenie.agents.state import GovGenieState
from shared.schemas.citizen import CitizenProfile
from shared.schemas.application import ApplicationState


def make_state_with_app(status="pending", days_until_deadline=10, missing=[]):
    citizen = CitizenProfile(
        citizen_id="c001", name="Test", location="Cairo", language="en"
    )
    app = ApplicationState(
        app_id="APP-TEST",
        citizen_id="c001",
        service="start_import_business",
        status=status,
        deadline=datetime.now() + timedelta(days=days_until_deadline),
        missing_docs=missing,
    )
    return GovGenieState(
        citizen=citizen,
        service_identified="start_import_business",
        application=app,
        missing_docs=missing,
    )


def test_pfa_detects_urgent_deadline():
    agent = PFAgent()
    state = make_state_with_app(days_until_deadline=2)
    assert agent.check_deadline_urgency(state) is True


def test_pfa_non_urgent_deadline():
    agent = PFAgent()
    state = make_state_with_app(days_until_deadline=15)
    assert agent.check_deadline_urgency(state) is False


def test_pfa_run_generates_alert():
    agent = PFAgent.__new__(PFAgent)
    agent.llm = MagicMock()
    agent.llm.invoke.return_value = MagicMock(
        content="Your application is pending. Deadline in 10 days."
    )
    state = make_state_with_app()
    state = agent.run(state)
    assert state.alert_message != ""
    assert not state.has_errors()
