# mk/wheel.mk -- the PACKAGE level of the Python layer (rules/python.md ->
# Levels): the wheel. Added by add-python next to mk/python.mk only when the
# project ships src/<pkg>; a helper-level repository has no dist target.
# Named to sort after python.mk: make includes mk/*.mk in sorted order.

# ------------------------------------------------------------------------------
### Package
# ------------------------------------------------------------------------------

PKG   ?= flowgraph
SRC   := src/$(PKG)
TESTS := tests
DIST  := $(BUILD)/dist

$(DIST):
	@mkdir -p $@
	$(call log_warn,created $@/ -- a build artifact directory$(comma) removed by make clean)

# The deliverable: the built wheel (makefile.md, Deliverables -- built, not opened).
DELIVERABLES += wheel

.PHONY: wheel
wheel: | $(DIST) ## Build the wheel into build/dist/
	@rm -rf $(DIST)/*.whl
	@$(UV) build --wheel --out-dir $(DIST) >/dev/null
	$(call log_done,wheel built: $$(ls $(DIST)/*.whl))

# A version is installed once, in a folder of its own, and fgraph in the bin folder links to the
# latest: a command or a server running from a version never has it replaced (B-0199#2).
FGRAPH_ROOT ?= $(HOME)/.local/share/flowgraph
FGRAPH_BIN  ?= $(HOME)/.local/bin

.PHONY: install
install: wheel ## Install the built wheel in the folder of its version unless it is there
	@say=$$($(RUN) python scripts/utils/install_fgraph.py --wheel $$(ls $(DIST)/*.whl) \
		--root $(FGRAPH_ROOT) --bin $(FGRAPH_BIN) --python $(PYTHON_VERSION)) || { echo "$$say"; exit 1; }; \
	$(call _log_line,$(GREEN),DONE,$$say)

# The smoke run: the built wheel installed alone into a venv of its own under
# $(SMOKE) runs fgraph init, add story and status on a record of its own, status
# compared with what the source prints, and one exchange of fgraph mcp too. Not
# of check nor of deliverables: the install takes pydantic and tomli-w from the
# cache of uv or from the index.
SMOKE        := $(STATE)/smoke
SMOKE_FGRAPH := $(abspath $(SMOKE))/venv/bin/fgraph
SMOKE_SOURCE := $(RUN) --project $(CURDIR) fgraph
SMOKE_MCP     = printf '%s\n' \
	'{"jsonrpc":"2.0","id":0,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"smoke","version":"1"}}}' \
	'{"jsonrpc":"2.0","method":"notifications/initialized"}' \
	'{"jsonrpc":"2.0","id":1,"method":"tools/list"}' \
	'{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"status","arguments":{"directory":"'"$$PWD"'"}}}'

smoke: export GIT_CONFIG_GLOBAL := /dev/null
smoke: export GIT_CONFIG_NOSYSTEM := 1
smoke: export GIT_AUTHOR_NAME := smoke
smoke: export GIT_AUTHOR_EMAIL := smoke@example.invalid
smoke: export GIT_COMMITTER_NAME := smoke
smoke: export GIT_COMMITTER_EMAIL := smoke@example.invalid

.PHONY: smoke
smoke: wheel ## Install the built wheel alone and run fgraph and fgraph mcp there
	@rm -rf $(SMOKE)/venv $(SMOKE)/project $(SMOKE)/status.* $(SMOKE)/mcp.* && mkdir -p $(SMOKE)/project
	@$(UV) venv --quiet --no-python-downloads --python $(PYTHON_VERSION) $(SMOKE)/venv
	@$(UV) pip install --quiet --python $(SMOKE)/venv $$(ls $(DIST)/*.whl)
	@cd $(SMOKE)/project && git init --quiet --initial-branch main && $(SMOKE_FGRAPH) init >/dev/null
	@cd $(SMOKE)/project && $(SMOKE_FGRAPH) add story 'Raise the smoke runs of fgraph from 0 to 1' \
		--given 'the built wheel' --when 'it is installed alone' --then 'it runs' | grep -qx 'added S-0001'
	@cd $(SMOKE)/project && $(SMOKE_FGRAPH) status > ../status.wheel && $(SMOKE_SOURCE) status > ../status.source
	@diff $(SMOKE)/status.wheel $(SMOKE)/status.source && grep -q 'S-0001' $(SMOKE)/status.wheel
	@cd $(SMOKE)/project && $(SMOKE_MCP) | $(SMOKE_FGRAPH) mcp > ../mcp.wheel && $(SMOKE_MCP) | $(SMOKE_SOURCE) mcp > ../mcp.source
	@diff $(SMOKE)/mcp.wheel $(SMOKE)/mcp.source && grep -q 'S-0001' $(SMOKE)/mcp.wheel
	$(call log_done,smoke run passed: $$(ls $(DIST)/*.whl) installed alone in $(SMOKE)/venv)

# A release builds the version of its tag: the version of pyproject.toml must be
# that of the last v* tag reachable from HEAD, RELEASE_TAG naming another.
RELEASE_TAG ?=

.PHONY: tag-version
tag-version: ## Refuse a version of pyproject.toml other than that of the last v* tag
	@tag="$(RELEASE_TAG)"; [ -n "$$tag" ] || tag="$$(git describe --tags --abbrev=0 --match 'v*')"; \
	version="$$($(UV) version --short)"; \
	if [ "$$tag" != "v$$version" ]; then \
		printf 'make dist: refused -- pyproject.toml names %s, the last tag %s: bump the version of pyproject.toml to %s\n' "$$version" "$$tag" "$${tag#v}" >&2; \
		exit 1; \
	fi
	$(call log_done,pyproject.toml names $$($(UV) version --short)$(comma) the version of its last v* tag)

.PHONY: dist
dist: tag-version check | $(DIST) ## Build the wheel and sdist into build/dist/
	@rm -rf $(DIST)/*
	@$(UV) build --out-dir $(DIST)
	$(call log_done,built $$(ls $(DIST)/*.whl))
