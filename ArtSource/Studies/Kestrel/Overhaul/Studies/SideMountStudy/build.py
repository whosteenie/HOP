import bpy as b,bmesh,math as m,sys
from mathutils import Vector as V,Matrix
from math import sin,cos,pi
from pathlib import Path
folder=Path(__file__).resolve().parent
source=folder.parents[1]/'Kestrel.blend'
labels=['01_Billet','02_Threaded','03_Trunnion']
update=lambda:b.context.view_layer.update()
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
def node(name,data,parent):
 o=b.data.objects.new(name+suffix,data);col.objects.link(o);o.parent=parent
 return o
def solid(name,vs,fs,mat=2,edge=0):
 me=b.data.meshes.new(name)
 me.from_pydata([V(v)*.001 for v in vs],[],fs)
 me.materials.append(mats[mat])
 bm=bmesh.new();bm.from_mesh(me)
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 bm.to_mesh(me);bm.free();me.update()
 o=node(name,me,par)
 parts.append(o)
 if edge:finish(o,edge)
 return o
def finish(o,r):
 me=o.data
 for f in me.polygons:f.use_smooth=True
 me.set_sharp_from_angle(angle=.48)
 if r:
  be=o.modifiers.new('Tool radius','BEVEL');be.width=r*.001;be.segments=4;be.angle_limit=.48;be.harden_normals=True
  wn=o.modifiers.new('Face normals','WEIGHTED_NORMAL');wn.keep_sharp=True
 return o
def turn(name,profile,mat=2,axis=Z,n=64,loop=False,edge=0):
 u=Y if abs(axis.y)<.9 else X
 v=axis.cross(u)
 vs=[z*axis+r*(u*cos(j*2*pi/n)+v*sin(j*2*pi/n)) for z,r in profile for j in range(n)]
 fs=[]
 for i in range(len(profile) if loop else len(profile)-1):
  for j in range(n):
   a=i*n+j;c=i*n+(j+1)%n
   fs.append((a,c,(c+n)%len(vs),(a+n)%len(vs)))
 if not loop:fs+=[tuple(range(n))[::-1],tuple(range(len(vs)-n,len(vs)))]
 o=solid(name,vs,fs,mat,edge)
 if n>8 and not edge:finish(o,0)
 return o
def boolean(o,c,op='UNION'):
 mod=o.modifiers.new('Machine','BOOLEAN');mod.operation=op;mod.solver='EXACT';mod.object=c
 update()
 me=b.data.meshes.new_from_object(o.evaluated_get(b.context.evaluated_depsgraph_get()))
 o.modifiers.remove(mod);o.data=me
 parts.remove(c);b.data.objects.remove(c,do_unlink=True)
 assert len(me.polygons)>10
def boot(axis,r):
 # Follow the rubber skin rather than sinking a flat washer through it.
 skin=ob['Rib cage | Fitted sternum'];inv=skin.matrix_world.inverted()
 M=frame.matrix_world;v=axis.cross(Y)
 profile=[(-.42,-1),(-.42,.75),(-.12,1.2),(.45,1.55),(1.1,1.59),(1.65,1.33),(2,.76),(2,-1)]
 vs=[];fs=[];n=72
 for dr,h in profile:
  for j in range(n):
   a=j*2*pi/n;rad=(r+dr)*(cos(a)*Y+sin(a)*v)
   ok,p,_,_=skin.ray_cast(inv@(M@(rad*.001)),inv.to_3x3()@M.to_3x3()@axis)
   assert ok
   vs.append((M.inverted()@(skin.matrix_world@p))*1000-axis*h)
 for i in range(len(vs)):
  k=i-i%n+(i+1)%n;fs.append((i,k,(k+n)%len(vs),(i+n)%len(vs)))
 finish(solid('Thorax seal',vs,fs,17),0)
