"""Copy explicitly selected Blender mesh color layers only across identical indexed topology.
Intended for a local duplicate of an actor asset, not arbitrary retopology.
"""
import hashlib,struct

def topology_digest(mesh):
    h=hashlib.sha256()
    h.update(struct.pack('<III',len(mesh.vertices),len(mesh.loops),len(mesh.polygons)))
    for p in mesh.polygons:
        v=tuple(p.vertices);h.update(struct.pack('<I',len(v)))
        for i in v:h.update(struct.pack('<I',i))
    return h.hexdigest()

def required_color_layers(materials):
    """Direct Color Attribute nodes in the supplied materials, including nested groups."""
    seen=set();layers=set()
    def walk(tree):
        if tree is None or tree.as_pointer() in seen:return
        seen.add(tree.as_pointer())
        for node in tree.nodes:
            if node.bl_idname=='ShaderNodeVertexColor' and node.layer_name:
                layers.add(node.layer_name)
            elif node.type=='GROUP':
                walk(node.node_tree)
    for material in materials:
        if material and material.use_nodes:walk(material.node_tree)
    return sorted(layers)

def transfer(source_mesh,target_mesh,names):
    """Exact copy; preflight all requested dependencies and domains before mutating."""
    if source_mesh is target_mesh:raise ValueError('Source and target must differ')
    a,b=topology_digest(source_mesh),topology_digest(target_mesh)
    if a!=b:raise ValueError('Indexed topology does not match')
    selected=[]
    for name in dict.fromkeys(names):
        src=source_mesh.color_attributes.get(name)
        if src is None:raise ValueError('Source missing '+name)
        dst=target_mesh.color_attributes.get(name)
        if dst and (dst.domain!=src.domain or dst.data_type!=src.data_type or len(dst.data)!=len(src.data)):
            raise ValueError('Target incompatible '+name)
        if len(src.data)!=(len(target_mesh.vertices) if src.domain=='POINT' else len(target_mesh.loops)):
            raise ValueError('Source invalid attribute size '+name)
        selected.append((name,src,dst))
    receipt=[]
    for name,src,dst in selected:
        if dst is None:dst=target_mesh.color_attributes.new(name=name,type=src.data_type,domain=src.domain)
        for i,v in enumerate(src.data):dst.data[i].color=v.color
        h=hashlib.sha256()
        for i,v in enumerate(src.data):
            if max(abs(x-y) for x,y in zip(v.color,dst.data[i].color))>1e-5:raise ValueError('Color mismatch '+name)
            h.update(struct.pack('<4f',*dst.data[i].color))
        receipt.append({'name':name,'domain':src.domain,'data_type':src.data_type,'count':len(src.data),'sha256':h.hexdigest()})
    return {'topology_sha256':a,'attributes':receipt}
