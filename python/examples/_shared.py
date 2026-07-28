"""Shared utilities for Ido example scripts."""

from __future__ import annotations

import json
import os
from pathlib import Path


# ── Operational instructions (framework-agnostic) ────────────
# Minimal — tool descriptions and the skills guide teach the agent
# how and when to call each tool.
#
# Park mode needs one behavioural signal: stop after sending.
# (The skills guide already says to call ido_get_skills_guide first.)

_OP_PARK = "Once you have sent the surface, reply with exactly: TERMINATE"
_OP_INLINE = ""  # agent polls via ido_check_task as the skills guide instructs
_OP_NOTIFY = ""  # no wait needed — the skills guide covers this


# ── Scenarios ────────────────────────────────────────────────
# Each scenario describes the BUSINESS GOAL only.
# Operational instructions are added by get_system_prompt().

_SCENARIOS: dict[str, dict] = {
    # surface: approval — manager approves or rejects
    "expense": {
        "user_prompt": "I need approval for a $1,200 annual GitHub Copilot Enterprise licence. Build the business case and submit it for manager approval.",
        "park_context": "You are an expense management assistant.",
        "resume_context": (
            "The manager has responded to the GitHub Copilot approval request. "
            "If approved: confirm and provide purchase steps. "
            "If rejected: acknowledge and suggest a lower-cost alternative."
        ),
    },
    # surface: form — trade decision
    "stock": {
        "user_prompt": "Review today's tech stock performance for AAPL, MSFT, and NVDA, then ask me whether I want to make any trades.",
        "park_context": "You are a portfolio assistant.",
        "resume_context": "Confirm the trade details, estimate cost or proceeds, and confirm it is queued.",
    },
    # surface: form — conditional fields
    "reschedule": {
        "user_prompt": "The team outdoor lunch is tomorrow at noon. Check the weather and ask the user whether we should keep it or move it.",
        "park_context": "You are a scheduling assistant.",
        "resume_context": (
            "The user has decided about the outdoor lunch. "
            "If rescheduled: confirm the new slot and draft a short message. "
            "If keeping: note the weather risk and suggest a backup plan."
        ),
    },
    # surface: form — simple demo
    "form_demo": {
        "user_prompt": f"Ask {os.environ.get('IDO_USER_ID', 'the user')} for their name and favourite colour.",
        "park_context": "You are a friendly assistant.",
        "resume_context": "Greet the user by name and comment warmly on their favourite colour.",
    },

    # ── Rich scenarios — agent discovers layouts from skills guide ──

    "deploy": {
        "user_prompt": (
            "Release v2.4.0 is ready for production. 23 commits, 47 files changed. "
            "Auth OIDC refresh (medium risk), new /api/v2/surfaces endpoint (low risk), "
            "DB migration adding indexes (medium risk), dashboard redesign (low risk). "
            "CI passed, staging verified. Submit for manager approval."
        ),
        "park_context": "You are a DevOps release manager.",
        "resume_context": "The manager has responded to the deployment approval.",
    },

    "budget": {
        "user_prompt": (
            "Marketing requests $45,000 for Q3 digital campaign. "
            "Breakdown: Google Ads $18k, LinkedIn Ads $12k, Content $8k, "
            "Landing page $4k, Analytics $3k. Q2 drove 340% ROI. "
            "Already approved by Manager and Finance Lead — needs CFO sign-off."
        ),
        "park_context": "You are a finance approval assistant.",
        "resume_context": "The CFO has responded to the budget request.",
    },

    "product": {
        "user_prompt": (
            "Show me our Q2 product catalogue. We have 4 SKUs: "
            "CloudSync Pro ($29/mo, 4.8★, bestseller), CloudSync Basic ($9/mo, 4.5★), "
            "DataViz Enterprise ($199/mo, 4.9★), and API Gateway ($49/mo, 4.6★). "
            "Include a comparison grid and let me pick which to promote next quarter."
        ),
        "park_context": "You are a product marketing assistant.",
        "resume_context": "The user has selected products to promote.",
    },

    "incident": {
        "user_prompt": (
            "Critical incident: payment-processing latency spiked to 2.3s at 14:32 UTC. "
            "Affected services: Stripe API, order-confirmation queue. "
            "Recovery team engaged. Current status: investigating. Severity: critical. "
            "Notify the on-call manager immediately — no response needed."
        ),
        "park_context": "You are an incident response assistant.",
        "resume_context": "",
    },

    "conference": {
        "user_prompt": (
            "Register me for DevCon 2026. Options: General ($299), VIP ($799), "
            "Workshop ($499). I need to provide name, email, ticket choice, "
            "dietary requirements, and t-shirt size (S-XXL)."
        ),
        "park_context": "You are a conference registration assistant.",
        "resume_context": "Confirm the registration and calculate any extras.",
    },

    "contract": {
        "user_prompt": (
            "Draft a software licence agreement for Acme Corp. "
            "Term: 12 months, seats: 50, price: $75,000. "
            "They need to sign off on the terms, enter their company name and tax ID, "
            "and upload a purchase order. Include a signature block."
        ),
        "park_context": "You are a contract management assistant.",
        "resume_context": "Process the signed agreement and confirm execution.",
    },
}


