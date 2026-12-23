import bpy as b, math as m, bmesh
from mathutils import Vector as V
from math import sin,cos,pi
from pathlib import Path
folder=Path(__file__).resolve().parent
ob=b.data.objects
def mesh(name,verts,faces,ma):
 o=ob[name+('.001' if s>0 else '')]
 me=o.data
 me.clear_geometry()
 inv=o.matrix_world.inverted()
 me.from_pydata([inv@pt for pt in verts],[],faces)
 me.update()
 return o
def P(x,y,z):return (s*x,y,z)
G,D,rubber,E,W=range(5)
def hip_cowl():
 # One continuous saddle from the pelvic yoke to the outer return.
 # Rows are in mm from the hip axis. The flat crown seats the piston.
 verts=[];faces=[];mats=[]
 def point(x,y,z):
  verts.append(V(P(x*.001,y*.001,.965+z*.001)))
  return len(verts)-1
 def quad(a,c,d,e,ma=G):
  faces.append((a,c,d,e));mats.append(ma)
 top={};bottom={};normals={}
 xs=[50,53,97,99,102,107,113,119,125,131,136,144,149,153,155,156]
 def section(x):
  u=max(0,min(1,(x-77)/34))
  u=u*u*(3-2*u)
  v=max(0,(x-113)/43)**2
  w=max(0,(x-134)/22)**2
  # Short front skirt with a swept rear hem and rounded outer corners.
  fy=41-2*v-6*w
  fz=50+v
  ry=49+16*u-6*v-11*w
  rz=44-34*u+11*v+12*w
  z=70-4*w
  row=[(-fy,fz),(-fy+.15,fz+1.6),(-fy+.6,fz+3.5),
       (-fy+2,fz+8),(-fy+5-2*w,z-4),(-29+3*w,z-1.4),(-25+2*w,z-.3),
       (-21,z),(-16,z),(-8,z),(0,z),(8,z),(16,z),(21,z),(25,z),
       (31,z-.8),(37-3*w,z-3),(41-4*w,z-7),
       (ry-5,rz+.54*(z-rz)),(ry-2,rz+.29*(z-rz)),
       (ry-.6,rz+4),(ry-.15,rz+1.8),(ry,rz)]
  return row,fy,fz,ry,rz
 # Follow the tapered pelvis on both returns.
 inner=[63,63,64,72,86,92,95,96,97,97,97,97,97,97,97,96,93,87,75,66,62,62,62]
 for j,bx in enumerate(xs):
  for k,ix in enumerate(inner):
   x=bx
   if 2<=j<=7:x=ix+(bx-97)*(119-ix)/22
   row,fy,fz,ry,rz=section(x)
   y,h=row[k]
   if 4<=j<=10 and 7<=k<=13:
    dx,dy=j-7,k-10
    r=max(abs(dx),abs(dy))
    a=m.atan2(dy,dx)
    x=119+15.6*r*cos(a)/3
    y=15.6*r*sin(a)/3
    h=70
   top[j,k]=point(x,y,h)
   a=m.atan2(y,h)
   # Distribute the bore quads independently of the crown curvature.
   low=m.atan2(-fy,fz);high=m.atan2(ry,rz)
   a=low+(high-low)*k/(len(row)-1)
   bottom[j,k]=point(x,54.45*sin(a),54.45*cos(a))
   dy,dh=V(row[min(k+1,len(row)-1)])-V(row[max(k-1,0)])
   normals[top[j,k]]=V((0,0,1)) if 4<=j<=10 and 7<=k<=13 else V((0,-dh,dy)).normalized()
 # Closed ceramic surround with an unsealed bore.
 rim=set();panel=[]
 for j in range(len(xs)-1):
  for k in range(len(row)-1):
   keys=((j,k),(j+1,k),(j+1,k+1),(j,k+1))
   quad(*(bottom[i] for i in keys[::-1]))
   ring=[top[i] for i in keys]
   if 2<=j<13 and 2<=k<20 and not (4<=j<10 and 7<=k<13):
    panel.append(ring)
    for a,c in zip(ring,ring[1:]+ring[:1]):
     if (c,a) in rim:rim.remove((c,a))
     else:rim.add((a,c))
   else:quad(*ring)
 for k in range(len(row)-1):
  for j,d in ((0,1),(len(xs)-1,-1)):
   a,c=(j,k),(j,k+1)
   if d<0:a,c=c,a
   quad(top[a],top[c],bottom[c],bottom[a])
 for j in range(len(xs)-1):
  for k,d in ((0,1),(len(row)-1,-1)):
   a,c=(j,k),(j+1,k)
   if d<0:a,c=c,a
   quad(top[c],top[a],bottom[a],bottom[c])
 bore={top[j,k] for j in range(4,11) for k in range(7,14)}
 waist_edge={top[2,k]:k for k in range(2,21)}
 edge=sorted(rim)
 prev={a:a for a,c in edge}
 for height,ma in [(.2,rubber),(1.35,rubber),(1.72,rubber),(1.95,E),(2.35,W),(3.92,W),(4.38,W)]:
  layer={}
  for a,c in edge:
   layer[a]=len(verts)
   pt=verts[a]+normals[a]*(height*.001)
   if a in waist_edge and height<=1.72:
    # Ease the rubber outward from the underside along the swept hem.
    k=waist_edge[a]
    pt.x-=s*.001*max(0,k-14)*.26*min(1,(1.95-height)/.6)
   verts.append(pt)
  for a,c in edge:quad(prev[a],prev[c],layer[c],layer[a],W if a in bore else ma)
  prev=layer
 for i in {a for f in panel for a in f if a not in prev}:
  verts[i]+=normals[i]*.00438
 for f in panel:quad(*(prev.get(i,i) for i in f),ma=W)
 part=mesh('Hip cowl',verts,faces if s>0 else [f[::-1] for f in faces],G)
 slots=[G,D,rubber,E,W]

 for face,ma in zip(part.data.polygons,mats):face.material_index=slots.index(ma);face.use_smooth=True
 smooth=part.modifiers.get('Continuous saddle')
 smooth.levels=smooth.render_levels=2
 return part

