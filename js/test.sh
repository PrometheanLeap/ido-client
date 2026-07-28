#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────
# test.sh — Ido Client JS tests
#
# UNIT TESTS  (no server needed, always fast):
#   ./test.sh unit
#
# LIVE TESTS  (requires: IDO_API_KEY  IDO_BASE_URL  IDO_USER_ID):
#   ./test.sh notify                     # Fire-and-forget notification (all 3 adapters)
#   ./test.sh notify raw                 # Raw MCP only
#   ./test.sh notify vercel-ai           # Vercel AI SDK only
#   ./test.sh notify langchain           # LangChain.js only
#
# LIVE LLM TESTS  (also requires: LLM_API_KEY  LLM_MODEL  LLM_BASE_URL):
#   ./test.sh park                       # Park — all 3 adapters
#   ./test.sh park raw                   # Raw MCP only
#   ./test.sh park vercel-ai deploy      # Vercel AI, deploy scenario
#   ./test.sh all                        # Everything
#
# ── Scenarios (IDO_SCENARIO or 3rd arg to park) ──────────────────────
#   form_demo  | expense | stock | reschedule | deploy | budget | product | incident | conference | contract
# ─────────────────────────────────────────────────────────────────────

set -euo pipefail

CMD="${1:-help}"
FW="${2:-}"
SCENARIO="${3:-}"

TSX="npx tsx"
EXAMPLES_DIR="$(cd "$(dirname "$0")/examples" && pwd)"

[[ -n "$SCENARIO" ]] && export IDO_SCENARIO="$SCENARIO"

fw_dir() {
    case "$1" in
        raw)         echo "raw" ;;
        vercel-ai)   echo "vercel-ai" ;;
        langchain)   echo "langchain" ;;
        *)  echo "Unknown framework '$1'. Use: raw  vercel-ai  langchain" >&2; exit 1 ;;
    esac
}

notify_one()     { echo "$EXAMPLES_DIR/$(fw_dir "$1")/5_notification.ts"; }
park_one()       { echo "$EXAMPLES_DIR/$(fw_dir "$1")/1_park_external_poll.ts"; }

case "$CMD" in

    unit)
        echo "TypeScript type check..."
        cd "$(dirname "$0")" && npx tsc --noEmit
        ;;

    notify)
        if [[ -n "$FW" ]]; then
            echo "Notification test ($FW)..."
            $TSX "$(notify_one "$FW")"
        else
            for fw in raw vercel-ai langchain; do
                echo "=== $fw ==="
                $TSX "$(notify_one "$fw")" | grep -E "Agent:|Detail|Notification"
            done
        fi
        ;;

    park)
        if [[ -n "$FW" ]]; then
            echo "Park test ($FW)${SCENARIO:+ [scenario=$SCENARIO]}..."
            $TSX "$(park_one "$FW")"
        else
            for fw in raw vercel-ai langchain; do
                echo "=== $fw ==="
                $TSX "$(park_one "$fw")" | tail -5
            done
        fi
        ;;

    all)
        echo "=== Unit tests ==="
        "$0" unit
        echo ""
        echo "=== Live: notify ==="
        "$0" notify
        echo ""
        echo "=== Live: park ==="
        "$0" park
        ;;

    *)
        echo "Usage: $0 {unit|notify [fw]|park [fw] [scenario]|all}"
        echo "  fw: raw  vercel-ai  langchain"
        echo "  scenario: form_demo expense stock reschedule deploy budget product incident conference contract"
        ;;

esac
