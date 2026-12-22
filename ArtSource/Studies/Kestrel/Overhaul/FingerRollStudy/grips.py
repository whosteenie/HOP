import bpy as b,math as m
from mathutils import Vector as V,Matrix
ob=b.data.objects
rig=ob['Kestrel Rig']
sc=b.context.scene
from mathutils.bvhtree import BVHTree
from pathlib import Path
folder=Path(b.data.filepath).parent/'PoseTests'
bones=rig.pose.bones
hand=ob['Index.1.L'].matrix_world.copy()
ds=['Thumb','Index','Middle','Ring','Little']
chains=[['Opposition','Thumb.1','Thumb.2','Thumb.3']]+[[d+'Spread',d+'.1',d+'Roll',d+'.2',d+'.3'] for d in ds[1:]]
axes=['XYYY']+['XYZYY']*4
def pose(rows):
 for names,ax,row in zip(chains,axes,rows):
  for name,a,x in zip(names,ax,row):bones[name+'.L'].rotation_euler['XYZ'.index(a)]=m.radians(x)
 b.context.view_layer.update()
tips=[next(w for w in ob[d+'.3.L'].children if 'link' in w.name) for d in ds]
def point(w,i=96):
 return sum([(hand.inverted()@w.matrix_world@v.co)*1000 for v in w.data.vertices[i:i+16]],V())/16
def info():
 dg=b.context.evaluated_depsgraph_get()
 def tree(w):
  a=w.evaluated_get(dg)
  return BVHTree.FromPolygons([hand.inverted()@a.matrix_world@v.co*1000 for v in a.data.vertices],[f.vertices[:] for f in a.data.polygons])
 groups=[[w for w in ob[c[0]+'.L'].children_recursive if w.type=='MESH'] for c in chains]
 groups.append([w for w in ob['Wrist.L'].children if w.type=='MESH' and 'Palm' in w.name])
 trees={w:tree(w) for g in groups for w in g}
 hits=[(a.name,c.name) for i,g in enumerate(groups) for h in groups[i+1:] for a in g for c in h if trees[a].overlap(trees[c])]
 def gap(a,c):
  return min(trees[w].find_nearest(hand.inverted()@v.evaluated_get(dg).matrix_world@p.co*1000)[3] for w,v in [(a,c),(c,a)] for p in v.evaluated_get(dg).data.vertices)
 print('hits',hits[:8])
 print('tips', [tuple(round(y,1) for y in point(w)) for w in tips], [round(gap(tips[0],w),3) for w in tips[1:]])
poses={
 'Index':[[19,4,-22,15],[0,35.4,7.75,32,14],[0,13,0,14,10],[2,12,0,16,12],[5,11,0,18,14]],
 'Little':[[62,4,-34,13.6],[-8,-9,0,-34,-33],[-3,-14,0,-36,-33],[3,-19,0,-38,-33],[11.5,55,15,14.88,-27.93]],
 'Fist':[[36,-8.52,-15,-46],[0,54,-8,45,25],[0,54,-2,45,25],[0,54,5,45,25],[0,54,12,45,25]],
 'Open':[[-12,4,20,20],[-12,-9,0,-34,-33],[-4,-14,0,-36,-33],[6,-19,0,-38,-33],[14,-24,0,-40,-33]]}

cam=sc.camera
w=ob['Wrist.R']
prefs=b.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.refresh_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
sc.cycles.device='GPU'
sc.render.resolution_percentage=100
sc.render.resolution_x=720
sc.render.resolution_y=720
sc.cycles.samples=8
sc.render.use_persistent_data=True
cam.data.type='ORTHO'
cam.data.clip_start=.001



folder.mkdir(exist_ok=True)
sc.render.resolution_x=640
sc.render.resolution_y=704
sc.cycles.samples=12
cam.data.dof.use_dof=False
items=[w for w in ob['Wrist.L'].children_recursive if w.type=='MESH']
for w in ob:
 if w.type=='MESH' and w not in items and w.name not in ['Wrist | Bellows.001','Wrist | Ferrule.001']:w.hide_render=True
def shot(name,d,detail=False):
 z=V(d).normalized()
 x=V((0,0,-1)).cross(z).normalized()
 y=z.cross(x)
 rot=hand.to_3x3()@Matrix((x,y,z)).transposed()
 cam.rotation_euler=rot.to_euler()
 points=[rot.transposed()@(w.matrix_world@v.co-hand.translation) for w in items for v in w.data.vertices]
 low=V([min(p[i] for p in points) for i in range(3)])
 high=V([max(p[i] for p in points) for i in range(3)])
 mid=(low+high)*.5
 mid.y-=.005
 target=hand.translation+rot@mid
 cam.data.ortho_scale=max((high.x-low.x)*1.26,(high.y-low.y)*1.13)
 if detail:
  target=hand@((point(tips[0])+point(tips[4]))*.0005)
  cam.data.ortho_scale=.072
 cam.location=target+rot.col[2]*.36
 sc.render.filepath=str(folder/(name+'.png'))
 b.ops.render.render(write_still=True)
for name,rows in poses.items():
 pose(rows)
 print(name); info()
 if name=='Index':
  shot(name,(-1,-.72,-.25))
  shot('IndexSide',(-.28,-1,-.18))
 if name=='Little':
  shot(name,(-1,.06,-.12))
  shot('LittleDetail',(-.85,.72,-.25),True)
 if name=='Fist':
  shot(name,(-1,.1,.24))
  shot('FistSide',(-.4,-1,.05))
 if name=='Open':shot(name,(-1,-.08,-.1))