# A standalone study can also start from main with removable plates fitted.
for name in ('Hip plate.L','Hip plate.R'):
 if name in ob:
  b.data.objects.remove(ob[name],do_unlink=True)
for s in [-1,1]:hip_cowl()
b.context.view_layer.update()
from mathutils.bvhtree import BVHTree
dg=b.context.evaluated_depsgraph_get()
def surface(o,slots=None):
 obj=o.evaluated_get(dg)
 pts=[obj.matrix_world@v.co for v in obj.data.vertices]
 faces=[p.vertices[:] for p in obj.data.polygons if slots==None or p.material_index in slots]
 return BVHTree.FromPolygons(pts,faces),[pts[i] for i in set(i for f in faces for i in f)]
waist,_=surface(ob['Pelvic yoke'])
for name in ['Hip cowl','Hip cowl.001']:
 for slots in [[3,4],[2]]:
  tree,pts=surface(ob[name],slots)
  print(name,slots,len(waist.overlap(tree)),min(waist.find_nearest(v)[3]*1000 for v in pts))
  assert not waist.overlap(tree)
 tree,_=surface(ob[name])
 print('self pairs',len(tree.overlap(tree)))
if __name__=='__main__':
 b.ops.wm.save_as_mainfile(filepath=str(folder/'Kestrel.blend'),compress=True)
 import bpy as b,math as m
 from mathutils import Vector as V, Matrix
 sc=b.context.scene
 rig=b.context.object
 ob=b.data.objects
 cam=sc.camera
 w=ob['Wrist.R']
 prefs=b.context.preferences.addons['cycles'].preferences
 prefs.compute_device_type='OPTIX'
 prefs.refresh_devices()
 for d in prefs.devices:d.use=d.type=='OPTIX'
 sc.cycles.device='GPU'
 sc.render.resolution_percentage=100
 sc.render.resolution_x=960
 sc.render.resolution_y=960
 sc.cycles.samples=16
 sc.render.use_persistent_data=True
 cam.data.type='ORTHO'
 cam.data.clip_start=.001


 for name,target,d,w in [('Front',(-.112,-.014,1.029),(-.28,-1,.73),.148),('Rear',(-.112,.026,1.019),(-.4,1,.62),.157),('Overall',(0,0,1.045),(.44,-1,.37),.61),('Fit',(-.119,0,1.041),(-.78,-1,.55),.083)]:
  cam.location=V(target)+V(d)*.33;cam.rotation_euler=(-V(d)).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=w
  sc.render.filepath=str(folder/(name+'.png'))
  b.ops.render.render(write_still=True)
