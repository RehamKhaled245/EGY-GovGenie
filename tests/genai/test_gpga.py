"""
Tests for GPGA — run with: pytest tests/genai/test_gpga.py
These tests use mock data so no LLM API key is needed.
"""
import pytest
from unittest.mock import patch, MagicMock
from govgenie.agents.gpga import GPGAgent, identify_service
from govgenie.agents.state import GovGenieState
from shared.schemas.citizen import CitizenProfile


# ── Unit tests: service identification ───────────────────────────────────────
def test_identify_import_service():
    assert identify_service("I want to start an import business") == "start_import_business"

def test_identify_passport_service():
    assert identify_service("I need to renew my passport") == "renew_passport"

def test_identify_unknown_service():
    assert identify_service("something completely unrelated") == "general_inquiry"


# ── Integration test: GPGA run with mocked LLM ───────────────────────────────
@patch("govgenie.rag.chain.RAGChain.run")
def test_gpga_run_populates_guidance(mock_rag_run):
    """GPGA.run() should populate state.guidance_plan from RAG chain output."""
    mock_rag_run.return_value = {
        "guidance": "Step 1: Register your company.\nStep 2: Get import license.",
        "sources": [{"source": "test.pdf", "preview": "..."}],
        "ds_used": False,
    }

    agent = GPGAgent()
    state = GovGenieState(
        citizen_request="I want to start an import business",
        citizen=CitizenProfile(
            citizen_id="test_001", name="Test", location="Cairo", language="en"
        ),
    )
    state = agent.run(state)

    assert state.guidance_plan != ""
    assert "Step 1" in state.guidance_plan
    assert state.service_identified == "start_import_business"
    assert not state.has_errors()


@patch("govgenie.rag.chain.RAGChain.run")
def test_gpga_handles_empty_request(mock_rag_run):
    """GPGA should add an error when citizen_request is empty."""
    agent = GPGAgent()
    state = GovGenieState(citizen_request="")
    state = agent.run(state)

    assert state.has_errors()
    assert state.guidance_plan == ""
    mock_rag_run.assert_not_called()
