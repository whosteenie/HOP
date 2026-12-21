"""Run with Blender in background mode. Requires ../Homage.blend and Tank07.glb."""
import bpy as b, os
from mathutils import Vector as V
out=os.path.dirname(os.path.abspath(__file__))
b.ops.wm.open_mainfile(filepath=os.path.join(out,'..','Homage.blend'))
b.context.preferences.filepaths.save_version=0
sc=b.context.scene
pos=V((-18.15,62.4,20.18))
old=[o for o in sc.objects if o.type in {'MESH','FONT'} and (o.location-pos).xy.length<6.25 and o.location.z>=20.17]
print('Original',len(old),[o.name for o in old if o.type=='FONT'])
assert any(o.type=='FONT' and o.data.body=='07' for o in old)
for o in old:o.hide_render=True;o.hide_set(True)
before=set(sc.objects)
b.ops.import_scene.gltf(filepath=os.path.join(out,'Tank07.glb'))
items=set(sc.objects)-before
parts=[o for o in items if o.type=='MESH']
for o in items:
 if o.type!='MESH':b.data.objects.remove(o,do_unlink=True)
assert len(parts)==21
corners=[o.matrix_world@V(v) for o in parts for v in o.bound_box]
dims=[max(k)-min(k) for k in zip(*corners)]
print('Import',dims,sum(len(o.data.polygons) for o in parts))
assert all(abs(a-b)<.01 for a,b in zip(dims,(12.24,12.24,23.89)))
root=b.data.objects.new('07 | Dry separator | Bob',None);sc.collection.objects.link(root)
for part in parts:part.parent=root
root.location=pos
cam=sc.camera.copy();cam.data=cam.data.copy();sc.collection.objects.link(cam)
cam.location=(-37,23,46);cam.rotation_euler=(V((-10,57,31))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=32;sc.camera=cam
sc.render.filepath='//InSitu.png'
b.ops.wm.save_as_mainfile(filepath=os.path.join(out,'Homage07.blend'))
b.ops.render.render(write_still=True)
