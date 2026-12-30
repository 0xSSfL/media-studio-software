# Studio opt-in indexed actor color attribute transfer

Actual defect: a correct face shader and material slot on a staged rig rendered
black because its named POINT FLOAT_COLOR layer was absent. This helper finds
explicit Color Attribute nodes, preflights exact indexed topology and
domain/type/count, transfers requested point/corner layers (not UVs, weights,
shapes or arbitrary geometry), then verifies color values and hashes the
result. Run only on a duplicate of the target actor. Do not treat topology
match as proof of attached hair/eyes, texture paths, material appearance or
deformation. Inspect actual render.

Test: `blender -b --disable-autoexec --python tests/blender_test.py`
Actual Blender 4.3.2 synthetic tests passed shader dependency detection,
POINT and CORNER transfer, topology rejection, missing source rejection.
The equivalent direct indexed transfer was verified in the morning actor
integration: restored normal skin from black head; it does not establish
artistic realism. No third-party binaries or private model data.
