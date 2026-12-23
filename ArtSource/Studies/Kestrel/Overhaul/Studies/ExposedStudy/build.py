import bpy as b, bmesh, math as m
from mathutils import Vector as V, Matrix
from pathlib import Path
folder=Path(__file__).resolve().parent
ob=b.data.objects
sc=b.context.scene
mats=list(b.data.materials)
rig=b.context.object
for o in list(ob):
 if o.name.startswith(('Chin guard','Helmet |','Visor','Sternum | Serial','Shoulder cap','Gauntlet','Dorsal shell','Toe cap','Toe | Inset','Thenar | Shield')):
  o.hide_render=True
  o.hide_set(True)
  continue
 if o.type!='MESH' or not any(ma in (mats[0],mats[8]) for ma in o.data.materials):continue
 if 'Articulated link' in o.name:
  for i,ma in enumerate(o.data.materials):
   if ma in (mats[0],mats[8],mats[4]):o.data.materials[i]=mats[7 if ma==mats[0] else 13]
  continue
 if not o.name.startswith(('Rib cage','Femur | Inlaid','Calf engine','Arm frame','Hip cowl','Patella | Impact','Scapular radiator')):continue
 me=o.data
 bm=bmesh.new();bm.from_mesh(me)
 keep=[22,21] if o.name.startswith('Rib') else [1,2]
 bmesh.ops.delete(bm,geom=[f for f in bm.faces if mats.index(me.materials[f.material_index]) not in keep],context='FACES')
 if o.name.startswith(('Femur','Calf','Arm frame')):
  unseen=set(bm.verts)
  while unseen:
   comp={unseen.pop()};todo=list(comp)
   while todo:
    v=todo.pop()
    for e in v.link_edges:
     w=e.other_vert(v)
     if w in unseen:unseen.remove(w);comp.add(w);todo.append(w)
   if len(comp)<300 and max((o.parent.matrix_world.inverted()@o.matrix_world@v.co).y for v in comp)<0:bmesh.ops.delete(bm,geom=list(comp),context='VERTS')
 edges=[e for e in bm.edges if e.is_boundary]
 new=bmesh.ops.holes_fill(bm,edges=edges,sides=0)['faces']
 if mats[2] not in list(me.materials):me.materials.append(mats[2])
 for f in new:f.material_index=list(me.materials).index(mats[2])
 if o.name.startswith(('Rib','Femur','Calf','Arm frame')):
  me.materials.append(mats[13])
  for f in new:f.material_index=len(me.materials)-1
  bmesh.ops.poke(bm,faces=[f for f in new if len(f.verts)>5])
 bm.to_mesh(me);bm.free();me.update()


col=b.data.collections.new('06 | Exposed systems')
sc.collection.children.link(col)
for name,c in [('Petrol • PCB',(.012,.106,.088,1)),('Copper • Bus',(.58,.213,.061,1))]:
 ma=b.data.materials.new(name);ma.use_nodes=True;ma.diffuse_color=c
 p=ma.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=c;p.inputs['Metallic'].default_value=.78 if 'Copper' in name else .32;p.inputs['Roughness'].default_value=.36
 mats.append(ma)
def link(data,i,pos):
 data.materials.append(mats[i])
 o=b.data.objects.new(data.name,data);col.objects.link(o);o.parent=par;o.location=V(pos)*.001
 return o
def mesh(n,c,v,f,i,r):
 a=b.data.meshes.new(n);a.from_pydata([V(x)*.001 for x in v],[],f);a.update();o=link(a,i,c)
 if r:
  be=o.modifiers.new('Machined edge','BEVEL');be.width=r*.001;be.segments=3;be.harden_normals=True
  o.modifiers.new('Face normals','WEIGHTED_NORMAL')
 return o
def box(c,d,i=2,r=1,n='Carrier'):
 return mesh(n,c,[(x*d[0]/2,y*d[1]/2,z*d[2]/2) for z in [-1,1] for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]],[(0,3,2,1),(4,5,6,7)]+[(j,(j+1)%4,(j+1)%4+4,j+4) for j in range(4)],i,r)
def cyl(a,b,r,i=2,k=32):
 a=V(a);b=V(b);h=(b-a).length/2
 v=[(r*m.cos(j*m.tau/k),r*m.sin(j*m.tau/k),z) for z in [-h,h] for j in range(k)]
 o=mesh('Turned hardware',(a+b)/2,v,[tuple(reversed(range(k))),tuple(range(k,k*2))]+[(j,(j+1)%k,(j+1)%k+k,j+k) for j in range(k)],i,min(.7,h*.32,r*.15))
 o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
 return o
