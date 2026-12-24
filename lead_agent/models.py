"""Pydantic models (validation) and the strict JSON Schema sent to the LLM."""
from typing import List, Optional

from pydantic import BaseModel, Field


class Leader(BaseModel):
    name: str
    role: str
    linkedin_url: Optional[str] = None
    source: str = "website"


class Extraction(BaseModel):
    """What the LLM is asked to return."""
    company_name: str
    company_overview: str
    target_audience: str
    leadership: List[Leader] = Field(default_factory=list)
    confidence: float = 0.0


class Usage(BaseModel):
    llm_calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0


class CompanyResult(BaseModel):
    """One row of the final output."""
    domain: str
    status: str = "failed"  # success | partial | failed
    company_name: str = ""
    company_overview: str = ""
    target_audience: str = ""
    contact_emails: List[str] = Field(default_factory=list)
    leadership: List[Leader] = Field(default_factory=list)
    company_linkedin: Optional[str] = None
    data_confidence_score: float = 0.0
    pages_crawled: List[str] = Field(default_factory=list)
    raw_html_chars: int = 0
    llm_context_chars: int = 0
    usage: Usage = Field(default_factory=Usage)
    errors: List[str] = Field(default_factory=list)


def _obj(props: dict) -> dict:
    # Strict mode needs every key required and no extra properties.
    return {"type": "object", "properties": props,
            "required": list(props), "additionalProperties": False}


_STR = {"type": "string"}
_LEADER = _obj({"name": _STR, "role": _STR, "linkedin_url": {"type": ["string", "null"]}})
_LEADERS = {"type": "array", "items": _LEADER}

EXTRACTION_SCHEMA = _obj({
    "company_name": _STR,
    "company_overview": _STR,
    "target_audience": _STR,
    "leadership": _LEADERS,
    "confidence": {"type": "number"},
})

LEADERSHIP_SCHEMA = _obj({"leadership": _LEADERS})
