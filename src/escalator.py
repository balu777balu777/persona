"""
escalator.py — Escalation trigger evaluation and structured human-handoff
JSON generation.
"""

import json
from src.config import CONFIDENCE_THRESHOLD, SENSITIVE_KEYWORDS


def check_escalation_triggers(
    user_query: str,
    context_chunks: list[dict],
    frustration_turns: int = 0,
) -> tuple[bool, str]:
    """
    Determines whether the conversation should be escalated.

    Args:
        user_query: Latest message from the user.
        context_chunks: Retrieved document chunks (may be empty).
        frustration_turns: Number of consecutive turns where sentiment was negative.

    Returns:
        (should_escalate: bool, reason: str)
    """
    # ── Trigger 1: No documents retrieved at all ──────────────────────────────
    if not context_chunks:
        return True, "No relevant knowledge-base content found for this query."

    # ── Trigger 2: Low retrieval confidence ───────────────────────────────────
    best_score = max(c["score"] for c in context_chunks)
    if best_score < CONFIDENCE_THRESHOLD:
        return True, (
            f"Retrieval confidence too low (best score: {best_score:.3f} < "
            f"threshold: {CONFIDENCE_THRESHOLD})."
        )

    # ── Trigger 3: Sensitive topic detection ──────────────────────────────────
    query_lower = user_query.lower()
    for keyword in SENSITIVE_KEYWORDS:
        if keyword in query_lower:
            return True, f"Sensitive topic detected: '{keyword}'."

    # ── Trigger 4: Repeated frustration ──────────────────────────────────────
    if frustration_turns >= 3:
        return True, (
            f"Unresolved frustration over {frustration_turns} consecutive turns."
        )

    return False, ""


def generate_handoff_summary(
    user_query: str,
    persona: str,
    context_chunks: list[dict],
    conversation_history: list[dict] | None = None,
    attempted_steps: list[str] | None = None,
    escalation_reason: str = "",
) -> str:
    """
    Generates a structured JSON handoff payload for a human support agent.

    Returns:
        JSON string ready for display or ticket submission.
    """
    best_score = (
        max(c["score"] for c in context_chunks) if context_chunks else 0.0
    )
    sources_used = list({c["source"] for c in context_chunks})

    handoff = {
        "escalation_reason": escalation_reason,
        "persona": persona,
        "issue_summary": user_query[:200] + ("..." if len(user_query) > 200 else ""),
        "retrieval_confidence": round(best_score, 4),
        "documents_retrieved": sources_used,
        "conversation_history": conversation_history or [],
        "attempted_steps": attempted_steps or [],
        "recommended_next_steps": _recommend_next_steps(persona, escalation_reason),
    }

    return json.dumps(handoff, indent=2)


def _recommend_next_steps(persona: str, reason: str) -> list[str]:
    """Returns tailored next-step recommendations based on persona and trigger."""
    base = [
        "Review the full conversation transcript.",
        "Contact the customer directly within one business hour.",
    ]

    if "billing" in reason.lower() or "refund" in reason.lower() or "charge" in reason.lower():
        base += [
            "Loop in the Billing and Accounts team immediately.",
            "Verify transaction records and apply appropriate credit/refund.",
        ]
    elif "confidence" in reason.lower() or "No relevant" in reason:
        base += [
            "Consult internal knowledge base and senior engineers.",
            "Update the knowledge base with any new resolution steps found.",
        ]
    elif "frustration" in reason.lower():
        base += [
            "Acknowledge previous failed attempts and apologise sincerely.",
            "Offer a direct callback or escalated SLA commitment.",
        ]

    if persona == "Technical Expert":
        base.append("Provide raw logs, API traces, or config diffs upon contact.")
    elif persona == "Business Executive":
        base.append("Lead with business-impact summary and firm resolution timeline.")

    return base