def socket(body,pivot=False):
 # Spherical seat, diametral clearance 0.5 mm.
 inside=[(-6,14.4),(-1,14.25)]+[(14.25*sin(k*pi/64),14.25*cos(k*pi/64)) for k in range(0,32)]
 boolean(body,turn('Seat tool',inside),'DIFFERENCE')
 finish(body,.42)
 if pivot:
  turn('Wiper',[(-2.95,14),(-2.95,15),(-2.55,15.4),(-2.55,14.3)],1,loop=True)
  turn('Cap seal',[(8.95,16.6),(8.95,16.92),(9.6,16.92),(9.6,16.6)],1,loop=True)
  turn('Retaining collar',[(9.6,16.55),(9.6,17.05),(9.8,17.25),(11.4,17.25),(12,16.65),(12,15.4)],6,loop=True)
  return
 turn('Wiper',[(-2.95,14),(-2.95,15),(-2.55,15.4),(1.2,15.4),(1.2,14.3),(-1,14.23)],1,loop=True)
 turn('Socket rim',[(-2.55,14.9),(-2.55,15.85),(-2.15,16.25),(-.35,16.55),(.6,16.55),(.6,14.9)],2,loop=True)
 turn('Lock ring',[(-.35,16.3),(-.35,16.85),(-.05,17.15),(1.98,17.15),(2.2,17.05),(2.45,16.55),(2.45,14.85),(-.35,14.85)],6,loop=True)
 turn('Isolation ring',[(2.45,14.9),(2.45,16.55),(2.95,16.55),(3.25,16.8),(3.25,14.9)],1,loop=True)

def build(i,s):
 global par,frame,suffix,parts
 suffix='.L' if s>0 else '.R'
 end='.001' if s>0 else ''
 parts=[]
 b.data.objects.remove(ob['Rib stay | Socket'+end],do_unlink=True)
 if i:b.data.objects.remove(ob['Rib stay | Compression boot'+end],do_unlink=True)
 frame=node('Mount frame',None,ob['Rib anchor'+suffix])
 frame.rotation_euler=(0,m.radians(14 if i==2 else 8),pi if s<0 else 0)
 frame.empty_display_size=.004;frame.hide_set(True)
 par=frame;update()
 arm=frame.matrix_world.to_3x3().inverted()@V((-36*s,0,30)).normalized()
 if i==0:
  perp=Y.cross(arm)
  outline=[arm*40+perp*10,arm*40-perp*10,arm*22-perp*10,V((-12,0,3.2)),V((0,0,3.2)),V((0,0,18)),V((-10,0,18))]
  n=len(outline)
  vs=[p+Y*y for y in (-16.9,16.9) for p in outline]
  fs=[tuple(range(n)),tuple(range(n,2*n))]+[(k,(k+1)%n,n+(k+1)%n,n+k) for k in range(n) if k!=4]
  arc=[4]
  for j in range(1,48):
   arc.append(len(vs))
   vs.extend(V((16.9*sin(j*pi/48),-16.9*cos(j*pi/48),z)) for z in (3.2,18))
  arc.append(n+4)
  fs.extend((a,a+1,c+1,c) for a,c in zip(arc,arc[1:]))
  fs.extend([tuple(arc),tuple(a+1 for a in arc)])
  body=solid('Machined lug',vs,fs)
  socket(body)
  body.modifiers[0].width=.0009
 elif i==1:
  boot(arm,10.1)
  turn('Threaded insert',[(23.7,9.6),(24.2,10.1),(39,10.1)],2,arm)
  turn('Exposed thread',[(15,7),(26,7)],14,arm)
  turn('Jam nut',[(18.55,11.25),(23.7,11.25)],6,arm,6,edge=.53)
  body=turn('Radial socket',[(3.2,16.8),(5,16.8)]+[(5+12.4*sin(k*pi/36),4.4+12.4*cos(k*pi/36)) for k in range(1,19)])
  boolean(body,turn('Thread boss',[(13,8.75),(18.55,8.75)],2,arm))
  socket(body)
 else:
  boot(-X,11.8)
  turn('Trunnion seat',[(20.1,10.9),(21,11.8),(43,11.8)],2,-X)
  turn('Trunnion bushing',[(19,10.2),(20.1,10.2)],6,-X,edge=.17)
  turn('Journal',[(15.6,7.8),(22,7.8)],14,-X)
  par=node('Swivel',None,frame);par.empty_display_size=.004;par.hide_set(True)
  c=par.constraints.new('LOCKED_TRACK');c.target=ob['Waist anchor'+suffix];c.track_axis='TRACK_NEGATIVE_Z';c.lock_axis='LOCK_X'
  body=turn('Pivot housing',[(-2.6,15.95),(-2.1,16.45),(.4,16.8),(10,16.8),(11,16.55),(16.35,11.2),(16.8,10.4)])
  for sign in [-1,1]:
   boolean(body,turn('Pivot boss',[(15.45,8.5),(18.85,8.5)],2,X*sign))
  socket(body,True)
  turn('Bearing seal',[(18.82,8.5),(19.42,8.5)],1,X,edge=.18)
  turn('Thrust washer',[(19.42,7.4),(20.28,7.4)],6,X,edge=.18)
  cap=turn('Socket drive',[(20.28,6.3),(22.5,6.3)],14,X)
  boolean(cap,turn('Hex tool',[(20.7,3.5),(23,3.5)],14,X,6),'DIFFERENCE')
  finish(cap,.22)
  turn('Recess',[(20.71,3.44),(20.74,3.44)],13,X,6)
 update()
 return parts

