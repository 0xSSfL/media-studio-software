# Channel profiles — contract v1

Lightweight, reusable channel configuration for a multi-channel media
network. Shared engine logic stays in the other packages
(`media_intelligence`, `clipping`, `creative_studio`) and in
global-intelligence-engine; a profile only selects and parameterises it.
GPI and Clipping are operational workers, not channels.

## Contract

- `channel-profile.schema.json` — JSON Schema (draft 2020-12),
  `$id: channel-profile/1`. Versioned via the required
  `schema_version: "channel-profile/1"` field; breaking changes bump it.
- Fields: stable `channel_id`, `kind`
  (original/clipping/explanation/hybrid), `status`
  (sample/proposed/active/paused/retired), platforms, audience +
  editorial promise, language + target market, content pillars,
  branding/packaging, source/authorization policy, production workflow
  selection, publishing + performance feedback, production economics.
- Works for original storytelling and clipping channels alike.
- No credentials, private assets, voice IDs or operational state in a
  profile — references only. Outcomes live in GIE; knowledge in Obsidian
  on Google Drive. See the [shared asset references](https://drive.google.com/file/d/1m8B4pVCIVqWFOaNQxXVY0c9zY_Lt7B4J/view) for private assets and limits. No new Dropbox activity. Each channel may choose a different production workflow and artistic style.
- Channels are recommended from market evidence; this contract does not
  predetermine the portfolio. No dashboard/database/platform is implied.
- Commercial optionality: profiles are the customer-configuration
  separation — engine logic stays shared and licensable, per-channel
  (or per-customer) configuration lives in profiles. Keep interfaces
  documented/versioned and dependencies commercial-license compatible.
  No SaaS/billing/speculative features are built for that possibility.

## Validate

```bash
python3 packages/channel_profiles/validate.py \
  packages/channel_profiles/examples/youssef-kay3awed.json \
  packages/channel_profiles/examples/sample-clipping-channel.json
# one JSON object per file, exit 0 only if all valid (stdlib only)
```

Rules beyond shape: sample profiles must be labelled `SAMPLE`;
`authorized-third-party` sources require `authorization_required: true`;
a clipping channel cannot claim original-only sources; unknown fields
are rejected (keeps secrets/operational state out by construction).

## Examples

- `examples/youssef-kay3awed.json` — real original Darija storytelling
  channel profile.
- `examples/sample-clipping-channel.json` — SAMPLE only, no brand
  commitment; demonstrates the clipping shape and authorization gates.
