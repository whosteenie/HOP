import bpy as b
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from collections import defaultdict,Counter
import math
sc=b.context.scene
chest=b.data.objects['Rib cage | Fitted sternum']
plates=[o for o in sc.objects if o.name.startswith('Abdominal lamella')]
def boundary():
 edges=set()
 for f in chest.data.polygons:
  if f.material_index!=8:continue
  edges.symmetric_difference_update(f.edge_keys)
 links=defaultdict(list)
 for i,j in edges:
  links[i].append(j);links[j].append(i)
 print(Counter(map(len,links.values())))
 while links:
  start=next(iter(links))
  path=[]
  k=start
  while k in links:
   path.append(k)
   k=next((a for a in links.pop(k) if a in links),None)
  yield path
def geom(o):
 me=o.data
 me.calc_loop_triangles()
 points=[o.matrix_world@v.co for v in me.vertices]
 tris=[tuple(t.vertices) for t in me.loop_triangles]
 return points,tris,BVHTree.FromPolygons(points,tris,all_triangles=True)
cp,ct,tree=geom(chest)
def intersection(plate):
 from mathutils.geometry import intersect_ray_tri
 pp,pt,ptree=geom(plate)
 edges=defaultdict(set)
 coords={}
 for i,j in tree.overlap(ptree):
  hits={}
  a=[cp[k] for k in ct[i]]
  c=[pp[k] for k in pt[j]]
  for src,tgt in ((a,c),(c,a)):
   for k,p in enumerate(src):
    q=src[k-1]
    h=intersect_ray_tri(*tgt,q-p,p,True)
    if h is not None and (q-h).dot(q-p)>=-1e-10:
     hits[tuple(round(s,6) for s in h)]=h
  if len(hits)==2:
   l,r=hits
   coords.update(hits)
   edges[l].add(r);edges[r].add(l)
 print(plate.name,len(edges),Counter(map(len,edges.values())))
 while edges:
  path=[]
  k=min(edges,key=lambda k:len(edges[k]))
  while k in edges:
   path.append(coords[k])
   k=next((a for a in edges.pop(k) if a in edges),None)
  yield path

import numpy as np, bmesh
from pathlib import Path
from bisect import bisect_right
skin=BVHTree.FromPolygons(cp,[tuple(f.vertices) for f in chest.data.polygons if f.material_index==0])
def join(parts):
 parts.sort(key=len)
 path=parts.pop()
 while parts:
  gap,i,r=min(((path[-1]-a[r]).length,i,r) for i,a in enumerate(parts) for r in (0,-1))
  a=parts.pop(i)
  path.extend(a[::-1] if r else a)
 return path

def blur(data,sigma):
 k=round(3*sigma)
 return np.average([np.roll(data,i,axis=0) for i in range(-k,k+1)],axis=0,weights=[math.exp(-.5*(i/sigma)**2) for i in range(-k,k+1)])
def unit(a):
 return a/np.linalg.norm(a,axis=1)[:,None]

def seal(label,path,plate=None,ids=None):
 path=path+[path[0]]
 dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
 count=round(dist[-1]/.0008)
 s=np.arange(count)*dist[-1]/count
 samples=np.array([np.interp(s,dist,axis) for axis in zip(*path)]).T
 p=blur(samples,2.4)
 normal=blur(np.array([skin.find_nearest(V(a))[1] for a in samples]),6)
 tangent=unit(np.roll(p,-1,0)-np.roll(p,1,0))
 side=unit(np.cross(tangent,normal))
 if np.sum(side*(p-p.mean(axis=0)))<0:side*=-1
 normal=unit(np.cross(side,tangent))*np.sign(np.sum(np.cross(side,tangent)*normal))
 profile=[(-.8,-2.8),(-.8,.65),(-.54,1.34),(0,1.68),(.7,1.72),(1.35,1.48),(1.95,.92),(2.15,.25),(2.15,-2.8)]
 if plate:
  profile[0]=(-.8,-10)
  profile[-1]=(2.15,-10)
 width=len(profile)
 verts=np.stack([p+.001*(side*x+normal*y) for x,y in profile],axis=1).reshape(-1,3)
 faces=[]
 for i in range(count):
  a=i*width; c=(i+1)%count*width
  for j in range(width):
   k=(j+1)%width
   faces.append((a+j,c+j,c+k,a+k))
 me=b.data.meshes.new(label)
 me.from_pydata(verts.tolist(),[],faces)
 bm=bmesh.new();bm.from_mesh(me)
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 bm.to_mesh(me);bm.free()
 for f in me.polygons:f.use_smooth=True
 me.materials.append(b.data.materials['Limb | Compression seal'])
 ob=b.data.objects.new(label,me)
 chest.users_collection[0].objects.link(ob)
 src=plate or chest
 for g in src.vertex_groups:
  if g.name not in ('Hips','Spine','Chest','UpperChest'):continue
  group=ob.vertex_groups.new(name=g.name)
  def weight(i):
   return next((v.weight for v in src.data.vertices[i].groups if v.group==g.index),0)
  if plate:
   if weight(0):group.add(list(range(len(verts))),weight(0),'REPLACE')
  else:
   weights=np.interp(s,dist,[weight(i) for i in ids+[ids[0]]])
   for i,w in enumerate(weights):
    if w:group.add(list(range(i*width,(i+1)*width)),w,'REPLACE')
 mod=ob.modifiers.new('Lumbar flexion','ARMATURE')
 mod.object=b.data.objects['Kestrel Rig']
 mod.use_deform_preserve_volume=True

for plate in plates:seal('Ab seal',join(list(intersection(plate))),plate)
for ids in boundary():seal('Back seal',[cp[i] for i in ids],ids=ids)
b.context.view_layer.update()
if __name__=='__main__':
 b.context.preferences.filepaths.save_version=0
 b.ops.wm.save_as_mainfile(filepath=str(Path(__file__).with_name('Kestrel.blend')),relative_remap=True)
