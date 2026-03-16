"""
FastAPI backend for the Omise CX Ticket Triage Agent.

Endpoints:
    GET  /health               — liveness probe
    GET  /tickets              — list all tickets (with optional status filter)
    POST /triage               — run the triage agent on a ticket
    GET  /metrics              — observability metrics
"""

from __future__ import annotations

import os
import sys

# Force UTF-8 stdout on Windows to handle LLM responses with unicode characters
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if sys.stderr.encoding != "utf-8":
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from dotenv import load_dotenv

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

load_dotenv(os.path.join(_PROJECT_ROOT, ".env"))

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from agent.graph import run_triage
from backend.schemas import (
    MetricsOut,
    TicketOut,
    TriageRequest,
    TriageResponse,
    KBArticle,
)
from db.database import SessionLocal, Ticket, init_db
from db.seed import seed
from vector_store.setup import setup_vector_store

app = FastAPI(
    title="Omise CX Ticket Triage Agent",
    description="AI-powered triage agent for Omise internal CX team.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event() -> None:
    init_db()
    seed()
    setup_vector_store(force=False)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ticket_to_out(t: Ticket) -> TicketOut:
    return TicketOut(
        id=t.id,
        ticket_id=t.ticket_id,
        merchant_id=t.merchant_id,
        subject=t.subject,
        body=t.body,
        category=t.category,
        confidence=t.confidence,
        draft_reply=t.draft_reply,
        routing=t.routing,
        escalation_reason=t.escalation_reason,
        status=t.status,
        created_at=t.created_at.isoformat(),
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/health", tags=["ops"])
async def health():
    return {"status": "ok", "version": "1.0.0"}


@app.get("/tickets", response_model=list[TicketOut], tags=["tickets"])
async def list_tickets(
    status: str | None = Query(None, description="Filter: pending | drafted | escalated"),
    merchant_id: str | None = Query(None, description="Filter by merchant"),
):
    db = SessionLocal()
    try:
        q = db.query(Ticket)
        if status:
            q = q.filter(Ticket.status == status)
        if merchant_id:
            q = q.filter(Ticket.merchant_id == merchant_id)
        tickets = q.order_by(Ticket.created_at.desc()).all()
        return [_ticket_to_out(t) for t in tickets]
    finally:
        db.close()


@app.post("/triage", response_model=TriageResponse, tags=["triage"])
async def triage_ticket(body: TriageRequest):
    db = SessionLocal()
    try:
        ticket = db.query(Ticket).filter(Ticket.ticket_id == body.ticket_id).first()
        if not ticket:
            raise HTTPException(status_code=404, detail=f"Ticket {body.ticket_id} not found.")
        t_id = ticket.ticket_id
        m_id = ticket.merchant_id
        subject = ticket.subject
        t_body = ticket.body
    finally:
        db.close()

    try:
        state = run_triage(
            ticket_id=t_id,
            merchant_id=m_id,
            subject=subject,
            body=t_body,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return TriageResponse(
        ticket_id=t_id,
        merchant_id=m_id,
        subject=subject,
        category=state.get("category", "general"),
        confidence=state.get("confidence", 0.0),
        routing=state.get("routing", "DRAFT"),
        escalation_reason=state.get("escalation_reason", ""),
        draft_reply=state.get("draft_reply", ""),
        kb_articles=[KBArticle(**a) for a in state.get("kb_articles", [])],
        error=state.get("error", ""),
    )


@app.get("/metrics", response_model=MetricsOut, tags=["observability"])
async def metrics():
    db = SessionLocal()
    try:
        all_tickets = db.query(Ticket).all()
        total = len(all_tickets)
        pending = sum(1 for t in all_tickets if t.status == "pending")
        drafted = sum(1 for t in all_tickets if t.status == "drafted")
        escalated = sum(1 for t in all_tickets if t.status == "escalated")

        confidences = [t.confidence for t in all_tickets if t.confidence is not None]
        avg_conf = round(sum(confidences) / len(confidences), 3) if confidences else 0.0

        by_category: dict[str, int] = {}
        for t in all_tickets:
            if t.category:
                by_category[t.category] = by_category.get(t.category, 0) + 1

        return MetricsOut(
            total=total,
            pending=pending,
            drafted=drafted,
            escalated=escalated,
            avg_confidence=avg_conf,
            by_category=by_category,
        )
    finally:
        db.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
