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
sc.render.resolution_x=760
sc.render.resolution_y=760
sc.cycles.samples=8
sc.render.use_persistent_data=True
cam.data.type='ORTHO'
cam.data.clip_start=.001

bones=rig.pose.bones
def rot(n,x=0,y=0,z=0):
 bones[n].rotation_euler=tuple(map(m.radians,(x,y,z)))
def grip(s,mode):
 suffix='.L' if s==1 else '.R'
 rows={'f':[[36,-8,-15,-46],[0,54,-8,45,25],[0,54,-2,45,25],[0,54,5,45,25],[0,54,12,45,25]],'o':[[-12,4,20,20],[-12,-9,0,-34,-33],[-4,-14,0,-36,-33],[6,-19,0,-38,-33],[14,-24,0,-40,-33]],'g':[[35,0,-10,-23],[-8,-12,0,-34,-33],[0,34,0,30,15],[0,34,0,30,15],[0,34,0,30,15]]}[mode]
 for d,row in zip(['Thumb','Index','Middle','Ring','Little'],rows):
  if d=='Thumb':a,u,v,w=row;rot('Opposition'+suffix,a)
  else:a,u,q,v,w=row;rot(d+'Spread'+suffix,a);rot(d+'Roll'+suffix,0,0,q*s)
  for j,r in enumerate([u,v,w]):rot(d+'.'+str(j+1)+suffix,0,s*r)
from pathlib import Path
folder=Path(b.data.filepath).parent/'Showcase/Series02'
base=folder.parents[5]/'Assets/Imported/KINEMATION/FPSAnimationPack'
b.ops.object.mode_set(mode='OBJECT')

original=set(ob)
mats=list(b.data.materials)
guns={}
for model in ['M1911','DGL50']:
 before=set(ob)
 b.ops.wm.fbx_import(filepath=str(base/f'Animations/{model}/Weapon/{model}.FBX'))
 b.context.view_layer.update()
 o=next(o for o in set(ob)-before if o.type=='MESH')
 mesh=o.data.copy();mesh.transform(o.matrix_world)
 for a in set(ob)-before:b.data.objects.remove(a,do_unlink=True)
 o=b.data.objects.new(model,mesh);sc.collection.objects.link(o);guns[model]=o
 o.parent=ob['Wrist.R'];o.rotation_euler.x=m.pi/2
 o.location=(.034,-.087,-.185) if model=='M1911' else (.037,-.09,-.153)
 if model=='M1911':
  for j,i in enumerate([13,14,9]):mesh.materials[j]=mats[i]
 else:
  ma=mesh.materials[0];ma.use_nodes=True;nt=ma.node_tree;p=nt.nodes.get('Principled BSDF')
  tex=nt.nodes.new('ShaderNodeTexImage');tex.image=b.data.images.load(str(base/'Animations/DGL50/Weapon/Textures/DE_Color.TGA'))
  nt.links.new(tex.outputs[0],p.inputs[0]);p.inputs['Metallic'].default_value=.63
hook=ob['Grapple | Stowed']
a=b.data.curves.new('Tether','CURVE');a.dimensions='3D';a.bevel_depth=.005;a.bevel_resolution=4
sp=a.splines.new('POLY');sp.points.add(1)
liner=ob['Winch | Hollow liner']
def center(j):return sum((v.co for v in liner.data.vertices[j:j+48]),V())/48
muzzle=center(1152);breech=center(912);axis=(muzzle-breech).normalized()
assert max((center(j)-muzzle).cross(axis).length for j in range(0,1200,48))<1e-6
sp.points[0].co=(*breech,1);sp.points[1].co=(*(muzzle+axis*15),1)
a.materials.append(mats[14])
line=b.data.objects.new('Tether',a);sc.collection.objects.link(line);line.parent=ob['Winch | Hollow liner']
update=b.context.view_layer.update
def arm(s,ang,lift,roll,el,tw=0,hand='f',wx=0,wy=0):
 t='.L' if s==1 else '.R'
 rot('Shoulder'+t,ang);rot('ShoulderLift'+t,0,-s*lift);rot('BicepRoll'+t,0,0,s*roll);rot('Elbow'+t,el);rot('ForearmRoll'+t,0,0,s*tw);rot('Wrist'+t,wx,s*wy);grip(s,hand)
