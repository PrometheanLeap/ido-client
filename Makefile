PYTEST = .venv/bin/pytest
PIP    = .venv/bin/pip

.PHONY: mock live install-frameworks uninstall-frameworks clean

# ── Mock mode ─────────────────────────────────────────────────
# make mock                              → all 56 tests
# make mock MODE=notify                  → notification tests only
# make mock MODE=notify FRAMEWORK=adk    → ADK notification only
# make mock FRAMEWORK=langchain          → LangChain everything
# make mock MODE=a2a                     → A2A protocol tests
# make mock MODE=mcp                     → MCP + core tests
# make mock MODE=discovery               → agent card discovery tests
#
# MODE: all (default), notify, a2a, mcp, discovery

FRAMEWORK ?=

ifeq ($(FRAMEWORK),)
  FW_TEST = ""
else ifeq ($(FRAMEWORK),langchain)
  FW_TEST = "LangChain or langchain or CrossFramework"
else ifeq ($(FRAMEWORK),adk)
  FW_TEST = "Adk or ADK or CrossFramework"
else ifeq ($(FRAMEWORK),autogen)
  FW_TEST = "AutoGen or autogen or CrossFramework"
else ifeq ($(FRAMEWORK),crewai)
  FW_TEST = "CrewAi or crewai or CrossFramework"
else
  $(error Unknown FRAMEWORK "$(FRAMEWORK)". Use: langchain, adk, autogen, crewai)
endif

mock:
ifeq ($(or $(MODE),all),all)
	$(PYTEST) tests/ -v $(if $(FW_TEST),-k $(FW_TEST),)
else ifeq ($(MODE),notify)
	$(PYTEST) tests/test_frameworks.py -v $(if $(FW_TEST),-k $(FW_TEST),)
else ifeq ($(MODE),a2a)
	$(PYTEST) tests/test_a2a.py -v $(if $(FW_TEST),-k $(FW_TEST),)
else ifeq ($(MODE),mcp)
	$(PYTEST) tests/test_mcp.py -v $(if $(FW_TEST),-k $(FW_TEST),)
else ifeq ($(MODE),discovery)
	$(PYTEST) tests/test_a2a_discovery.py -v $(if $(FW_TEST),-k $(FW_TEST),)
else
	$(error Unknown MODE "$(MODE)". Use: all, notify, a2a, mcp, discovery)
endif

# ── Live mode ─────────────────────────────────────────────────
# Requires env: IDO_API_KEY, IDO_USER_ID, DEEPSEEK_API_KEY
#
# make live                          → notify, all frameworks
# make live MODE=park                → LLM parks all 4
# make live MODE=park FRAMEWORK=adk  → LLM parks ADK
# make live MODE=resume              → poll + LLM resume

MODE_LIVE  = $(or $(MODE),notify)
LIVE_ENV   = IDO_API_KEY=$(IDO_API_KEY) IDO_USER_ID=$(IDO_USER_ID) DEEPSEEK_API_KEY=$(DEEPSEEK_API_KEY)
LIVE_RUN   = $(LIVE_ENV) $(PYTEST) -v -s

ifeq ($(FRAMEWORK),)
  FW_LPOLL   = TestLivePoll
  FW_LCALL   = TestLiveCallback
  FW_LPARK   = TestLivePark
  FW_LNOTIFY = "send_notification"
else ifeq ($(FRAMEWORK),langchain)
  FW_LPOLL   = TestLivePollLangChain
  FW_LCALL   = TestLiveCallbackLangChain
  FW_LPARK   = TestLiveParkLangChain
  FW_LNOTIFY = "LangChain and send_notification"
else ifeq ($(FRAMEWORK),adk)
  FW_LPOLL   = TestLivePollAdk
  FW_LCALL   = TestLiveCallbackAdk
  FW_LPARK   = TestLiveParkAdk
  FW_LNOTIFY = "Adk and send_notification"
else ifeq ($(FRAMEWORK),autogen)
  FW_LPOLL   = TestLivePollAutoGen
  FW_LCALL   = TestLiveCallbackAutoGen
  FW_LPARK   = TestLiveParkAutoGen
  FW_LNOTIFY = "AutoGen and send_notification"
else ifeq ($(FRAMEWORK),crewai)
  FW_LPOLL   = TestLivePollCrewAi
  FW_LCALL   = TestLiveCallbackCrewAi
  FW_LPARK   = TestLiveParkCrewAi
  FW_LNOTIFY = "CrewAi and send_notification"
endif

live:
ifeq ($(MODE_LIVE),notify)
	$(LIVE_RUN) tests/test_frameworks.py -k $(FW_LNOTIFY)
else ifeq ($(MODE_LIVE),park)
	$(LIVE_RUN) tests/test_live_patterns.py -k "$(FW_LPARK)"
else ifeq ($(MODE_LIVE),resume)
	$(LIVE_RUN) tests/test_live_patterns.py::TestLiveResume -k "resume"
else
	$(error Unknown MODE "$(MODE)". Use: notify, park, resume)
endif

# ── Deps ─────────────────────────────────────────────────────

install-frameworks:
	$(PIP) install ".[adk,autogen,crewai,callback]"
	$(PIP) install "litellm>=1.75.5" "autogen-ext[openai]>=0.4"

uninstall-frameworks:
	$(PIP) uninstall -y google-adk autogen-agentchat autogen-core autogen-ext crewai crewai-core litellm 2>/dev/null; true

# ── Utilities ────────────────────────────────────────────────

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null; true
	rm -rf .pytest_cache src/*.egg-info
