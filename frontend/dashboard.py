"""
Streamlit CX Ticket Triage Dashboard for Omise internal support team.

Layout:
    Top row   — observability metrics (total / drafted / escalated / avg confidence)
    Left col  — ticket queue with status badges + category filter
    Right col — selected ticket detail + triage panel + draft reply editor
"""

from __future__ import annotations

import os
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

API_BASE = os.getenv("API_BASE", "http://localhost:8000")

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Omise CX Triage",
    page_icon="🎫",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
    .metric-card {
        background: #1e1e2e;
        border-radius: 10px;
        padding: 16px 20px;
        text-align: center;
    }
    .metric-value { font-size: 2rem; font-weight: 700; }
    .metric-label { font-size: 0.78rem; color: #9aa0a6; margin-top: 2px; }
    .badge {
        display: inline-block;
        padding: 2px 10px;
        border-radius: 10px;
        font-size: 0.72rem;
        font-weight: 600;
        color: white;
    }
    .badge-pending   { background: #5f6368; }
    .badge-drafted   { background: #1a73e8; }
    .badge-escalated { background: #d93025; }
    .category-tag {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 0.70rem;
        font-weight: 600;
        background: #2d3748;
        color: #a0aec0;
        margin-left: 4px;
    }
    .routing-draft    { color: #1a73e8; font-weight: 700; }
    .routing-escalate { color: #d93025; font-weight: 700; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# API helpers
# ---------------------------------------------------------------------------

@st.cache_data(ttl=5)
def fetch_tickets(status_filter: str = "all") -> list[dict]:
    params = {}
    if status_filter != "all":
        params["status"] = status_filter
    try:
        r = requests.get(f"{API_BASE}/tickets", params=params, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception:
        return []


@st.cache_data(ttl=5)
def fetch_metrics() -> dict:
    try:
        r = requests.get(f"{API_BASE}/metrics", timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception:
        return {"total": 0, "pending": 0, "drafted": 0, "escalated": 0,
                "avg_confidence": 0.0, "by_category": {}}


def run_triage(ticket_id: str) -> dict | None:
    try:
        r = requests.post(f"{API_BASE}/triage",
                          json={"ticket_id": ticket_id}, timeout=120)
        r.raise_for_status()
        return r.json()
    except Exception as exc:
        return {"error": str(exc)}


# ---------------------------------------------------------------------------
# Badge helpers
# ---------------------------------------------------------------------------

STATUS_COLORS = {"pending": "badge-pending", "drafted": "badge-drafted", "escalated": "badge-escalated"}
CATEGORY_LABELS = {
    "api_error": "⚠️ API Error",
    "billing": "💳 Billing",
    "integration": "🔧 Integration",
    "account_access": "🔑 Account",
    "refund": "↩️ Refund",
    "general": "💬 General",
}
ROUTING_COLORS = {"DRAFT": "routing-draft", "ESCALATE": "routing-escalate"}


def status_badge(status: str) -> str:
    cls = STATUS_COLORS.get(status, "badge-pending")
    return f'<span class="badge {cls}">{status.upper()}</span>'


def category_tag(cat: str) -> str:
    label = CATEGORY_LABELS.get(cat, cat)
    return f'<span class="category-tag">{label}</span>'


# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------

if "selected_ticket_id" not in st.session_state:
    st.session_state.selected_ticket_id = None
if "triage_result" not in st.session_state:
    st.session_state.triage_result = {}
if "edited_draft" not in st.session_state:
    st.session_state.edited_draft = {}

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------

st.markdown("## 🎫 Omise CX Ticket Triage")
st.caption("Internal AI-powered support triage · Powered by LangGraph + LLM + RAG")

# ---------------------------------------------------------------------------
# Metrics row
# ---------------------------------------------------------------------------

metrics = fetch_metrics()
c1, c2, c3, c4, c5 = st.columns(5)

with c1:
    st.metric("Total Tickets", metrics["total"])
with c2:
    st.metric("Pending", metrics["pending"])
with c3:
    st.metric("Auto-Drafted", metrics["drafted"])
with c4:
    st.metric("Escalated", metrics["escalated"])
with c5:
    total_triaged = metrics["drafted"] + metrics["escalated"]
    deflection = round(metrics["drafted"] / total_triaged * 100) if total_triaged > 0 else 0
    avg_conf = round(metrics["avg_confidence"] * 100)
    st.metric("Deflection Rate", f"{deflection}%", help="% of triaged tickets auto-drafted without escalation")

st.divider()

# ---------------------------------------------------------------------------
# Main layout — queue (left) + detail (right)
# ---------------------------------------------------------------------------

col_queue, col_detail = st.columns([1, 2], gap="medium")

# --- Left: Ticket Queue ---
with col_queue:
    st.markdown("### Ticket Queue")

    status_filter = st.selectbox(
        "Filter by status",
        ["all", "pending", "drafted", "escalated"],
        label_visibility="collapsed",
    )

    tickets = fetch_tickets(status_filter)

    if not tickets:
        st.info("No tickets found. Is the backend running?")
    else:
        for t in tickets:
            tid = t["ticket_id"]
            is_selected = st.session_state.selected_ticket_id == tid
            label = f"**{tid}** — {t['subject'][:45]}{'...' if len(t['subject']) > 45 else ''}"

            btn_type = "primary" if is_selected else "secondary"
            if st.button(label, key=f"btn_{tid}", use_container_width=True, type=btn_type):
                st.session_state.selected_ticket_id = tid
                # Clear previous triage result when switching tickets
                if tid not in st.session_state.triage_result:
                    st.session_state.triage_result[tid] = None
                st.rerun()

            badge_html = status_badge(t["status"])
            cat_html = category_tag(t["category"]) if t.get("category") else ""
            st.markdown(
                f'<div style="margin:-8px 0 8px 4px; font-size:0.72rem;">'
                f'{badge_html}{cat_html}'
                f'<span style="color:#9aa0a6; margin-left:8px;">{t["merchant_id"]}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )

# --- Right: Ticket Detail + Triage ---
with col_detail:
    tid = st.session_state.selected_ticket_id

    if not tid:
        st.info("Select a ticket from the queue to begin.")
    else:
        # Fetch fresh ticket data
        all_tickets = fetch_tickets("all")
        ticket = next((t for t in all_tickets if t["ticket_id"] == tid), None)

        if not ticket:
            st.warning("Ticket not found.")
        else:
            # Ticket header
            st.markdown(f"### {ticket['ticket_id']} — {ticket['subject']}")
            col_meta1, col_meta2, col_meta3 = st.columns(3)
            col_meta1.markdown(f"**Merchant:** `{ticket['merchant_id']}`")
            col_meta2.markdown(f"**Status:** {ticket['status'].upper()}")
            col_meta3.markdown(f"**Created:** {ticket['created_at'][:10]}")

            with st.expander("Full ticket message", expanded=True):
                st.markdown(ticket["body"])

            st.divider()

            # Triage action
            triage_result = st.session_state.triage_result.get(tid)

            # If already triaged (from DB), show existing result
            if ticket["status"] != "pending" and not triage_result:
                # Reconstruct from DB data
                triage_result = {
                    "category": ticket.get("category", ""),
                    "confidence": ticket.get("confidence", 0.0),
                    "routing": ticket.get("routing", "DRAFT"),
                    "escalation_reason": ticket.get("escalation_reason", ""),
                    "draft_reply": ticket.get("draft_reply", ""),
                    "kb_articles": [],
                    "error": "",
                }

            if ticket["status"] == "pending" and not triage_result:
                if st.button("Run Triage Agent", type="primary", use_container_width=True):
                    with st.spinner("Classifying ticket and retrieving KB articles…"):
                        result = run_triage(tid)
                    st.session_state.triage_result[tid] = result
                    fetch_tickets.clear()
                    fetch_metrics.clear()
                    st.rerun()
            else:
                # Show triage result
                if triage_result and not triage_result.get("error"):
                    conf_pct = int((triage_result.get("confidence") or 0) * 100)
                    routing = triage_result.get("routing", "DRAFT")
                    category = triage_result.get("category", "")
                    routing_class = ROUTING_COLORS.get(routing, "routing-draft")

                    r1, r2, r3 = st.columns(3)
                    r1.markdown(f"**Category:** {category_tag(category)}", unsafe_allow_html=True)
                    r2.markdown(f"**Confidence:** `{conf_pct}%`")
                    r3.markdown(
                        f'**Routing:** <span class="{routing_class}">{routing}</span>',
                        unsafe_allow_html=True,
                    )

                    if routing == "ESCALATE":
                        st.error(f"Escalation reason: {triage_result.get('escalation_reason', '')}")

                    # KB articles
                    kb = triage_result.get("kb_articles", [])
                    if kb:
                        with st.expander(f"KB Articles Retrieved ({len(kb)})", expanded=False):
                            for a in kb:
                                st.markdown(f"**{a['title']}** — distance: `{a['distance']}`")
                                st.caption(a["content"][:300] + "…")
                                st.divider()

                    # Draft reply editor
                    st.markdown("#### Draft Reply")
                    draft_key = f"draft_{tid}"
                    if draft_key not in st.session_state:
                        st.session_state[draft_key] = triage_result.get("draft_reply", "")

                    edited = st.text_area(
                        "Edit before sending",
                        value=st.session_state[draft_key],
                        height=200,
                        key=f"textarea_{tid}",
                        label_visibility="collapsed",
                    )

                    col_accept, col_rerun = st.columns(2)
                    with col_accept:
                        st.button(
                            "Accept Draft",
                            type="primary",
                            use_container_width=True,
                            help="In production this would send via Zendesk API",
                        )
                    with col_rerun:
                        if st.button("Re-run Triage", use_container_width=True):
                            st.session_state.triage_result[tid] = None
                            fetch_tickets.clear()
                            fetch_metrics.clear()
                            st.rerun()

                elif triage_result and triage_result.get("error"):
                    st.error(f"Triage failed: {triage_result['error']}")
                    if st.button("Retry"):
                        st.session_state.triage_result[tid] = None
                        st.rerun()

# ---------------------------------------------------------------------------
# Category breakdown in sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown("### Category Breakdown")
    by_cat = metrics.get("by_category", {})
    if by_cat:
        for cat, count in sorted(by_cat.items(), key=lambda x: -x[1]):
            label = CATEGORY_LABELS.get(cat, cat)
            st.markdown(f"{label} — **{count}**")
    st.divider()
    st.caption(f"API: `{API_BASE}`")
    if st.button("Refresh", use_container_width=True):
        fetch_tickets.clear()
        fetch_metrics.clear()
        st.rerun()
