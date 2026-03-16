from __future__ import annotations
from typing import Any
from typing_extensions import TypedDict


class CXAgentState(TypedDict, total=False):
    ticket_id: str
    merchant_id: str
    subject: str
    body: str
    category: str           # api_error | billing | integration | account_access | refund | general
    confidence: float
    kb_articles: list[dict[str, Any]]
    draft_reply: str
    routing: str            # DRAFT | ESCALATE
    escalation_reason: str
    error: str
