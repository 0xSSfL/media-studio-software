PY ?= python3
PACKAGES := media_intelligence clipping creative_studio channel_profiles houma voice

.PHONY: test test-capabilities scan-secrets
test:
	$(PY) skills/tools/validate_skills.py
	@for p in $(PACKAGES); do \
		echo "== packages/$$p"; \
		(cd packages/$$p && $(PY) -m unittest discover -s tests) || exit 1; \
	done
	$(PY) -m unittest discover -s tools/transcription/tests
	$(PY) -m unittest tools.test_studio

scan-secrets:
	$(PY) tools/scan_secrets.py

# Active offline scorer; no media downloads or generation.
test-capabilities:
	(cd capabilities/clipper-best-moments-benchmark && $(PY) -m unittest discover -s . -p 'test*.py')
