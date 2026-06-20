"""
classifier.py — Persona classifier using google-generativeai SDK.
"""

import json
import google.generativeai as genai

from src.config import GEMINI_API_KEY, LLM_MODEL, ALL_PERSONAS

genai.configure(api_key=GEMINI_API_KEY)


def classify_customer_persona(user_message: str) -> dict:
    model = genai.GenerativeModel(
        model_name=LLM_MODEL,
        system_instruction=(
            "You are an advanced classification engine. Analyze the sentiment, "
            "vocabulary, and tone of the customer support message and classify it "
            "into exactly one of three personas:\n"
            "1. 'Technical Expert': Uses technical jargon, asks about APIs, logs, configs.\n"
            "2. 'Frustrated User': Uses emotional language, exclamation marks, urgency.\n"
            "3. 'Business Executive': Focuses on business impact, ROI, timelines, brevity.\n\n"
            "Respond ONLY with a valid JSON object with exactly these keys: "
            "persona (string), confidence (number 0-1), reasoning (string). "
            "No markdown, no code blocks, just raw JSON."
        ),
        generation_config=genai.GenerationConfig(temperature=0.1),
    )

    response = model.generate_content(user_message)
    text = response.text.strip()

    # Strip markdown code fences if present
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    text = text.strip()

    try:
        result = json.loads(text)
    except json.JSONDecodeError:
        # Fallback if JSON parsing fails
        result = {
            "persona": "Frustrated User",
            "confidence": 0.5,
            "reasoning": "Could not parse classification response.",
        }

    # Validate persona value
    if result.get("persona") not in ALL_PERSONAS:
        result["persona"] = "Frustrated User"

    return result
