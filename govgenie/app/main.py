"""
FastAPI Backend — exposes all three agents as REST endpoints.

Endpoints:
  POST /guidance        → full pipeline (GPGA + DMA + PFA)
  POST /documents       → DMA only (document check)
  POST /status-update   → PFA only (status change notification)
  GET  /services        → list all known services
  GET  /health          → health check

Run with:
    uvicorn govgenie.app.main:app --reload
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List

from govgenie.services.guidance_service import GuidanceService
from govgenie.services.document_service import DocumentService
from govgenie.services.followup_service import FollowUpService
from shared.schemas.citizen import CitizenProfile

app = FastAPI(
    title="EGY-GovGenie API",
    description="Generative AI platform for Egyptian citizen government services",
    version="1.0.0",
)

# Instantiate services once at startup — not per request
guidance_svc = GuidanceService()
document_svc = DocumentService()
followup_svc = FollowUpService()


# ── Request / Response models ─────────────────────────────────────────────────

class GuidanceRequest(BaseModel):
    citizen_request: str
    citizen_id: str
    name: str
    location: str
    language: str = "en"
    existing_docs: List[str] = []
    business_type: Optional[str] = None

class DocumentCheckRequest(BaseModel):
    service: str
    existing_docs: List[str]
    location: str = "Egypt"
    language: str = "en"

class StatusUpdateRequest(BaseModel):
    app_id: str
    service: str
    citizen_id: str
    old_status: str
    new_status: str
    language: str = "en"
    location: str = "Egypt"


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health")
def health_check():
    """Quick check that the API is running."""
    return {"status": "ok", "service": "EGY-GovGenie"}


@app.get("/services")
def list_services():
    """List all government services the system knows about."""
    return {"services": document_svc.list_services()}


@app.post("/guidance")
def get_guidance(req: GuidanceRequest):
    """
    Full pipeline: GPGA → DMA → PFA.
    Returns step-by-step guidance, document checklist, and proactive alerts.
    """
    try:
        citizen = CitizenProfile(
            citizen_id=req.citizen_id,
            name=req.name,
            location=req.location,
            language=req.language,
            existing_docs=req.existing_docs,
            business_type=req.business_type,
        )
        result = guidance_svc.process_request(
            citizen_request=req.citizen_request,
            citizen=citizen,
        )
        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/documents")
def check_documents(req: DocumentCheckRequest):
    """
    DMA only — check which documents are required and which are missing.
    """
    try:
        return document_svc.check_documents(
            service=req.service,
            existing=req.existing_docs,
            location=req.location,
            language=req.language,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/status-update")
def status_update(req: StatusUpdateRequest):
    """
    PFA only — generate a notification when application status changes.
    """
    try:
        return followup_svc.send_status_update(
            app_id=req.app_id,
            service=req.service,
            citizen_id=req.citizen_id,
            old_status=req.old_status,
            new_status=req.new_status,
            language=req.language,
            location=req.location,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
