from pydantic import BaseModel
from typing import List, Optional

class CitizenProfile(BaseModel):
    citizen_id: str
    name: str
    location: str                        # e.g. "Cairo", "Alexandria", "Giza"
    language: str = "ar"                 # "ar" = Arabic, "en" = English
    business_type: Optional[str] = None  # e.g. "import", "retail", "tech"
    existing_docs: List[str] = []        # docs the citizen already has
    previous_services: List[str] = []    # services they've used before
