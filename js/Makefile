TSC = npx tsc
TSX  = npx tsx

.PHONY: mock live clean

# ── Mock mode ─────────────────────────────────────────────────
# make mock → TypeScript type check (zero errors = pass)

mock:
	cd .. && $(TSC) --noEmit

# ── Live mode ─────────────────────────────────────────────────
# Requires env: IDO_API_KEY, IDO_BASE_URL, LLM_API_KEY, LLM_MODEL, LLM_BASE_URL
#
# make live MODE=notify FW=raw              → fire-and-forget, raw MCP
# make live MODE=notify FW=vercel-ai        → Vercel AI SDK
# make live MODE=notify FW=langchain        → LangChain.js
# make live MODE=park FW=raw                → park, raw MCP
# make live MODE=park FW=vercel-ai SCENARIO=deploy  → rich scenario

FW       ?= raw
MODE     ?= notify
SCENARIO ?=

ifeq ($(FW),raw)
  FW_DIR = raw
else ifeq ($(FW),vercel-ai)
  FW_DIR = vercel-ai
else ifeq ($(FW),langchain)
  FW_DIR = langchain
else
  $(error Unknown FW "$(FW)". Use: raw, vercel-ai, langchain)
endif

ifeq ($(MODE),notify)
  PATTERN_FILE = $(FW_DIR)/5_notification.ts
else ifeq ($(MODE),park)
  PATTERN_FILE = $(FW_DIR)/1_park_external_poll.ts
else
  $(error Unknown MODE "$(MODE)". Use: notify, park)
endif

LIVE_ENV = IDO_API_KEY=$(IDO_API_KEY) IDO_BASE_URL=$(IDO_BASE_URL) IDO_USER_ID=$(IDO_USER_ID) LLM_API_KEY=$(LLM_API_KEY) LLM_MODEL=$(LLM_MODEL) LLM_BASE_URL=$(LLM_BASE_URL)

live:
	cd examples && $(LIVE_ENV) $(if $(SCENARIO),IDO_SCENARIO=$(SCENARIO),) $(TSX) $(PATTERN_FILE)

clean:
	rm -rf ../dist ../dist-examples
