"""
LangGraph StateGraph for the CX Ticket Triage Agent.

Flow:
    classify_ticket -> retrieve_context -> draft_reply -> check_escalation -> log_and_route -> END
"""

from __future__ import annotations

from langgraph.graph import END, StateGraph

from agent.nodes import (
    classify_ticket,
    retrieve_context,
    draft_reply as generate_draft,
    check_escalation,
    log_and_route,
)
from agent.state import CXAgentState


def build_graph() -> StateGraph:
    graph = StateGraph(CXAgentState)

    graph.add_node("classify_ticket", classify_ticket)
    graph.add_node("retrieve_context", retrieve_context)
    graph.add_node("generate_draft", generate_draft)
    graph.add_node("check_escalation", check_escalation)
    graph.add_node("log_and_route", log_and_route)

    graph.set_entry_point("classify_ticket")
    graph.add_edge("classify_ticket", "retrieve_context")
    graph.add_edge("retrieve_context", "generate_draft")
    graph.add_edge("generate_draft", "check_escalation")
    graph.add_edge("check_escalation", "log_and_route")
    graph.add_edge("log_and_route", END)

    return graph


compiled_graph = build_graph().compile()


def run_triage(ticket_id: str, merchant_id: str, subject: str, body: str) -> CXAgentState:
    initial: CXAgentState = {
        "ticket_id": ticket_id,
        "merchant_id": merchant_id,
        "subject": subject,
        "body": body,
        "category": "",
        "confidence": 0.0,
        "kb_articles": [],
        "draft_reply": "",
        "routing": "DRAFT",
        "escalation_reason": "",
        "error": "",
    }
    return compiled_graph.invoke(initial)
