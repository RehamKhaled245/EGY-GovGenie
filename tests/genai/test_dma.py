"""
Tests for DMA — run with: pytest tests/genai/test_dma.py
"""
import pytest
from unittest.mock import patch, MagicMock
from govgenie.agents.dma import DMAAgent, DOCUMENT_REGISTRY
from govgenie.agents.state import GovGenieState
from shared.schemas.citizen import CitizenProfile


def make_state(service, existing_docs=None):
    return GovGenieState(
        citizen_request=f"test for {service}",
        citizen=CitizenProfile(
            citizen_id="test", name="Test", location="Cairo",
            language="en", existing_docs=existing_docs or []
        ),
        service_identified=service,
    )


def test_dma_identifies_all_missing_docs():
    """When citizen has no docs, all required docs should be flagged missing."""
    agent = DMAAgent.__new__(DMAAgent)  # skip __init__ to avoid LLM load
    agent.llm = MagicMock()
    agent.llm.invoke.return_value = MagicMock(content="Please obtain these documents...")

    state = make_state("renew_passport", existing_docs=[])
    state = agent.run(state)

    expected = DOCUMENT_REGISTRY["renew_passport"]
    assert set(state.missing_docs) == set(expected)


def test_dma_no_missing_docs_when_all_present():
    """When citizen has all docs, missing_docs should be empty."""
    agent = DMAAgent.__new__(DMAAgent)
    agent.llm = MagicMock()

    all_docs = DOCUMENT_REGISTRY["renew_passport"]
    state = make_state("renew_passport", existing_docs=all_docs)
    state = agent.run(state)

    assert state.missing_docs == []
    assert "✅" in state.document_guidance


def test_document_registry_has_expected_services():
    assert "start_import_business" in DOCUMENT_REGISTRY
    assert "renew_passport" in DOCUMENT_REGISTRY
    assert "register_company" in DOCUMENT_REGISTRY
