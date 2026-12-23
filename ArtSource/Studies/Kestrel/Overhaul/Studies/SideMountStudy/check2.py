import bpy as b,bmesh,math as m,sys
from mathutils import Vector as V,Matrix
from math import sin,cos,pi
from pathlib import Path
folder=Path(__file__).resolve().parent
source=folder.parents[1]/'Kestrel.blend'
labels=['01_Billet','02_Threaded','03_Trunnion']
update=lambda:b.context.view_layer.update()
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
from itertools import product

def pose(x,y,z):
 for n in ['Spine','Chest','UpperChest']:rig.pose.bones[n].rotation_euler=[m.radians(a/3) for a in (x,y,z)]
 b.context.view_layer.update()
def direction(t):
 a=ob['Rib anchor.'+t].matrix_world
 return (a.inverted()@ob['Waist anchor.'+t].matrix_world.translation).normalized()
poses=list(product([-30,-15,0,15,30,45],[-25,-12.5,0,12.5,25],[-45,-22.5,0,22.5,45]))


for label in ['04_Inverted','05_RodEnd','06_Recessed']:
 b.ops.wm.open_mainfile(filepath=str(folder/(label+'.blend')))
 ob=b.data.objects;rig=ob['Kestrel Rig']
 peak=0;offset=0
 for p in poses:
  pose(*p)
  for t in 'RL':
   a=ob['Rib anchor.'+t].matrix_world;obj=ob.get('Piston head.'+t)
   if obj:
    head=a.inverted()@obj.matrix_world
    peak=max(peak,m.degrees(direction(t).angle(head.to_3x3()@(-Z))))
    offset=max(offset,head.translation.length)
 print(label,peak,offset,flush=True)

