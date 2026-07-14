"""
Shared Agent State — the single object that flows between all three agents.
Think of this as the "conversation memory" for one citizen session.
GPGA writes the guidance plan → DMA reads it and adds document info →
PFA reads everything and generates alerts.
Nobody stores state between sessions — a new GovGenieState is created
per citizen request, passed through the pipeline, and returned.
"""
from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime
from shared.schemas.citizen import CitizenProfile
from shared.schemas.application import ApplicationState
from shared.schemas.contract import DSInsights


@dataclass
class GovGenieState:
    """
    The complete state for one citizen service interaction.
    Passed through GPGA → DMA → PFA in sequence.
    """

    # ── Input ─────────────────────────────────────────
    citizen_request: str = ""              # Raw natural language request
    citizen: Optional[CitizenProfile] = None
    ds_insights: Optional[DSInsights] = None

    # ── GPGA Output ───────────────────────────────────
    guidance_plan: str = ""                # Step-by-step plan (markdown text)
    service_identified: str = ""           # e.g. "start_import_business"
    sources: List[dict] = field(default_factory=list)  # Retrieved doc sources
    used_web_search: bool = False          # True if GPGA fell back to live web
                                            # search instead of the local FAISS
                                            # knowledge base (see RAGChain.run)

    # ── DMA Output ────────────────────────────────────
    required_docs: List[str] = field(default_factory=list)
    missing_docs: List[str] = field(default_factory=list)
    document_guidance: str = ""            # LLM explanation of how to get each doc

    # ── PFA Output ────────────────────────────────────
    alert_message: str = ""               # Proactive reminder / warning
    application: Optional[ApplicationState] = None

    # ── Meta ──────────────────────────────────────────
    created_at: datetime = field(default_factory=datetime.now)
    errors: List[str] = field(default_factory=list)

    def has_errors(self) -> bool:
        return len(self.errors) > 0

    def add_error(self, agent: str, message: str) -> None:
        self.errors.append(f"[{agent}] {message}")