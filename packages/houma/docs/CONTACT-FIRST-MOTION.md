# Contact-first acting (experimental, opt-in)

**Status:** an additive standard-library utility, not a new renderer or automatic animation. Introduces no changed defaults in performance.Pose, walk, p3_acting, carry, grip_motion, CLI or existing episodes. An episode must opt in only after an actual motion proof and independent artistic QA. Based on owner-liked Cap on the Line R8 contact-first work and quantified limitations of cyclic relative offsets.

## Why this helps
Use registered screen/plate anchors for stance and props. A planted point cannot slide just because the root accelerates, and a rolling heel/toe is an actual physical pivot. Authored absolute frame intervals replace free-running gait phase when acting requires start/stops and exact contact. The existing ground.py support projection, p3_acting.py reach-disc fitting, performance.py drawing, carry.py and grip_motion.py remain reusable. This module only authors and reports deterministic target geometry.

## Minimal example (package directory)

~~~python
from pathlib import Path
import sys
sys.path.insert(0, str(Path.cwd() / "dot"))
from contact_motion import FootGeometry, FootTrack, Phase, PropTrack, PropKey, AnchorBinding

# Screen coordinates: +x right, +y down, clockwise angles. Local coordinates
# are at the actor's selected display scale, measured from actual view artwork.
foot = FootGeometry(ankle=(0,-28), heel=(-20,0), toe=(40,0))
walk = FootTrack(foot, [
    Phase(0, 12, "plant", foot.heel, (100,500), (100,500), support="tile"),
    Phase(12, 18, "roll", foot.toe, (160,500), (160,500), 0,30, support="tile"),
], fps=24)
sample = walk.sample(15)
# draw shoe at sample.transform.point((0,0)) and sample.transform.angle;
# target the leg to sample.ankle, and ground shadow to sample.anchor.
# Numeric-only example: terrain, sensible body balancing and actual sole
# collision still require authoring/inspection.

# One authored prop transform, two registered hand targets during overlap.
prop = PropTrack([PropKey(0,(100,200)),PropKey(24,(240,180),45)],
                 {"left":(-15,0),"right":(15,0)}, fps=24)
giver = AnchorBinding(prop,"left",0,18)
receiver = AnchorBinding(prop,"right",12,24)
assert giver.target(16) == prop.anchor(16,"left")
assert giver.target(19) is None
~~~

## Rules when directing

- Phase(start,end,mode,pivot_local,start_xy,end_xy,start_deg,end_deg,lift,support) uses strictly increasing integer-frame intervals. Adjacent phases share a boundary, where next phase owns the sample. Full transforms must match at that boundary, even when the local pivot changes. Plant = fixed pivot **and** fixed angle; roll = fixed registered heel or toe, changing angle; swing = smooth travel plus sin² clearance with no named support.
- FootGeometry is view-specific and authored at selected display scale. Re-register per cast/view; a mirrored or squashed frontal plate is not validated side/back artwork. FootSample gives the actual transformed shoe origin/pivot, ankle, heel, toe, support ID and mode. Pass ankle target and contact shadow from the same sample; do not recalculate a second approximate foot point. The current legacy renderer's fixed foot rotation must be adapted explicitly for a roll, not silently treated as a rotating rig.
- Body path/weight, pole signs, hand/palm transforms and viewpoint remain the director's responsibility. Choose root and pelvis near the artistic keys inside feasible planted-foot reach; never move an anchor to hide an unreachable pose. solve_joint(start,end,l1,l2,pole_sign) rejects singular and unreachable targets with explicit branch selection rather than clamping/stretching.
- PropTrack is the *single* transform for a held/shared object. Its named anchors move with local geometry, pivot, rotation and scale; AnchorBinding supplies contact target only within an authored inclusive interval. Validate the actual drawn palm relative to the resolved target and its occlusion/hand-on-object silhouette; no invisible attachment claims.
- sample(frame) deterministic from absolute frame. velocity finite-difference px/s, not physics simulation; no mutable integrator or chunk-dependent loop. PropKey.angle unwrapped by author. On a cut, reproject world supports for new camera or state explicitly which new plate space is used.
- Test purposeful pose changes, body mechanics, heel/toe and grip contacts in actual 3–5s action strips before full scenes. Independent reviewer must see the current decoded render; numerical contact drift does not establish acting quality.

## Reproduce and acceptance

From repository root:

~~~sh
(cd packages/houma && PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_contact_motion.py' -v)
make test
make scan-secrets
~~~

The tests are pure stdlib and asset-free: fixed support pivots including roll, swing/land boundaries, exact out-of-order samples, two-link length and branch errors, prop anchors shared by multiple actors, malformed contact rejection.

An isolated Cap R8 proof used existing step times, landing positions, root/body keys, actual illustrated art and terrace; 83 frames at 24fps, 122 supported samples, 0px measured anchor drift, 0px sampled heel/toe below flat floor, ~1.56e-13px max fixed limb segment error, same-source re-render and candidate comparison at 24Hz. Those measurements do **not** prove actual alpha silhouette collision, COM/dynamic balance, reverse or back views, full stair/sitting/turning, or natural viewer motion. Proof media and editable assets remain separately preserved in the authorized production library, not committed. Future adoption requires genuine character acting and independent creative review against the current approved art benchmark.
