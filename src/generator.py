"""
generator.py — Adaptive response generator using google-generativeai SDK.
"""

import time
import random
import google.generativeai as genai

from src.config import (
    GEMINI_API_KEY,
    LLM_MODEL,
    PERSONA_TECHNICAL,
    PERSONA_FRUSTRATED,
    PERSONA_EXECUTIVE,
)
from src.escalator import check_escalation_triggers, generate_handoff_summary

genai.configure(api_key=GEMINI_API_KEY)

_PERSONA_PROMPTS = {
    PERSONA_TECHNICAL: (
        "You are a Senior Systems Engineer providing technical support. "
        "Provide root-cause analysis, precise API endpoints, configuration parameters, "
        "or code blocks where relevant. Give numbered step-by-step troubleshooting. "
        "Use accurate technical terminology."
    ),
    PERSONA_FRUSTRATED: (
        "You are a deeply empathetic Customer Care Specialist. "
        "Begin with a warm, genuine acknowledgement of the customer's frustration. "
        "Use simple, jargon-free language. Present steps as short numbered bullet points. "
        "Reassure the customer their issue will be resolved."
    ),
    PERSONA_EXECUTIVE: (
        "You are a concise Client Relations Director. "
        "Lead with business impact and current status in one sentence. "
        "Include an estimated timeline for resolution. "
        "Keep total response under 150 words. No technical jargon."
    ),
}


def _call_with_backoff(model, prompt: str, max_retries: int = 4) -> str:
    for attempt in range(max_retries):
        try:
            response = model.generate_content(prompt)
            return response.text
        except Exception as exc:
            if attempt == max_retries - 1:
                raise exc
            time.sleep((2 ** attempt) + random.uniform(0, 1))
    return ""


def generate_adaptive_response(
    user_query: str,
    persona: str,
    context_chunks: list,
    conversation_history: list = None,
    frustration_turns: int = 0,
) -> dict:

    # Step 1: Check escalation
    should_escalate, escalation_reason = check_escalation_triggers(
        user_query, context_chunks, frustration_turns
    )

    if should_escalate:
        handoff = generate_handoff_summary(
            user_query=user_query,
            persona=persona,
            context_chunks=context_chunks,
            conversation_history=conversation_history,
            escalation_reason=escalation_reason,
        )
        return {
            "escalated": True,
            "response": (
                "I'm sorry — I wasn't able to find a precise solution in our knowledge base. "
                "I'm connecting you with a live support specialist who will be in touch shortly."
            ),
            "handoff_summary": handoff,
            "sources_used": [],
        }

    # Step 2: Build prompt
    persona_instructions = _PERSONA_PROMPTS.get(persona, _PERSONA_PROMPTS[PERSONA_FRUSTRATED])
    context_text = "\n\n".join(
        [f"[Source: {c['source']}]\n{c['text']}" for c in context_chunks]
    )

    full_prompt = (
        f"{persona_instructions}\n\n"
        "CRITICAL RULES:\n"
        "- Base your response ONLY on the factual context documents below.\n"
        "- Do NOT hallucinate or invent information not in the documents.\n\n"
        f"CONTEXT DOCUMENTS:\n{context_text}\n\n"
        f"CUSTOMER MESSAGE:\n{user_query}"
    )

    # Step 3: Generate
    model = genai.GenerativeModel(
        model_name=LLM_MODEL,
        generation_config=genai.GenerationConfig(temperature=0.2),
    )
    response_text = _call_with_backoff(model, full_prompt)

    return {
        "escalated": False,
        "response": response_text,
        "handoff_summary": None,
        "sources_used": list({c["source"] for c in context_chunks}),
    }
