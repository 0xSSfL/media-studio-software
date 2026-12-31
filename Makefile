PY ?= python3
PACKAGES := media_intelligence clipping creative_studio channel_profiles houma

.PHONY: test scan-secrets
test:
	$(PY) skills/tools/validate_skills.py
	@for p in $(PACKAGES); do \
		echo "== packages/$$p"; \
		(cd packages/$$p && $(PY) -m unittest discover -s tests) || exit 1; \
	done

scan-secrets:
	$(PY) tools/scan_secrets.py