from itertools import product
def pose(x,y,z):
 for n in ['Spine','Chest','UpperChest']:rig.pose.bones[n].rotation_euler=[m.radians(a/3) for a in (x,y,z)]
 b.context.view_layer.update()
def direction(t):
 a=ob['Rib anchor.'+t].matrix_world
 return (a.inverted()@ob['Waist anchor.'+t].matrix_world.translation).normalized()
poses=list(product([-30,-15,0,15,30,45],[-25,-12.5,0,12.5,25],[-45,-22.5,0,22.5,45]))

from mathutils.bvhtree import BVHTree
def verify(groups,samples):
 dg=b.context.evaluated_depsgraph_get()
 def prepare(o):
  a=o.evaluated_get(dg);me=a.data
  vs=[v.co.copy() for v in me.vertices];fs=[f.vertices[:] for f in me.polygons]
  def tree(M):
   mat=M@o.matrix_world
   return BVHTree.FromPolygons([mat@v for v in vs],fs)
  return tree
 sets=[]
 for group,t,suf in zip(groups,'RL',['','.001']):
  anchor=ob['Rib anchor.'+t]
  M=anchor.matrix_world.inverted()
  moving=[(o.name,prepare(o)) for o in ob['Waist slide.'+t+'.001'].children if o.type=='MESH' and (o.name.startswith('Rib stay') or o.name.startswith('Waist | Gland') or 'Cylinder' in o.name)]
  print([n for n,f in moving],flush=True);assert moving
  static=[];swivel=[]
  for o in group:
   if o.parent.name.startswith('Swivel'):swivel.append((o.name,prepare(o)))
   else:static.append((o.name,prepare(o)(M)))
  sets.append((t,anchor,moving,static,swivel))
 hits={};peaks=[0,0]
 for p in samples:
  pose(*p)
  for t,anchor,moving,static,swivel in sets:
   M=anchor.matrix_world.inverted()
   a=direction(t)
   for j,obj in enumerate([ob['Mount frame.'+t],ob.get('Swivel.'+t,ob['Mount frame.'+t])]):
    peaks[j]=max(peaks[j],m.degrees(a.angle((M@obj.matrix_world).to_3x3()@(-Z))))
   for n,fn in moving:
    tree=fn(M)
    for name,target in static+[(k,f(M)) for k,f in swivel]:
     if target.overlap(tree):hits.setdefault((n,name),[]).append(p)
 pose(0,0,0)
 print(label,len(samples),peaks,[(k,len(v),v[0]) for k,v in hits.items()],flush=True)

for i,label in enumerate(labels):
 b.ops.wm.open_mainfile(filepath=str(source))
 sc=b.context.scene;ob=b.data.objects;rig=ob['Kestrel Rig'];mats=list(b.data.materials)
 col=b.data.collections.new('06 | '+label);sc.collection.children.link(col)
 groups=[build(i,s) for s in [-1,1]]

 verify(groups,poses)
 b.ops.wm.save_as_mainfile(filepath=str(folder/(label+'.blend')),compress=True)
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
 sc.render.resolution_x=840
 sc.render.resolution_y=840
 sc.cycles.samples=16
 sc.render.use_persistent_data=True
 cam.data.type='ORTHO'
 cam.data.clip_start=.001
 
 
 
 for o in ob:
  if o.users_collection and o.users_collection[0].name.startswith('03 | Arm'):o.hide_render=True
 for name,d in [('Front',(-.52,-1,.05)),('Side',(-1,-.34,.36)),('Flex',(-.8,-1,.16))]:
  target=V((-.141,0,1.232))
  if name=='Flex':
   pose(27,-12,-38)
   anchor=ob['Rib anchor.R'].matrix_world
   target=anchor.translation
   d=anchor.to_3x3()@V(d)
  cam.location=target+V(d)*.4;cam.rotation_euler=(-V(d)).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.152 if name=="Flex" else .119
  sc.render.filepath=str(folder/(label+name+'.png'))
  b.ops.render.render(write_still=True)

