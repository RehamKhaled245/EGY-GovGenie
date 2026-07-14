"""
DS → GenAI Data Contract
════════════════════════
This is the SINGLE SOURCE OF TRUTH for what the Data Science team
must deliver to the GenAI team.

⚠️  Do NOT change any field name without notifying BOTH teams.
    A renamed field here will silently break all three agents.

How it works:
  - DS team runs their models and calls export_pipeline.py
  - export_pipeline.py writes a JSON file matching this schema
    to:  data/processed/ds_outputs/<service_name>.json
  - GenAI agents load that file and parse it with this class

Example output file (data/processed/ds_outputs/start_import_business.json):
{
  "service": "start_import_business",
  "complexity_score": 0.72,
  "avg_processing_days": 21,
  "num_steps": 8,
  "rejection_risk": 0.35,
  "missing_doc_flags": ["tax_id", "import_license"],
  "common_rejection_reason": "Missing Tax Registration Certificate"
}
"""
from pydantic import BaseModel, Field
from typing import List, Optional

class DSInsights(BaseModel):
    service: str                   = Field(..., description="Service identifier, e.g. 'start_import_business'")
    complexity_score: float        = Field(..., ge=0.0, le=1.0, description="Module A output — 0 = simple, 1 = very complex")
    avg_processing_days: int       = Field(..., description="Estimated calendar days to complete")
    num_steps: int                 = Field(..., description="Total number of procedural steps")
    rejection_risk: float          = Field(..., ge=0.0, le=1.0, description="Module B output — probability of rejection")
    missing_doc_flags: List[str]   = Field(default=[], description="Document types most commonly missing")
    common_rejection_reason: Optional[str] = Field(None, description="Top rejection reason from historical data")
