import bpy as b
import numpy as np
from mathutils import Vector as V

def polish(o):
 me=o.data
 chest=o.name.startswith('Rib cage')
 white=2 if chest else 1
 normals=[c.vector.copy() for c in me.corner_normals]
 # Sample only broad ceramic faces. The small bevels, recessed walls and
 # gaskets should not bias the highlight on the outside of the shell.
 faces=[f for f in me.polygons if f.material_index==white and f.area>0.000002 and abs(f.normal.z)<.85]
 points=np.array([f.center for f in faces])
 area=np.array([f.area for f in faces])
 directions=np.array([f.normal for f in faces])
 radius=.033 if chest else .019
 cache={}
 for f in me.polygons:
  if f.material_index!=white:continue
  for i in f.loop_indices:
   j=me.loops[i].vertex_index
   n=normals[i]
   p=me.vertices[j].co
   crown=chest and p.z+o.location.z>1.45 and p.y<-.043 and f.normal.y<-.3
   if abs(n.z)>.85 and not crown:continue
   key=(j,round(n.x,3),round(n.y,3),round(n.z,3))
   if key not in cache:
    offset=points-np.array(p)
    distance=np.sum(offset*offset,axis=1)
    angle=directions@np.array(n)
    weights=area*np.exp(-distance/radius**2)*np.clip((angle-.84)/.11,0,1)
    if crown:
     weights=area*np.exp(-distance/.04**2)*(directions[:,2]>.30)*(directions[:,1]<-.42)
    target=V(weights@directions).normalized()
    cache[key]=target if target.dot(n)>.91 or (crown and target.length>.9) else n
   normals[i]=cache[key]
 me.normals_split_custom_set(normals)

for o in b.context.scene.objects:
 if o.name.startswith(('Calf engine | Inlaid shin','Rib cage | Fitted sternum')):polish(o)

# Merge microscopic bevel slivers at the shoulder after baking modifiers.
import bmesh
def clean_bevel(o):
 bm=bmesh.new()
 bm.from_mesh(o.data)
 short=[e for e in bm.edges if e.calc_length()<.000002 and (o.location+e.verts[0].co).z>1.43]
 if short:
  bmesh.ops.remove_doubles(bm,verts=list({v for e in short for v in e.verts}),dist=.000002)
  bm.to_mesh(o.data)
  o.data.update()
 bm.free()
clean_bevel(b.data.objects['Rib cage | Fitted sternum'])
