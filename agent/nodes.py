# -*- coding: utf-8 -*-
"""
5 LangGraph node functions for the CX Ticket Triage Agent.

Nodes:
    1. classify_ticket    — rule-based pre-classifier + LLM fallback
    2. retrieve_context   — ChromaDB KB similarity search
    3. draft_reply        — LLM generates a grounded draft response
    4. check_escalation   — rule-based escalation detector
    5. log_and_route      — writes result back to the DB
"""

from __future__ import annotations

import json
import logging
import os
import re
import sys

from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO)
_log = logging.getLogger("cx_agent")


def _log_safe(msg: str) -> None:
    """Log a message, replacing any characters that can't be encoded."""
    try:
        _log.info(msg)
    except Exception:
        _log.info(msg.encode("ascii", errors="replace").decode("ascii"))

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

load_dotenv(os.path.join(_PROJECT_ROOT, ".env"))

from agent.state import CXAgentState
from tools.kb_tool import search_kb
from db.database import SessionLocal, Ticket

# ---------------------------------------------------------------------------
# LLM setup
# ---------------------------------------------------------------------------

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3:1b")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")


def _get_llm():
    if LLM_PROVIDER == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model=OPENAI_MODEL, temperature=0)
    from langchain_ollama import ChatOllama
    return ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_URL, temperature=0)


# ---------------------------------------------------------------------------
# Node 1 — classify_ticket
# ---------------------------------------------------------------------------

_API_ERROR_RE = re.compile(
    r"error\s+[45]\d{2}|401|402|422|500|unauthorized|card\s+declin|invalid\s+api\s+key"
    r"|api\s+key|not\s+working|failed\s+fraud|do.not.honor|unprocessable",
    re.IGNORECASE,
)
_BILLING_RE = re.compile(
    r"invoice|bill|charge\s+twice|double\s+charge|fee|settlement|vat|tax\s+invoice"
    r"|overcharged|refund\s+fee|statement",
    re.IGNORECASE,
)
_INTEGRATION_RE = re.compile(
    r"webhook|tokeniz|sdk|react\s+native|idempotency|capture|authoriz|3ds|redirect"
    r"|omise\.js|integration|currency\s+conver",
    re.IGNORECASE,
)
_ACCOUNT_RE = re.compile(
    r"log\s*in|login|locked|password|2fa|two.factor|api\s+key\s+rotate|rotate\s+key"
    r"|dashboard\s+access|team\s+member|read.only|business\s+name",
    re.IGNORECASE,
)
_REFUND_RE = re.compile(
    r"refund|money\s+back|chargeback|reimburs",
    re.IGNORECASE,
)

_CATEGORY_RULES = [
    ("api_error", _API_ERROR_RE),
    ("billing", _BILLING_RE),
    ("integration", _INTEGRATION_RE),
    ("account_access", _ACCOUNT_RE),
    ("refund", _REFUND_RE),
]

_CLASSIFY_PROMPT = """\
You are a CX ticket classifier for Omise, a payment gateway.
Classify the support ticket into exactly one category:
- "api_error"      : about HTTP error codes (401/402/422/500), API key issues, charge failures
- "billing"        : about invoices, fees, settlements, double charges
- "integration"    : about webhooks, SDKs, tokenization, idempotency, 3DS, currency
- "account_access" : about dashboard login, API key rotation, team members, permissions
- "refund"         : about issuing refunds, chargeback disputes, money returned to customer
- "general"        : anything else

Return ONLY valid JSON: {{"category": "<category>", "confidence": <0.0-1.0>}}

Subject: {subject}
Body: {body}
"""


def classify_ticket(state: CXAgentState) -> CXAgentState:
    text = f"{state.get('subject', '')} {state.get('body', '')}"

    # Rule-based fast path
    for category, pattern in _CATEGORY_RULES:
        if pattern.search(text):
            _log_safe(f"[classify_ticket] Rule -> {category}")
            return {**state, "category": category, "confidence": 0.95}

    # LLM fallback
    llm = _get_llm()
    prompt = _CLASSIFY_PROMPT.format(
        subject=state.get("subject", ""),
        body=state.get("body", "")[:500],
    )
    try:
        raw = llm.invoke(prompt)
        raw_text = raw.content if hasattr(raw, "content") else str(raw)
        m = re.search(r"\{.*?\}", raw_text, re.DOTALL)
        if m:
            data = json.loads(m.group())
            category = data.get("category", "general")
            confidence = float(data.get("confidence", 0.5))
        else:
            category, confidence = "general", 0.5
    except Exception:
        category, confidence = "general", 0.5

    valid = {"api_error", "billing", "integration", "account_access", "refund", "general"}
    if category not in valid:
        category = "general"
    confidence = max(0.0, min(1.0, confidence))

    _log_safe(f"[classify_ticket] LLM -> {category} ({confidence:.2f})")
    return {**state, "category": category, "confidence": confidence}


