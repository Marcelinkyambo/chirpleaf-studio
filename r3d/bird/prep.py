"""Mango Bird by Miaru3d (CC BY 4.0) -> smooth, coloured, light-weight parts for the Chirpleaf renderer.  python3 prep.py  -> bird.json"""
import bpy, bmesh, json, base64, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SC = 1.9
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath='mango_src.glb')
src = [o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.vertices) > 1000][0]; MW = src.matrix_world.copy()
im = [i for i in bpy.data.images if i.name.startswith('Image_0')][0]; W, H = im.size; px = np.array(im.pixels[:], np.float32).reshape(H, W, -1)[..., :3]
bm = bmesh.new(); bm.from_mesh(src.data); bm.transform(MW); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.verts.ensure_lookup_table()
seen, comps = set(), []
for v in bm.verts:
    if v.index in seen: continue
    st, C = [v], []; seen.add(v.index)
    while st:
        q = st.pop(); C.append(q.index)
        for e in q.link_edges:
            w = e.other_vert(q)
            if w.index not in seen: seen.add(w.index); st.append(w)
    comps.append(set(C))
PARTS = dict(body=[0], leafA=[1, 2], leafB=[7, 8], wingR=[3], wingL=[4], beakT=[5], beakB=[6], legR=[11, 12, 13, 14, 15], legL=[16, 17, 18, 19, 20]); LV = dict(body=3, leafA=2, leafB=2, wingR=2, wingL=2, beakT=2, beakB=2, legR=2, legL=2)
out, objs = {}, {}
for n, cs in PARTS.items():
    keep = set().union(*[comps[c] for c in cs]); b = bm.copy(); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[v for v in b.verts if v.index not in keep], context='VERTS')
    if n == 'body': r = bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=60); bmesh.ops.triangulate(b, faces=r['faces']); bmesh.ops.recalc_face_normals(b, faces=b.faces); print('filled', len(r['faces']), 'open edges left', sum(e.is_boundary for e in b.edges))
    bmesh.ops.join_triangles(b, faces=b.faces, angle_face_threshold=math.radians(50), angle_shape_threshold=math.radians(60)); 
    for _ in range(2 if n == 'body' else 0): bmesh.ops.smooth_vert(b, verts=b.verts, factor=.35, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    for f in b.faces: f.smooth = True
    me = bpy.data.meshes.new(n); b.to_mesh(me); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o)
    s = o.modifiers.new('s', 'SUBSURF'); s.levels = LV[n]; s.uv_smooth = 'PRESERVE_BOUNDARIES'
    if n == 'body': k = o.modifiers.new('k', 'SMOOTH'); k.factor = .5; k.iterations = 14
    objs[n] = o
dg = bpy.context.evaluated_depsgraph_get()
for n, o in objs.items():
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.calc_loop_triangles(); N = len(me.vertices)
    co = np.empty(N * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); no = np.empty(N * 3, np.float32); me.vertices.foreach_get('normal', no); no = no.reshape(-1, 3)
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    c = px[np.clip((uv[:, 1] * H).astype(int), 0, H - 1), np.clip((uv[:, 0] * W).astype(int), 0, W - 1)]; col = np.zeros((N, 3)); ct = np.zeros(N); np.add.at(col, lv, c); np.add.at(ct, lv, 1); col /= np.maximum(ct, 1)[:, None]
    tr = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', tr)
    out[n] = dict(co=co, no=no, col=col, tr=tr.reshape(-1, 3)); print(n, N, len(tr) // 3, co.min(0).round(3), co.max(0).round(3), col.mean(0).round(2))
# soft contact shading: how much sky each point sees (wings left out because they move)
allv, allt, k = [], [], 0
for n in ('body', 'beakT', 'beakB', 'leafA', 'leafB'): allv.append(out[n]['co']); allt.append(out[n]['tr'] + k); k += len(out[n]['co'])
tree = BVHTree.FromPolygons(np.vstack(allv).tolist(), np.vstack(allt).tolist()); rng = np.random.default_rng(3); D = rng.normal(size=(40, 3)); D /= np.linalg.norm(D, axis=1)[:, None]
for n, p in out.items():
    ao = np.ones(len(p['co']))
    if n in ('body', 'beakT', 'beakB', 'leafA', 'leafB'):
        for i, (c, nn) in enumerate(zip(p['co'], p['no'])):
            h = 0; nv = Vector(nn.tolist()); o = Vector(c.tolist()) + nv * .012
            for d in D: d = Vector((d if d @ nn > 0 else -d).tolist()); h += (tree.ray_cast(o, d, .30)[0] is not None) * 1.
            ao[i] = 1 - h / len(D)
    p['ao'] = ao
enc = lambda a, t: base64.b64encode(np.ascontiguousarray(a, t).tobytes()).decode(); J = {}
for n, p in out.items():
    f = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1); J[n] = dict(p=enc(f(p['co']) * SC, '<f4'), n=enc(f(p['no']), '<f4'), c=enc((np.clip(p['col'], 0, 1) * 255).round(), 'u1'), a=enc((p['ao'] * 255).round(), 'u1'), i=enc(p['tr'], '<u4'))
json.dump(J, open('bird.json', 'w')); print('saved')