def wire(i,r,*pts):
 a=b.data.curves.new('Harness','CURVE');a.dimensions='3D';a.bevel_depth=.001*r;a.bevel_resolution=3
 sp=a.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1)
 for p,v in zip(sp.bezier_points,pts):p.co=V(v)*.001;p.handle_left_type=p.handle_right_type='AUTO'
 link(a,i,(0,0,0))
def bolt(c,d=(0,-1,0),r=5):
 a=V(c);u=V(d)
 for i,h,k in [(13,.98,32),(6,.77,24),(13,.39,6)]:
  cyl(a-u*r*.45,a+u*r*.19,r*h,i,k);a+=u*r*.16
def pcb(x,y,z,w,h):
 def tile(a,c,l,t,i,depth=2):
  box((x+w*a,y-depth/2,z+h*c),(w*l,depth,h*t),i,min(.48,w*l*.15),'Controller')
 box((x,y+2,z),(w,4,h),-2,1.6,'Logic board')
 for s in [-1,1]:
  for j in range(5):
   tile(.23*s,.11-j*.052,.13,.021,6)
   tile((.30+j*.024)*s,.15,.009,.35-j*.041,-1,.35)
  for j in range(3):tile(s*.34,.33-j*.34,.118,.095,13,5)
  for t in [-1,1]:bolt((x+s*w*.424,y,z+t*h*.433),r=w*.048)
 tile(0,.01,.39,.34,13,5)
 tile(0,.32,.41,.101,14,4)
 for j in range(5):tile(-.2+.1*j,-.31,.055,.12,[6,6,13,5,18][j],4)


def lens(x,y,z,r):
 for i,rad,a,d in [(13,1,0,18),(14,.89,16,24),(6,.8,23,26),(13,.75,25,28),(5,.46,27,29),(3,.41,28,31),(5,.14,30,32)]:
  cyl((x,y-a,z),(x,y-d,z),r*rad,i,48)
par=ob['Head']
box((0,0,103),(146,155,127),13,18)
box((0,-81,110),(164,42,83),2,12)
box((0,-102,111),(151,14,68),1,10)
box((0,-118,143),(160,44,11),14,4)
box((0,-116,77),(145,28,9),7,3)
box((0,-67,55),(90,57,48),14,8)
for j in range(5):box((0,-98,42+j*6),(66,10,3),2,.9)
box((0,6,169),(119,134,34),7,7)
for j in range(7):box((0,15,184+j*4),(98,97,2),14,.6)
pcb(0,-65,171,92,37)
for s in [-1,1]:
 lens(s*37,-107,111,28 if s==1 else 32)
 cyl((s*50,0,102),(s*92,0,102),51,2)
 cyl((s*67,-74,83),(s*67,-30,170),8,14)
 for j in range(3):
  wire([12,13,-1][j],3.4,(s*(49-j*8),41,178),(s*(74+j*7),28,180),(s*(84+j*6),-52,147),(s*(72+j*5),-78,123))
  wire([13,12,13][j],3,(s*(74+j*6),-45,92),(s*(78+j*5),-65,48),(s*(51+j*5),-106,29))
 box((s*80,-75,127),(17,15,25),7,3)
 bolt((s*67,-107,136),r=4)
box((0,-112,42),(109,27,54),13,10)
for j in range(5):box((0,-127,27+j*7),(65,7,3),14,1)
for t in [-1,1]:bolt((t*44,-125,44))
par=ob['UpperChest']
box((0,-95,167),(223,66,192),13,17)
box((0,-108,170),(118,53,205),2,10)
for i,r,a,d in [(13,59,126,137),(2,51,136,143),(6,45,142,145),(13,42,144,146),(5,34,145,147),(9,29,146,149),(13,23,148,150),(5,13,149,151)]:
 cyl((0,-a,169),(0,-d,169),r,i,64)
for j in range(10):
 a=j*m.tau/10;bolt((51*m.sin(a),-142,169+51*m.cos(a)),r=3.6)
for j in range(5):box((0,-135,84+6*j),(82,7,3),14,.7)
for s in [-1,1]:
 pcb(87*s,-131,167,51,90)
 box((s*118,-91,171),(15,57,157),2,5)
 for t in [-1,1]:
  bolt((s*118,-120,171+t*65))
  box((s*84,-128,169+t*51),(39,15,11),14,2)
 for j in range(4):
  wire([12,13,12,25][j],3.4,(s*(74+8*j),-132,216),(s*(69+8*j),-138,236+j*6),(s*(37+6*j),-137,246+j*6),(s*(31+5*j),-76,259+j*4))
  wire([25,-1,13,12][j],3,(s*(72+8*j),-132,119),(s*(65+9*j),-132,94-j*4),(s*(48+7*j),-96,66))
 for j in range(9):box((111*s,137,156+j*9),(58,13,4),14,1)



