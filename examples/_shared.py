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
        "park_context": (
            "You are an expense management assistant. "
            "Your task: submit a $1,200 GitHub Copilot Enterprise annual licence for manager approval. "
            "Business case: reduces developer boilerplate time by ~30%; pays back in under two weeks per developer. "
            "Use surface_type='approval' with a clear context block showing cost, vendor, and ROI."
        ),
        "resume_context": (
            "You are an expense management assistant. "
            "The manager has responded to the GitHub Copilot approval request. "
            "If approved: confirm and provide purchase steps. "
            "If rejected: acknowledge and suggest a lower-cost alternative."
        ),
    },
    # surface: form — trade decision with enum dropdowns
    "stock": {
        "user_prompt": "Review today's tech stock performance for AAPL, MSFT, and NVDA, then ask me whether I want to make any trades.",
        "park_context": (
            "You are a portfolio assistant. "
            "Summarise recent performance for AAPL, MSFT, and NVDA (use your knowledge). "
            "Create an Ido form so the user can make a trade decision. "
            "Form fields: stock (enum: AAPL/MSFT/NVDA/NONE), action (enum: buy/sell/hold), "
            "quantity (number), notes (string, optional)."
        ),
        "resume_context": (
            "You are a portfolio assistant. "
            "The user has submitted their trade instruction. "
            "Confirm the trade details, estimate cost or proceeds, and confirm it is queued."
        ),
    },
    # surface: form — conditional fields for reschedule
    "reschedule": {
        "user_prompt": "The team outdoor lunch is booked for tomorrow at noon. Check the weather and ask the user whether we should keep it or move it.",
        "park_context": (
            "You are a scheduling assistant. "
            "The team has an outdoor lunch tomorrow at noon. "
            "Based on a typical mid-summer London forecast (60 % chance of rain), recommend rescheduling. "
            "Only show fields conditionally: if the user wants to reschedule, show new_slot and notify_team; if they want to keep it, show message. "
            "Form fields: decision (enum: keep_as_is/reschedule), "
            "new_slot (enum: Thursday 12pm/Friday 12pm/Next Monday 12pm), "
            "notify_team (enum: yes/no), message (string, optional)."
        ),
        "resume_context": (
            "You are a scheduling assistant. "
            "The user has decided about the outdoor lunch. "
            "If rescheduled: confirm the new slot and draft a short message to the team. "
            "If keeping: note the weather risk and suggest a backup plan."
        ),
    },
    # surface: form — simple demo
    "form_demo": {
        "user_prompt": f"Ask {os.environ.get('IDO_USER_ID', 'the user')} for their name and favourite colour.",
        "park_context": (
            "Ask the user for their name and favourite colour via an Ido form "
            "(surface_type='form', two string fields: name and colour)."
        ),
        "resume_context": "Greet the user by name and comment warmly on their favourite colour.",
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


def get_ido_connection() -> dict:
    """Return Ido connection kwargs: base_url and api_key."""
    return {
        "base_url": os.environ.get("IDO_BASE_URL", "http://localhost:8645").rstrip("/"),
        "api_key": os.environ.get("IDO_API_KEY", ""),
    }


def get_llm_config() -> dict:
    """Return LLM config from environment (defaults to DeepSeek)."""
    return {
        "model": os.environ.get("LLM_MODEL", "deepseek-v4-pro"),
        "api_key": os.environ.get("LLM_API_KEY", os.environ.get("DEEPSEEK_API_KEY", "")),
        "base_url": os.environ.get("LLM_BASE_URL", "https://api.deepseek.com/v1"),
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
