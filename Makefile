PY ?= python3
PACKAGES := media_intelligence clipping creative_studio channel_profiles houma voice

.PHONY: test test-capabilities scan-secrets
test:
	@for p in $(PACKAGES); do \
		echo "== packages/$$p"; \
		(cd packages/$$p && $(PY) -m unittest discover -s tests) || exit 1; \
	done

scan-secrets:
	$(PY) tools/scan_secrets.py

# Offline portable capability checks only; no Blender render, live stream,
# network model download, or voice provider invocation.
CAPABILITY_TEST_DIRS := capabilities/oidn-cpu-adapter/tests capabilities/stance-contact/tests capabilities/v2-live-correction-runner capabilities/amin-v6-expression-proof capabilities/clipper-best-moments-benchmark
test-capabilities:
	@for d in $(CAPABILITY_TEST_DIRS); do \
		echo "== $$d"; \
		(cd $$d && $(PY) -m unittest discover -s . -p 'test*.py') || exit 1; \
	done
