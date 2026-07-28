#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────
# test.sh — Ido Client tests
#
# UNIT TESTS  (no server needed, always fast):
#   ./test.sh unit
#
# LIVE TESTS  (requires: IDO_API_KEY  IDO_BASE_URL  IDO_USER_ID):
#   ./test.sh notify                     # Fire-and-forget notification
#   ./test.sh notify langchain           # LangChain only
#
# LIVE LLM TESTS  (also requires: LLM_API_KEY  LLM_MODEL  LLM_BASE_URL):
#   ./test.sh park                       # Agent parks a surface — all frameworks
#   ./test.sh park adk                   # ADK only
#   ./test.sh park autogen expense       # AutoGen, expense approval scenario
#   ./test.sh resume                     # Resume a previously parked task
#   ./test.sh all                        # Everything
#
# ── Surface types (IDO_SCENARIO or 3rd arg to park) ─────────────────
#
#   form_demo   surface: form      Simple name + colour fields (default)
#   expense     surface: approval  Manager approves $1,200 software licence
#   stock       surface: form      Trade decision — stock/action/quantity dropdowns
#   reschedule  surface: form      Meeting reschedule with conditional time slots
#
#   form     — human fills in fields; agent receives the values on resume
#   approval — human approves or rejects; agent acts on the decision
#   notification — outbound only, no response (./test.sh notify)
#
# ── Override prompts ─────────────────────────────────────────────────
#   export IDO_SCENARIO=expense
#   export IDO_USER_PROMPT="Approve the Q3 cloud budget of \$45,000"
#   export IDO_SYSTEM_PROMPT="You are a finance approval assistant..."
#
# ── Change LLM ───────────────────────────────────────────────────────
#   export LLM_MODEL=gpt-4o
#   export LLM_API_KEY=sk-...
#   export LLM_BASE_URL=https://api.openai.com/v1
# ─────────────────────────────────────────────────────────────────────

set -euo pipefail

PYTEST="${PYTEST:-../.venv/bin/pytest}"
CMD="${1:-help}"
FW="${2:-}"
SCENARIO="${3:-}"

[[ -n "$SCENARIO" ]] && export IDO_SCENARIO="$SCENARIO"

# Map framework name → pytest -k filter
fw_filter() {
    case "$1" in
        langchain)   echo "LangChain" ;;
        adk)         echo "Adk" ;;
        autogen)     echo "AutoGen" ;;
        crewai)      echo "CrewAi" ;;
        pydanticai)  echo "PydanticAi" ;;
        "")          echo "" ;;
        *)  echo "Unknown framework '$1'. Use: langchain  adk  autogen  crewai  pydanticai" >&2; exit 1 ;;
    esac
}

# Pytest is called directly — env vars are already in the shell environment.
# Do not re-export them here; re-exporting empties overrides defaults in the test file.
RUN="$PYTEST"

case "$CMD" in

    unit)
        echo "Unit tests (no server needed)..."
        $PYTEST tests/test_mcp.py tests/test_a2a.py -v
        ;;

    notify)
        FW_FILTER="$(fw_filter "$FW")"
        K="TestLiveNotify${FW_FILTER:+ and $FW_FILTER}"
        echo "Notification tests${FW:+ ($FW)}..."
        $RUN tests/test_live_patterns.py -v -s -k "$K"
        ;;

    park)
        FW_FILTER="$(fw_filter "$FW")"
        K="TestLivePark${FW_FILTER:+ and $FW_FILTER}"
        echo "Park tests${FW:+ ($FW)}${SCENARIO:+ [scenario=$SCENARIO]}..."
        $RUN tests/test_live_patterns.py -v -s -k "$K"
        ;;

    resume)
        echo "Resume test..."
        $RUN tests/test_live_patterns.py::TestLiveResume -v -s
        ;;

    all)
        echo "=== Unit tests ==="
        $PYTEST tests/test_mcp.py tests/test_a2a.py -v
        echo ""
        echo "=== Live tests ==="
        $RUN tests/test_live_patterns.py -v -s
        ;;

    install)
        echo "Installing all framework dependencies..."
        PIP="${PYTEST%/pytest}"/pip
        $PIP install -e ".[adk,autogen,crewai,langchain,pydanticai,callback]"
        ;;

    uninstall)
        echo "Removing framework dependencies..."
        PIP="${PYTEST%/pytest}"/pip
        $PIP uninstall -y \
            google-adk litellm \
            autogen-agentchat autogen-core autogen-ext \
            crewai crewai-core \
            langchain langchain-core langchain-openai langchain-mcp-adapters langgraph \
            2>/dev/null; true
        echo "Done."
        ;;

    clean)
        find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null; true
        rm -rf .pytest_cache src/*.egg-info build/ test*.log
        echo "Cleaned."
        ;;

    help|--help|-h|*)
        grep "^#" "$0" | head -50 | sed 's/^# //' | sed 's/^#//'
        ;;

esac