for s,side in [(1,'.L'),(-1,'.R')]:
 par=ob['ROOT • Kestrel 07']
 co=ob['Hip cowl'+('.001' if s==1 else '')]
 tr=co.matrix_world.inverted()@par.matrix_world
 for x in [112,144]:
  hit,p,n,_=co.ray_cast(tr@V((s*x*.001,-.09,.009)),tr.to_3x3()@V((0,1,0)))
  if hit:bolt(tr.inverted()@p*1000,tr.inverted().to_3x3()@n,4.5)
 for x in [108,146]:
  hit,p,n,_=co.ray_cast(tr@V((s*x*.001,-.019,.09)),tr.to_3x3()@V((0,0,-1)))
  if hit:bolt(tr.inverted()@p*1000,tr.inverted().to_3x3()@n,5)
 par=ob['Patella'+side]
 for t in [-1,1]:bolt((t*31,-85,0))
 for bone,x,y,z,w,h,depth in [('ThighRoll',22,-95,-146,110,244,86),('Knee',17,-43,-210,84,214,86),('BicepRoll',18,-56,-85,81,134,58),('ForearmRoll',0,-39,-87,63,131,45)]:
  par=ob[bone+side];x*=s
  box((x,y+depth/2,z),(w,depth,h),13,9)
  for t in [-1,1]:
   a=x+t*w*.449
   box((a,y+9,z),(w*.113,22,h*.97),2,3)
   for q in [-1,1]:bolt((a,y-2,z+q*h*.427),r=w*.053)
  if bone=='Knee':
   for t in [-1,1]:
    a=x+t*16
    for u,v,r,i in [(-87,87,9,15),(-18,84,13,9),(-22,-14,14,6),(50,57,14,4),(-87,-69,12,14)]:
     cyl((a,y-3,z+u),(a,y-3,z+v),r,i)
   for t in [-1,1]:box((x,y-4,z+t*87),(68,26,12),2,3)
   wire(12,3,(x-19,y-5,z-85),(x,y-14,z-60),(x,y-14,z+63),(x+21,y-6,z+84))
   continue
  if bone=='ForearmRoll':
   for j in range(5):
    a=x+(j-2)*8
    wire([25,14,12,25,14][j],3.5,(a,y+6,z-57),(a,y-6,z-35),(a+4,y-6,z+22),(a,y+6,z+57))
   for t in [-1,1]:box((x,y-5,z+t*37),(51,14,9),2,2)
   continue
  if bone=='BicepRoll':
   for j in range(10):box((x,y-5,z-36+j*8),(41,13,4),14,1)
   for t in [-1,1]:
    wire(12 if t==s else 25,3.6,(x+t*20,y+3,z-55),(x+t*27,y-8,z-36),(x+t*27,y-8,z+36),(x+t*20,y+3,z+55))
   continue
  box((s*38,-48,-284),(115,104,36),7,12)
  box((s*38,-48,-288),(119,107,9),14,4)
  pcb(x-s*.113*w,y-5,z+.184*h,.51*w,h*.428)
  for j in range(3):
   a=x+s*w*(.202+j*.077)
   wire([12,25,-1][j],w*.033,(a,y+3,z+.415*h),(a,y-9,z+.305*h),(a,y-12,z+.05*h),(a-s*w*.045,y-14,z-h*.27),(a-s*w*.165,y+6,z-h*.398))
  for t in [-.29,-.128,.034]:
   a=x+s*w*t
   for u,v,r,i in [(-.36,-.062,.073,14),(-.33,-.09,.075,9),(-.21,-.19,.076,-1)]:
    cyl((a,y-5,z+u*h),(a,y-5,z+v*h),r*w,i)
  for t in [-.362,-.062]:box((x-.12*s*w,y-6,z+t*h),(.52*w,15,h*.045),2,1.2)
  for t in [.21,-.17]:box((x+s*w*.27,y-12,z+t*h),(.31*w,8,6),14,1)
 par=ob['Forefoot'+side]
 for t in [-1,1]:
  box((34*t,-77,-9),(52,64,14),2,6)
  bolt((34*t,-91,-2),(0,0,1))

b.context.view_layer.update()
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
sc.render.resolution_x=1000
sc.render.resolution_y=1500
sc.cycles.samples=16
sc.render.use_persistent_data=True
cam.data.type='ORTHO'
cam.data.clip_start=.001

for name,target,d,w in [('Front',(0,0,.91),(.48,-1,.13),1.95),('Rear',(0,0,.91),(-.5,1,.16),1.95),('Sensors',(0,-.04,1.512),(.72,-1,.32),.625),('Drives',(0,-.04,.765),(-.32,-1,.36),.62)]:
 if name in ('Sensors','Drives'):sc.render.resolution_y=1000
 cam.location=V(target)+V(d)*3
 cam.rotation_euler=(-V(d)).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=w
 sc.render.filepath=str(folder/(name+'.png'))
 b.ops.render.render(write_still=True)
