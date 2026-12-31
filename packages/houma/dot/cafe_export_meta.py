"""Blender-only projection matrices and optional counter/bench occlusion mattes for stage reuse."""
def save(scene,views,cams,out):
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    from PIL import Image,ImageDraw,ImageFilter
    import numpy as np, json,bpy
    state={};deps=bpy.context.evaluated_depsgraph_get()
    # Scan 3D bounds once. Rear architecture excluded from prop/seat mattes.
    objs={'counter':[],'bench':[]}
    for ob in scene.objects:
        if ob.type not in ['MESH','CURVE']:continue
        cg=ob.evaluated_get(deps);me=cg.to_mesh()
        if me is None or len(me.vertices)<3:
            cg.to_mesh_clear();continue
        verts=np.array([cg.matrix_world @ v.co for v in me.vertices],float)
        lo,hi=verts.min(0),verts.max(0);mid=(lo+hi)/2
        g='counter' if (2.85<mid[0]<6.44 and 2.1<mid[1]<4.28 and mid[2]<1.95) else ('bench' if (-5.89<mid[0]<-1.65 and 1.35<mid[1]<4.07 and mid[2]<1.05) else None)
        if g:
            me.calc_loop_triangles(); tris=np.asarray([t.vertices[:] for t in me.loop_triangles],dtype=int)
            if tris.size:objs[g].append((verts,tris))
        cg.to_mesh_clear()
    for n,cam in cams.items():
        scene.camera=cam; w,h=views[n][-1];scene.render.resolution_x=w;scene.render.resolution_y=h;bpy.context.view_layer.update()
        mat=np.asarray(cam.calc_matrix_camera(deps,x=w,y=h)) @ np.asarray(cam.matrix_world.inverted())
        P=np.stack([.5*(mat[0]+mat[3]),.5*(mat[3]-mat[1]),mat[3]])
        def point(p):
            q=P @ np.array([*p,1]);return q[:2]/q[2]
        # DCC itself is the oracle for pure NumPy projection. Fail for wrong sensor-fit.
        err=max(np.max(np.abs(point((x,y,z))-np.array([v.x,1-v.y]))) for x,y,z in [(-2.4,-1.22,0),(.6,-.25,3.95),(4,3,2)] for v in [world_to_camera_view(scene,cam,Vector((x,y,z)))])
        if err>.0001:raise ValueError(f'{n} camera projection error {err}')
        state[n]={'native':[w,h],'P':P.tolist(),'lights':{'amber':[4.7,-.48,4.55],'window':[-4.17,3.62,3.10]},'max_projection_error':float(err)}
        if n not in ['wide','medium','portrait','counter']:continue
        for group,coll in objs.items():
            W=w;H=h;im=Image.new('L',(W,H));d=ImageDraw.Draw(im)
            for verts,tris in coll:
                uv=P @ np.vstack((verts.T,np.ones(len(verts))))
                if uv[2].min()<=.02:continue
                xy=(uv[:2]/uv[2]).T*np.array([W,H])
                if xy[:,0].max()<0 or xy[:,0].min()>W or xy[:,1].max()<0 or xy[:,1].min()>H:continue
                for face in tris:
                    p=xy[face];d.polygon([tuple(v) for v in p],fill=255)
            im.filter(ImageFilter.GaussianBlur(.55)).save(out/f'cafe_{n}_{group}_mask.png',optimize=True)
    (out/'cafe_stage.json').write_text(json.dumps(state,indent=2))
