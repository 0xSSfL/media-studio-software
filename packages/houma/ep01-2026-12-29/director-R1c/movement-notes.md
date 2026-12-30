# Houma Movement Library V1 • performance additions R1b

Private, 2026-12-30. Opt-in extension for the existing cartoon Pose API. Original Library V1, renderer and rigs stay unchanged. Copy direction.py alongside a scene, then apply before actor() and before converting coordinates for supersampling. Use one fresh pose per drawing. No new dependencies.

```python
from direction import glance, brace, step
# Local film frames at 24 Hz. On twos, pass the film frame, not the exposure number.
glance(listener, f, (100,109,135,142), (.9,.7), nod=5)
brace(carrier, f, 171,185,205, sign=-1, depth=.03)
# Graphic tread insert only. Supply the next landing separately.
shoe_contact = step(f, 90,106, (820,448), (638,305), 68)
```

- glance() makes eyes anticipate the tilt and lets the head trail by a few frames. Keep the direction in screen space. Don't double-flip on mirrored cast. Check the actual expression sheet supports gaze changes. In S03 the bespoke passenger needs its own turn clamp in picture.py since almost all his eye ink disappeared at the original yaw.
- brace() adds a brief loading pose before effort. The ankle and palm goals stay unchanged. Always compare achieved grip and ankle positions against the stage. This helper cannot extend an arm or guarantee contact. Do not stack it blindly onto moving feet.
- step() moves a contact through lift, clearance and landing. Stagger the second foot, hold the planted one, draw compression and check the shoe silhouette covers the shin tip on all exposures. Use existing finite_depth_walk for full bodies. This detail insert is a separate drawing of the boots.
- A returned hand restamp can appear detached when the foreground hides the forearm. Check with the camera crop and table matte enabled. The S04 correction in pickup.py is a graphic overdraw specific to its parcel geometry. Refit it for a different set. A reach receipt alone will not catch this.
- When a listener bites during dialogue, keep the change of state through the next scene. Here the cut loaf and crumbs remain in S06 even as chairs and sunlight change.
- Verify the two neighboring shots in the joined master, with sound. Check arm against sleeve, hold/release frames, visible start/end of the action and readability at phone size.

Applied in EP01 R1b. Original artwork and voices remain Studio assets. This extension does not promote any approval or affect unmodified episodes.
