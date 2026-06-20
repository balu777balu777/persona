"""
cli.py — Command-line interface for the Persona-Adaptive Customer Support Agent.
Run with: python cli.py
"""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.config import DATA_DIR
from src.classifier import classify_customer_persona
from src.rag_pipeline import LocalRAGPipeline
from src.generator import generate_adaptive_response

RESET  = "\033[0m"
BOLD   = "\033[1m"
CYAN   = "\033[96m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
BLUE   = "\033[94m"
GREY   = "\033[90m"

PERSONA_COLORS = {
    "Technical Expert":   BLUE,
    "Frustrated User":    RED,
    "Business Executive": GREEN,
}


def print_banner():
    print(f"\n{BOLD}{CYAN}{'='*60}{RESET}")
    print(f"{BOLD}{CYAN}   Persona-Adaptive Customer Support Agent (CLI){RESET}")
    print(f"{BOLD}{CYAN}{'='*60}{RESET}\n")


def print_separator():
    print(f"{GREY}{'─'*60}{RESET}")


def main():
    print_banner()

    # ── Load & index knowledge base ──────────────────────────────────────────
    print(f"{BOLD}Initialising RAG pipeline…{RESET}")
    rag = LocalRAGPipeline()
    summary = rag.ingest_all_documents(DATA_DIR)
    total_chunks = sum(summary.values())
    print(f"{GREEN}✓ Knowledge base indexed: {total_chunks} chunks from {len(summary)} documents{RESET}")
    for doc, count in summary.items():
        if count > 0:
            print(f"  {GREY}• {doc}: {count} new chunks{RESET}")
    print()

    print(f"Type your support query and press Enter. Type {BOLD}'exit'{RESET} to quit.\n")

    history: list[dict] = []
    frustration_turns: int = 0

    while True:
        try:
            user_input = input(f"{BOLD}You:{RESET} ").strip()
        except (EOFError, KeyboardInterrupt):
            print(f"\n{GREY}Session ended.{RESET}")
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit", "q"}:
            print(f"\n{GREY}Goodbye!{RESET}")
            break

        history.append({"role": "user", "content": user_input})
        print_separator()

        # Step 1: Classify persona
        print(f"{GREY}Classifying persona…{RESET}", end="", flush=True)
        classification = classify_customer_persona(user_input)
        persona = classification["persona"]
        cls_conf = classification["confidence"]
        color = PERSONA_COLORS.get(persona, CYAN)
        print(f"\r{BOLD}Persona Detected:{RESET} {color}{persona}{RESET} "
              f"{GREY}(confidence: {cls_conf:.2f}){RESET}")
        print(f"{GREY}Reasoning: {classification['reasoning']}{RESET}")

        # Step 2: Retrieve context
        print(f"{GREY}Retrieving relevant documents…{RESET}", end="", flush=True)
        context_chunks = rag.retrieve_context(user_input)
        best_score = max((c["score"] for c in context_chunks), default=0.0)
        score_color = GREEN if best_score >= 0.55 else (YELLOW if best_score >= 0.45 else RED)
        print(f"\r{BOLD}Retrieval:{RESET} {len(context_chunks)} chunks retrieved "
              f"| Best score: {score_color}{best_score:.3f}{RESET}")
        if context_chunks:
            for c in context_chunks:
                print(f"  {GREY}• [{c['score']:.3f}] {c['source']} (chunk {c['chunk_index']}){RESET}")

        # Track frustration
        if persona == "Frustrated User":
            frustration_turns += 1
        else:
            frustration_turns = 0

        # Step 3: Generate response
        print(f"{GREY}Generating response…{RESET}", end="", flush=True)
        result = generate_adaptive_response(
            user_query=user_input,
            persona=persona,
            context_chunks=context_chunks,
            conversation_history=history[:-1],
            frustration_turns=frustration_turns,
        )
        print("\r", end="")

        print_separator()

        if result["escalated"]:
            print(f"{BOLD}{YELLOW}⚠  ESCALATED TO HUMAN AGENT{RESET}")
        print(f"{BOLD}Agent Response:{RESET}\n")
        print(result["response"])

        if result["sources_used"]:
            print(f"\n{BOLD}Sources used:{RESET} {GREY}{', '.join(result['sources_used'])}{RESET}")

        if result["handoff_summary"]:
            print(f"\n{BOLD}{YELLOW}Human Handoff Summary:{RESET}")
            print(result["handoff_summary"])

        history.append({"role": "assistant", "content": result["response"]})
        print_separator()
        print()


if __name__ == "__main__":
    main()
