import bpy as b,bmesh,math as m,sys
from mathutils import Vector as V,Matrix
from math import sin,cos,pi
from pathlib import Path
folder=Path(__file__).resolve().parent
source=folder.parents[1]/'Kestrel.blend'
labels=['04_Inverted','05_RodEnd','06_Recessed']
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
 if True:b.data.objects.remove(ob['Rib stay | Compression boot'+end],do_unlink=True)
 frame=node('Mount frame',None,ob['Rib anchor'+suffix])
 frame.rotation_euler=(0,m.radians([0,14,8][i]),pi if s<0 else 0)
 frame.empty_display_size=.004;frame.hide_set(True)
 par=frame;update()
 arm=frame.matrix_world.to_3x3().inverted()@V((-36*s,0,30)).normalized()
 if i<2:
  b.data.objects.remove(ob['Rib stay | Ball stud'+end],do_unlink=True)
  moving=node('Piston head',None,frame);moving.empty_display_size=.002;moving.hide_set(True)
  c=moving.constraints.new('DAMPED_TRACK');c.target=ob['Waist anchor'+suffix];c.track_axis='TRACK_NEGATIVE_Z'
  if i==0:
   boot(arm,12.5)
   turn('Cleat foot',[(24,11.9),(24.6,12.5),(42,12.5)],2,arm,edge=.3)
   # Fixed ball pin under a shallow cleat.
   turn('Ball pin',[(14*sin(k*pi/96),14*cos(k*pi/96)) for k in range(-47,38)]+[(13.7,5),(18.8,5),(20,6.5),(21,6.5)],7)
   turn('Pin shoulder',[(18.1,6.1),(19.8,8.4),(20.4,8.4)],6,edge=.25)
   # Mill a dogleg from the chest to the pin.
   cross=Y.cross(arm)
   pts=[arm*43+cross*8.8,arm*43-cross*8.8,arm*24-cross*8.8,V((-10,0,20)),V((0,0,20)),V((0,0,29.5)),V((-15,0,29.5))]
   n=len(pts)
   vs=[p+y*Y for y in (-9,9) for p in pts]
   fs=[tuple(range(n)),tuple(range(n,2*n))]+[(k,(k+1)%n,n+(k+1)%n,n+k) for k in range(n) if k!=4]
   arc=[4]
   for j in range(1,25):
    arc.append(len(vs));vs.extend(V((9*sin(j*pi/25),-9*cos(j*pi/25),z)) for z in (20,29.5))
   arc.append(n+4)
   fs.extend((a,a+1,c+1,c) for a,c in zip(arc,arc[1:]))
   fs.extend([tuple(arc),tuple(a+1 for a in arc)])
   solid('Pin cleat',vs,fs,2,.85)
   turn('Bolt seat',[(29.4,6.6),(30.3,6.6)],6,edge=.18)
   turn('Bolt',[(30.3,5.6),(32.8,5.6)],13,Z,6,edge=.28)
   par=moving
   shell=turn('Piston socket',[(1,16.8),(8,16.8),(9,16.6),(15,11.3),(16,10.8),(24,10.8),(28,14.2),(30,14.2)],2,-Z)
   inside=[(-5,14.5),(0,14.25)]+[(14.25*sin(k*pi/64),14.25*cos(k*pi/64)) for k in range(1,32)]
   boolean(shell,turn('Seat tool',inside,2,-Z),'DIFFERENCE');finish(shell,.42)
   turn('Retainer',[(-1.65,14.24),(-1.65,16.2),(-1.3,17),(1.4,17),(1.4,14.24)],6,Z,loop=True,edge=.19)
   turn('Seal',[(1.4,14.25),(1.4,16),(2,15.6),(2,14.25)],1,Z,loop=True)
  else:
   boot(-X,10.7)
   turn('Shoulder stud',[(12,7.2),(16.5,7.2),(19.7,10.7),(42,10.7)],2,-X,edge=.45)
   turn('Inner race',[(-13,6.8),(-12,7.35)]+[(13.6*sin(k*pi/64),13.6*cos(k*pi/64)) for k in range(-20,21)]+[(12,7.35),(13,6.8)],14,X)
   turn('Pin end',[(12,6.5),(15,6.5)],2,X,edge=.36)
   turn('Witness ring',[(15,5.8),(15.7,5.8)],4,X,edge=.18)
   cap=turn('Axle bolt',[(15.7,5.1),(18.3,5.1)],6,X)
   boolean(cap,turn('Hex tool',[(16,2.9),(19,2.9)],13,X,6),'DIFFERENCE');finish(cap,.23)
   turn('Recess',[(16.01,2.88),(16.05,2.88)],13,X,6)
   par=moving
   ref=node('Pin axis',None,frame);ref.location=.5*X;ref.hide_set(True)
   c=moving.constraints.new('LOCKED_TRACK');c.target=ref;c.track_axis='TRACK_X';c.lock_axis='LOCK_Z'
   update()
   body=turn('Rod eye',[(-6.6,16.5),(-5,18.1),(5,18.1),(6.6,16.5)],2,X)
   boolean(body,turn('Forged neck',[(14,6.3),(20,6.3),(27,12.6),(30,12.6)],2,-Z))
   bore=[(13.87*sin(k*pi/64),13.87*cos(k*pi/64)) for k in range(-22,23)]
   boolean(body,turn('Seat tool',bore,2,X),'DIFFERENCE');finish(body,.38)
   for sign in (-1,1):
    turn('Bearing liner',[(6.55,12.35),(6.55,14.55),(7.15,14.3),(7.15,12.35)],13,X*sign,loop=True,edge=.14)
 else:
  # flared elastomer over a steel cartridge
  axis=arm;v=Y.cross(axis)
  skin=ob['Rib cage | Fitted sternum'];inv=skin.matrix_world.inverted();M=frame.matrix_world
  vs=[];fs=[];n=96
  for j in range(n):
   a=j*2*pi/n;u=cos(a)*Y+sin(a)*v
   ok,p,_,_=skin.ray_cast(inv@(M@(u*.020)),inv.to_3x3()@M.to_3x3()@axis)
   assert ok
   p=M.inverted()@(skin.matrix_world@p)*1000
   q=V((18*sin(a),18*cos(a),8.3))
   # Cross direction is outward at positive sine.
   control=q+Z*20
   vs.extend([p+axis*2,p-axis*.4])
   for k in range(1,17):
    t=k/16
    vs.append((1-t)**3*(p-axis*.4)+3*t*(1-t)**2*(p-axis*6-u*4)+3*t*t*(1-t)*control+t**3*q)
   vs.extend([q-Z*1.5,q-Z*2-V((sin(a),cos(a),0))*2])
  stride=len(vs)//n
  for j in range(n):
   for k in range(stride-1):
    a=j*stride+k;c=((j+1)%n)*stride+k
    fs.append((a,c,c+1,a+1))
  fs.extend([tuple(range(0,len(vs),stride)),tuple(range(stride-1,len(vs),stride))])
  body=solid('Rubber saddle',vs,fs,22)
  boolean(body,turn('Cartridge pocket',[(-15,17.3),(12.1,17.3),(16.45,12.4),(17.3,10.5)],22),'DIFFERENCE')
  finish(body,0)
  shell=turn('Steel cartridge',[(3.2,17.45),(4.4,17.45),(5,17.28),(12,17.28),(16,12),(17,10)])
  boolean(shell,turn('Cartridge stem',[(14,8),(39,8)],2,arm))
  socket(shell)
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
  assert moving
  static=[];swivel=[]
  for o in group:
   if o.parent.name.startswith('Piston head'):moving.append((o.name,prepare(o)))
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

for i,label in reversed(list(enumerate(labels))):
 b.ops.wm.open_mainfile(filepath=str(source))
 b.context.preferences.filepaths.save_version=0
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
 sc.cycles.samples=10
 sc.render.use_persistent_data=True
 cam.data.type='ORTHO'
 cam.data.clip_start=.001
 
 
 
 for o in ob:
  if o.users_collection and o.users_collection[0].name.startswith('03 | Arm'):o.hide_render=True
 for name,d in [('Front',(-.52,-1,.05)),('Side',(-1,-.34,.36)),('Context',(-.8,-1,.08)),('Flex',(-.8,-1,.16))]:
  target=V((-.141,0,1.232))
  if name=='Context':target=V((-.117,0,1.186))
  if name=='Flex':
   pose(27,-12,-38)
   anchor=ob['Rib anchor.R'].matrix_world
   target=anchor.translation
   d=anchor.to_3x3()@V(d)
  cam.location=target+V(d)*.4;cam.rotation_euler=(-V(d)).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.152 if name=="Flex" else .322 if name=='Context' else .119
  sc.render.filepath=str(folder/(label+name+'.png'))
  b.ops.render.render(write_still=True)



