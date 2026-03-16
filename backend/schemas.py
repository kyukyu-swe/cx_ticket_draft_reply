from __future__ import annotations
from typing import Any
from pydantic import BaseModel, Field


class TriageRequest(BaseModel):
    ticket_id: str = Field(..., description="Ticket ID to triage, e.g. TKT-1000")


class KBArticle(BaseModel):
    id: str
    title: str
    category: str
    content: str
    distance: float


class TriageResponse(BaseModel):
    ticket_id: str
    merchant_id: str
    subject: str
    category: str
    confidence: float
    routing: str            # DRAFT | ESCALATE
    escalation_reason: str
    draft_reply: str
    kb_articles: list[KBArticle]
    error: str


class TicketOut(BaseModel):
    id: int
    ticket_id: str
    merchant_id: str
    subject: str
    body: str
    category: str | None
    confidence: float | None
    draft_reply: str | None
    routing: str | None
    escalation_reason: str | None
    status: str
    created_at: str


class MetricsOut(BaseModel):
    total: int
    pending: int
    drafted: int
    escalated: int
    avg_confidence: float
    by_category: dict[str, int]
