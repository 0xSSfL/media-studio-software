# Licensing & commercialization — unresolved requirements

Recorded 2026-12-24 (owner: commercialization is a future option, not a
current SaaS mission; own media network is primary customer/proving
ground). Current licence: all rights reserved proprietary, third-party
notices preserved. **Not licensing-ready** until the items below close.

## Unresolved

- **Bob licence**: reported MIT, licence text not yet filed/verified
  upstream. Verify and file before any distribution including Bob.
- **SBOM**: no software bill of materials; transitive pip notices
  incomplete. Generate SBOM (e.g. SPDX/CycloneDX) + full notices
  before any sale/licence.
- **GPL boundaries**: Sculta GPL-3.0 subprocess-only — never bundle or
  link. Blender GPL external. ffmpeg/ffprobe LGPL/GPL build-dependent;
  bundling a GPL ffmpeg build triggers source-offer obligations.
  Keep all GPL components external/subprocess-only or replace.
- **Clipmint MIT**: notice now complete in `THIRD_PARTY_NOTICES.md`
  (commit `02c098e`); clean-room extraction evidence retained.
- **YouTube data**: non-authorized YouTube data and derived metrics
  cannot be sold, licensed or redistributed (incl. sample datasets).
  Licensing covers software/workflow only; customers fetch under their
  own API key, quota and 30-day retention. `smi.py` derived-metrics
  guard (`02c098e`) enforces this in code.
- **Neutral template / IP split**: owner targeting (collector config
  handles/searches), Yusuf cast/prompts, merge_score dated tables and
  channel examples are owner IP inside shared packages. Before
  licensing: neutral config templates, split customer/channel
  configuration (channel profiles) from product core.

## Also before licensing

- Demonstrated production reliability + business value on own network.
- Per-engine licence review for external dependencies (see
  `docs/CAPABILITY-INVENTORY.md` licence column).
- No SaaS/billing/dashboard work until owner approves commercialization.
