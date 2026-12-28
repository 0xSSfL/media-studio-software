"""Explicit relative shape-key routing. No vertex correspondences assumed. Blender 4.3."""
from adapter import need,compatible_action
def route_face(action,source_labels,target_labels,keys):
    need(keys and keys.use_relative and set(source_labels)==set(target_labels),'map every semantic channel')
    need(len(set(target_labels.values()))==len(target_labels),'alias collision')
    need(not keys.animation_data,'refuse to replace existing face animation')
    from bpy.utils import escape_identifier
    routes={}
    for role,old in source_labels.items():
        k=keys.key_blocks.get(target_labels[role])
        need(k and k!=keys.reference_key and not k.mute and k.slider_min<=0 and k.slider_max>=1,'missing or uncalibrated '+role)
        routes['key_blocks["'+escape_identifier(old)+'"].value']=k.path_from_id('value')
    need(len(action.fcurves)==len(routes) and {fc.data_path for fc in action.fcurves}==set(routes),'unmapped expression')
    a=action.copy()
    for fc in a.fcurves:fc.data_path=routes[fc.data_path]
    compatible_action(keys,a)
    keys.animation_data_create().action=a
    return a