def leg(s,hip,knee,ank,spread=0,turn=0,bank=0,toe=0):
 t='.L' if s==1 else '.R'
 rot('Hip'+t,hip);rot('Knee'+t,knee);rot('Ankle'+t,ank);rot('HipSpread'+t,0,-s*spread);rot('ThighRoll'+t,0,0,s*turn);rot('AnkleBank'+t,0,s*bank);rot('Forefoot'+t,toe)

# hips, torso, head, left/right arms, left/right legs, camera, elevation, accessory
shots=[
('Breakaway',(10,0,0),(14,0,17),(-21,0,-23),(61,14,-7,-15),(-56,9,-15,-50),(-76,78,-8),(26,63,19),(1,-.44,.02),.12,''),
('Sightline',(0,0,0),(9,0,19),(-7,0,-26),(15,18,-21,-21),(-94,8,0,41,0,'g'),(-22,30,-8,8,8,9),(-9,18,-9,11,9,11),(-.94,-1,-.05),0,'DGL50'),
('Skyline',(-17,9,0),(-9,0,-12),(-26,0,10),(-125,14,0,43,-68,'o'),(38,52,-20,8),(-76,87,18,10),(20,49,20,8),(-1,-.53,-.09),.54,'line'),
('Ironclad',(1,0,0),(17,0,32),(-13,0,-38),(-62,24,-39,-60),(-111,13,-18,44),(-38,51,-13,9),(3,15,-18,13),(-.56,-1,.16),0,''),
('Vault',(22,-8,0),(12,0,17),(-30,0,-24),(-66,43,-14,25,0,'o'),(58,54,-18,13,10,'o'),(-89,90,-9,13,13),(12,84,20,9),(-1,-.71,.26),.36,''),
('ReturnFire',(-6,0,0),(8,0,8),(9,0,-16),(6,42,10,12,0,'o'),(-87,7,0,25,0,'g'),(-38,62,9,12),(16,83,20,12),(-1,-.91,.39),.31,'M1911'),
('HighKick',(-21,-9,0),(7,0,18),(16,0,-22),(16,53,-5,-14),(-63,21,-32,-52),(-89,5,8,9),(27,18,17,8),(.89,-.76,-.07),.15,''),
('Slingshot',(-28,-18,0),(15,0,15),(-13,0,-14),(-126,16,0,44,-35,'f'),(52,62,12,18,10,'o'),(-43,67,14,11),(13,24,19,7),(.92,.58,.14),.48,'line'),
('LowGuard',(0,0,0),(19,0,-10),(-17,0,4),(-72,22,-23,-54),(-45,27,-26,-60),(-49,67,-18,10,6,12),(-39,56,-17,12,7,13),(.42,-1,.09),0,''),
('Afterburn',(14,0,0),(14,0,-19),(-22,0,12),(-56,8,-15,-44),(42,9,-16,-36), (23,42,19),(-78,68,7),(.84,.77,-.06),.07,'')]


ob['Stage'].hide_render=True
path=[(-18,0)]+[(2+2*m.sin(j*m.pi/48),2-2*m.cos(j*m.pi/48)) for j in range(25)]+[(4,18)]
mesh=b.data.meshes.new('Sweep')
mesh.from_pydata([(x,y,z) for y,z in path for x in [-22,22]],[],[(j,j+1,j+3,j+2) for j in range(0,len(path)*2-2,2)])
for p in mesh.polygons:p.use_smooth=True
sweep=b.data.objects.new('Sweep',mesh);sc.collection.objects.link(sweep)
ma=b.data.materials.new('Studio');ma.use_nodes=True;bs=ma.node_tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.61
mesh.materials.append(ma)
def lighting(i,d):
 angle=m.atan2(d[0],-d[1]);sweep.rotation_euler.z=angle
 colors=[(.045,.066,.09,1),(.12,.12,.13,1),(.03,.048,.092,1),(.105,.046,.023,1),(.11,.16,.19,1)]
 bs.inputs['Base Color'].default_value=colors[i%5]
 for j,(pos,power) in enumerate([((-2,-3,3.6),200),((2,-1,2),68),((1,2,3),390)]):
  o=ob['Softbox'+('.00'+str(j) if j else '')];o.location=Matrix.Rotation(angle,3,'Z')@V(pos);o.rotation_euler=(V((0,0,1))-o.location).to_track_quat('-Z','Y').to_euler();o.data.energy=power
  if j==2:o.data.color=[(.25,.7,1),(1,.43,.17),(.25,.68,1),(1,.62,.28),(.63,.82,1)][i%5]


