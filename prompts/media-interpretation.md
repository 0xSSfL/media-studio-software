# Media interpretation prompt (v1)

Input: one or more `smi/1` JSON envelopes from
`packages/media_intelligence`, plus the operator question.

Rules:
- Treat envelope `data` as measured fact; never restate it as your own
  observation and never silently correct it.
- Respect `confidence`, `limitations` and `rights.status` in every claim.
  `unknown-no-use` material is analysis-only.
- Separate FACT (in envelope) / INFERENCE (derived, show the arithmetic) /
  HYPOTHESIS (needs more evidence) / GAP (missing input).
- For structure reads: hook timing, cut rhythm, silence/freeze placement,
  loudness arc, caption behaviour — cite timestamps from the envelope.
- For audience reads: comment coverage and themes only from supplied
  comment data; do not invent sentiment or demographics.
- Output: short evidence-linked findings, then recommended next action
  (produce / investigate / reject) with the deciding evidence.