def get_scenario(scenario: str | None = None) -> dict:
    """Return the scenario dict. Falls back to form_demo."""
    key = scenario or os.environ.get("IDO_SCENARIO", "form_demo")
    return _SCENARIOS.get(key, _SCENARIOS["form_demo"])


def get_system_prompt(mode: str = "default", scenario: str | None = None) -> str:
    """Return the full system prompt for the given mode and scenario.

    Business context comes from the scenario; operational instructions
    (which tools to call, what to avoid) are appended here — once.
    """
    if env := os.environ.get("IDO_SYSTEM_PROMPT", ""):
        return env
    sc = get_scenario(scenario)
    if mode == "park":
        return f"{sc['park_context']}\n\n{_OP_PARK}"
    if mode == "resume":
        return sc["resume_context"]
    if mode in ("inline", "notify"):
        context = sc.get("park_context", sc["user_prompt"])
        return f"{context}\n\n{_OP_INLINE}" if _OP_INLINE else context
    return (
        "You are a helpful AI assistant. Use Ido tools when you need human input. "
        "Call ido_get_skills_guide first. Do NOT include a2ui_layout."
    )


def get_user_prompt(scenario: str | None = None) -> str:
    """Return the user task prompt from env, file, or the scenario default."""
    if prompt := os.environ.get("IDO_USER_PROMPT", ""):
        return prompt
    if path := os.environ.get("IDO_USER_PROMPT_FILE", ""):
        if os.path.isfile(path):
            return Path(path).read_text().strip()
    return get_scenario(scenario)["user_prompt"]


def save_session_history(framework: str, history: list) -> None:
    """Persist conversation history so _resume.py can restore context."""
    path = f"/tmp/ido_{framework}_history.json"
    with open(path, "w") as f:
        json.dump(history, f)


def load_session_history(framework: str) -> list:
    """Load previously saved conversation history."""
    path = f"/tmp/ido_{framework}_history.json"
    if os.path.isfile(path):
        with open(path) as f:
            return json.load(f)
    return []


def format_history_context(history: list) -> str:
    """Format conversation history as readable context for resume."""
    if not history:
        return "(no prior conversation)"
    lines = []
    for entry in history:
        role = entry.get("role", "unknown")
        content = entry.get("content", "")
        lines.append(f"[{role}]: {content[:300]}")
    return "\n".join(lines)


def get_ido_connection() -> dict:
    """Return Ido connection kwargs: base_url and api_key."""
    return {
        "base_url": os.environ.get("IDO_BASE_URL", "http://localhost:8645").rstrip("/"),
        "api_key": os.environ.get("IDO_API_KEY", ""),
    }


def get_llm_config() -> dict:
    """Return LLM config from environment."""
    return {
        "model": os.environ.get("LLM_MODEL", ""),
        "api_key": os.environ.get("LLM_API_KEY", ""),
        "base_url": os.environ.get("LLM_BASE_URL", ""),
        "temperature": float(os.environ.get("LLM_TEMPERATURE", "0")),
    }


def get_ido_web_url() -> str:
    base = os.environ.get("IDO_BASE_URL", "http://localhost:8645")
    return base.replace(":8645", ":5173")


def print_banner(pattern_num: int, pattern_name: str, framework: str, user_prompt: str) -> None:
    print(f"\n  [{pattern_num}] {framework} — {pattern_name}")
    print(f"  Prompt: {user_prompt}\n{'-'*60}")


def print_resume_banner(framework: str, state_ref: str, task_id: str, human_input: dict) -> None:
    print(f"\n{'='*60}")
    print(f"  [{framework}] Resuming for task {task_id[:16]}...")
    print(f"  State: {state_ref}")
    print(f"  Human input: {human_input}")
    print(f"{'-'*60}")
