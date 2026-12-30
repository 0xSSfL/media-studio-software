# Studio production and continuous improvement

## Current direction (owner, 30 December 2026)

Entertainment first: original stories, recognizable expressive cartoon characters, natural Darija, immersive sound, meaningful filmmaking and consistent output. Retain the historic Light Tea / Free Delivery cartoon identity; use existing 2D/2.5D methods, not a return to full-3D character reconstruction. These are Houma-specific choices. Protect Houma EP01 while coordinating one bounded, original non-Houma story beat with Manager Muse using existing authorized assets. Each production may choose a different renderer, art and story. Muse retains the TOI lane.

Director R1c is the selected S01–S06 foundation, not a complete episode. [Episode index](https://drive.google.com/file/d/1QvsEWOfPIwD8Gt0U7sB-OCIDDntrl_gf/view). Earlier approved versions remain available; individually review later scenes before assembly. The 118-frame lunch trim changes subsequent offsets; calculate the final sequence from actual selected frame counts, not the old global timeline.

## Production loop

1. Recover the latest canonical screenplay, approved version, character art, existing movement and previous errors. Scope a scene, identify the action and its story purpose, and lock its audio cues.
2. Stage the composition: real doorway and routes, relative scale, character orientation, eyelines, contact/shadows, supported seats and feet. Keep intentional props visible before use; hands actually reach/grasp/carry/release. Clothing and bag follow body orientation, not a fixed screen coordinate.
3. Author deliberate full-body actions and facial reactions. Anticipation, effort and follow-through should match the sound. Use the existing movement library and relevant historical techniques; interpolation/contact metrics alone cannot guarantee believable acting. Maintain meaningful camera cuts, not arbitrary zooms.
4. Render and review actual footage. Check the entire chronology plus dense samples of transitions and meaningful physical actions; independent reviewers catch new errors, not just the owner's list. Check mouth/voice, object ownership, audio cue timing, and environment continuity. State honestly if synchronized playback or native listening was unavailable.
5. Save a clearly named private review video, exact editable source/dependencies, checksums, replay receipt and QA in Drive. The owner alone promotes a new review version. Retain superseded masters and source, keep review folders clean.
6. After approval, record the precise lesson in Obsidian and extend the current repository. Reuse a verified action or optimization in the next scene. Do not treat a demo, metric, compiled script or test count as an approved scene.

## Repository workflow

- Before new work, search the packages, `capabilities/` and relevant scene-source directory. A successful optimization belongs in GitHub as code, tests, repeatable instructions and sanitized evidence; benchmark/QA binary proof remains in Drive. Redesign only when evidence shows the current method is inadequate.
- Isolate changes in a feature branch; preserve old revisions and keep experiments opt-in. Avoid overlapping edits; inspect remote base and PR changes, reconcile competing fixes without regressing either.
- Run relevant focused tests, `make test`, `make test-capabilities` for the offline opt-in tools, `make scan-secrets` and `git diff --check`. For animation, render and inspect the actual result too. Record measured before/after and limitations. No tests against live external accounts without authorization.
- Link exact scene/version/approval state, source and dependency hashes in the PR, production index, and Obsidian. Open a review PR; merge only when the owner authorizes and applicable checks pass. Merging source never authorizes publication, spending, deployments or starting live watchers.
- Historical Blender experiments, superseded scene-source copies and detailed reports remain in the immutable [archive branch](ARCHIVE.md). Keep main clean: active reusable components only, exact historical recovery and binary dependencies outside the active tree. Select a renderer appropriate to the production’s art style and reuse validated shared tools, not an entire project-specific pipeline. Licensing/provider restrictions and rights are separate from technical readiness.

## Data boundaries

GitHub source; private Google Drive masters, binary archives and evidence via [the shared asset reference index](https://drive.google.com/file/d/1m8B4pVCIVqWFOaNQxXVY0c9zY_Lt7B4J/view) and each production index; [Obsidian Google Drive folder](https://drive.google.com/drive/folders/1SWWv84zk2m36kFKbI8KON4PlBD0s9pUQ) decisions and lessons; Rally operational coordination. No new Dropbox activity. No API keys, tokens, local private paths, credentials or operational datasets in Git. Never copy external code, art, stems, weights or media without authorized provenance and licensing.
