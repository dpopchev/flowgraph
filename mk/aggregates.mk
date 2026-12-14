# The targets that sum up CLEANS, CHECKS and DELIVERABLES; read last, after every
# layer has appended to them. `clean` sits above the Quality banner so the help
# menu still lists it with the cleans of the section before.

.PHONY: clean
clean: $(CLEANS) ## Run every clean -- inputs, keys, settings, scratch, .venv/ untouched
	$(call log_done,cleaned: $(CLEANS) -- inputs$(comma) keys$(comma) settings$(comma) scratch and .venv/ untouched)

# ------------------------------------------------------------------------------
### Quality
# ------------------------------------------------------------------------------

.PHONY: check-unmark
check-unmark:
	@if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then rm -f "$$(git rev-parse --git-path check-passed)"; fi
	$(call log_info,check-passed marker cleared before the checks)

# Each check runs after the marker is cleared, also under make -j.
ifneq ($(strip $(CHECKS)),)
$(CHECKS): | check-unmark
endif

.PHONY: check
check: check-unmark $(CHECKS) ## Run every check -- each layer
	$(call log_done,all checks passed)
	@if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then { git diff HEAD; git status --porcelain; git ls-files -o --exclude-standard -z | xargs -0 -r git hash-object --; } | sha256sum | cut -d' ' -f1 > "$$(git rev-parse --git-path check-passed)"; fi

.PHONY: deliverables
deliverables: $(DELIVERABLES) ## Build every deliverable -- every Task close runs it
ifeq ($(strip $(DELIVERABLES)),)
	$(call log_warn,no deliverable declared -- add one with DELIVERABLES += <target>)
else
	$(call log_done,deliverables built: $(DELIVERABLES))
endif