from mathutils import Euler
import numpy as np
cam.data.type='PERSP';cam.data.lens=56;cam.data.sensor_fit='HORIZONTAL'
verts={}
for o in list(original)+list(guns.values()):
 if o.type=='MESH' and not o.hide_render and o.name!='Stage' and o.visible_get():
  pts=np.empty(len(o.data.vertices)*3,dtype='f');o.data.vertices.foreach_get('co',pts)
  verts[o]=pts.reshape(-1,3)[::max(1,len(pts)//240)]
def world(o):
 mat=np.array(o.matrix_world);return verts[o]@mat[:3,:3].T+mat[:3,3]
def setup(i):
 name,h,t,head,l,r,ll,rr,d,z,gun=shots[i]
 for p in bones:p.rotation_euler=(0,0,0)
 bones['Hips'].location=(0,0,0)
 rot('Hips',*h)
 for n in ['Spine','Chest','UpperChest']:rot(n,*[v/3 for v in t])
 rot('Head',*head)
 arm(1,*l);arm(-1,*r);leg(1,*ll);leg(-1,*rr)
 for key,o in guns.items():o.hide_render=key!=gun
 for o in hook.children_recursive:o.hide_render=gun=='line'
 line.hide_render=gun!='line'
 update()
 lighting(i,d)
 if not z:
  for _ in range(5):
   def bottom(t):return min(world(o)[:,2].min() for o in verts if ('sole' in o.name.lower() or 'Heel brake' in o.name) and o.parent.name.endswith(t))
   bones['Hips'].rotation_euler.y+=(bottom('.L')-bottom('.R'))/(ob['Ankle.L'].matrix_world.translation.x-ob['Ankle.R'].matrix_world.translation.x)
   for side in ['.L','.R']:
    ax,ay,_=ob['Ankle'+side].matrix_world.to_euler()
    for n,j,r,lim in [('Ankle',0,ax,20),('AnkleBank',1,ay,15)]:
     p=bones[n+side];p.rotation_euler[j]=min(m.radians(lim),max(-m.radians(lim),p.rotation_euler[j]-r))
   update()
  print('feet',bottom('.L'),bottom('.R'))
 if gun in guns:
  M=ob['Wrist.R'].matrix_world.to_3x3()
  target=Matrix.Rotation(m.radians(12 if i==5 else 0),3,'X')@Matrix.Rotation(-m.pi/2,3,'X')
  bones['Wrist.R'].rotation_euler=(M.inverted()@target).to_euler()
  print('adjust',tuple(round(m.degrees(x)) for x in bones['Wrist.R'].rotation_euler))
  update()
 low=min(world(o)[:,2].min() for o in verts if 'sole' in o.name.lower() or 'Heel brake' in o.name)
 bones['Hips'].location.z=z-low;update()
 pts=np.concatenate([world(o) for o in verts if not o.hide_render])
 print(name,pts.min(0).round(2),pts.max(0).round(2))
 return pts,d
def frame(pts,d):
 q=V(d).__neg__().to_track_quat('-Z','Y')
 cam.rotation_euler=q.to_euler()
 p=pts@np.array(q.to_matrix());center=(p.min(0)+p.max(0))/2
 ratio=sc.render.resolution_y/sc.render.resolution_x
 for _ in range(4):
  uv=p[:,:2]-center[:2]
  dist=(np.max(abs(uv)/[1,ratio],axis=1)*2.32*cam.data.lens/36+p[:,2]).max()
  proj=uv/(dist-p[:,2:3]);center[:2]+=(proj.max(0)+proj.min(0))*.5*(dist-center[2])
 cam.location=q@V((*center[:2],dist))
def render(name):
 sc.render.filepath=str(folder/(name+'.png'));b.ops.render.render(write_still=True)

sc.cycles.samples=32;sc.cycles.use_denoising=True
import sys
only=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for i,shot in enumerate(shots):
 sc.render.resolution_x,sc.render.resolution_y=[(1728,1944),(1600,2000),(1600,2080),(1824,1920),(2160,1620),(2000,1800),(1800,2000),(1620,2160),(1600,2000),(1800,2000)][i]
 if only and shot[0] not in only:continue
 cam.data.shift_y=0;cam.data.lens=56
 pts,d=setup(i);frame(pts,d)
 if i in (2,7):cam.data.shift_y=.064;cam.data.lens=50
 render(f'{i+1:02d}_{shot[0]}')