# ---------------------------------------------------------------------------
# Node 2 — retrieve_context
# ---------------------------------------------------------------------------

def retrieve_context(state: CXAgentState) -> CXAgentState:
    query = f"{state.get('subject', '')} {state.get('body', '')}"
    try:
        articles = search_kb(query, top_k=3)
    except Exception as exc:
        return {**state, "kb_articles": [], "error": str(exc)}
    return {**state, "kb_articles": articles}


# ---------------------------------------------------------------------------
# Node 3 — draft_reply
# ---------------------------------------------------------------------------

_DRAFT_PROMPT = """\
You are a professional CX support agent for Omise, a payment gateway.
Write a helpful, concise reply to the merchant's support ticket.
Use ONLY the knowledge base articles provided below. Do not invent information.
Be empathetic, specific, and actionable. Keep the reply under 200 words.

Ticket subject: {subject}
Merchant message: {body}

Relevant knowledge base articles:
{kb_context}

Draft reply:
"""


def draft_reply(state: CXAgentState) -> CXAgentState:
    articles = state.get("kb_articles", [])
    if not articles:
        draft = (
            "Thank you for contacting Omise Support. "
            "We have received your ticket and a specialist will review it shortly. "
            "For urgent issues, please contact support@omise.co."
        )
        return {**state, "draft_reply": draft}

    kb_context = ""
    for a in articles:
        kb_context += f"[{a['title']}]: {a['content'][:400]}\n\n"

    llm = _get_llm()
    prompt = _DRAFT_PROMPT.format(
        subject=state.get("subject", ""),
        body=state.get("body", "")[:400],
        kb_context=kb_context,
    )
    try:
        raw = llm.invoke(prompt)
        draft = raw.content.strip() if hasattr(raw, "content") else str(raw).strip()
    except Exception as exc:
        draft = f"Thank you for contacting Omise Support. A specialist will review your ticket shortly. (Error: {exc})"

    return {**state, "draft_reply": draft}


# ---------------------------------------------------------------------------
# Node 4 — check_escalation
# ---------------------------------------------------------------------------

_ESCALATION_RE = re.compile(
    r"fraud|stolen\s+card|account\s+comprom|security\s+breach|legal|lawsuit"
    r"|chargeback|dispute|refund\s+fraud|data\s+breach|exposed.*key|key.*exposed",
    re.IGNORECASE,
)

_ESCALATION_CATEGORIES = {"account_access"}  # always escalate account access issues


def check_escalation(state: CXAgentState) -> CXAgentState:
    text = f"{state.get('subject', '')} {state.get('body', '')}"

    if _ESCALATION_RE.search(text):
        reason = "Security or fraud-related content detected - requires senior agent review."
        _log_safe(f"[check_escalation] ESCALATE - {reason}")
        return {**state, "routing": "ESCALATE", "escalation_reason": reason}

    if state.get("category") in _ESCALATION_CATEGORIES:
        reason = f"Category '{state['category']}' requires account team review."
        _log_safe(f"[check_escalation] ESCALATE - {reason}")
        return {**state, "routing": "ESCALATE", "escalation_reason": reason}

    return {**state, "routing": "DRAFT", "escalation_reason": ""}


# ---------------------------------------------------------------------------
# Node 5 — log_and_route
# ---------------------------------------------------------------------------

def log_and_route(state: CXAgentState) -> CXAgentState:
    ticket_id = state.get("ticket_id")
    if not ticket_id:
        return state

    routing = state.get("routing", "DRAFT")
    new_status = "escalated" if routing == "ESCALATE" else "drafted"

    db = SessionLocal()
    try:
        ticket = db.query(Ticket).filter(Ticket.ticket_id == ticket_id).first()
        if ticket:
            ticket.category = state.get("category", "general")
            ticket.confidence = state.get("confidence", 0.0)
            ticket.draft_reply = state.get("draft_reply", "")
            ticket.routing = routing
            ticket.escalation_reason = state.get("escalation_reason", "")
            ticket.status = new_status
            db.commit()
    finally:
        db.close()

    _log_safe(f"[log_and_route] ticket={ticket_id} status={new_status} routing={routing}")
    return state
