"""Run in Blender with the neutral Overhaul/Kestrel.blend open. Saves only the release study."""
from pathlib import Path
import bpy as b,math as m
from mathutils import Vector as V,Matrix
assert Path(b.data.filepath).resolve()==Path(__file__).resolve().parents[1]/'Kestrel.blend'
sc=b.context.scene
ob=b.data.objects
rig=ob['Kestrel Rig']
bones=rig.pose.bones
sc.frame_start=1
sc.frame_end=96
sc.render.fps=24
act=b.data.actions.new('Kestrel | Coil and release')
assert rig.animation_data_create().action is None
rig.animation_data.action=act
def key(n,i,vals,frames=(1,19,31,42,52,68,96)):
 p=bones[n]
 assert not p.lock_rotation[i]
 for t,v in zip(frames,vals):
  p.rotation_euler[i]=m.radians(v)
  p.keyframe_insert('rotation_euler',index=i,frame=t,group=n)
key('Hips',0,[-31,-40,-40,-14,-2,4,3])
for j,n in enumerate(['Spine','Chest','UpperChest']):
 key(n,0,[12,15,15,6+j*2,-9+j,-8,-7],(1,19,31,41+j,54+j,70,96))
key('Head',0,[14,21,21,11,-29,-24,-26],(1,19,34,46,59,74,96))
key('Head',2,[-7]*7)
for side,s in [('L',1),('R',-1)]:
 def k(n,i,vals,scale=1,frames=(1,19,31,42,52,68,96)):
  key(n+'.'+side,i,[v*scale for v in vals],frames)
 k('Hip',0,[-78,-90,-90,-48,2,0,0])
 k('Knee',0,[82,90,90,66,5,0,0])
 k('HipSpread',1,[2,0,0,7,15,13,13],-s)
 k('ThighRoll',2,[2,0,0,3,7,6,6],s)
 k('Ankle',0,[-6,-12,-12,2,19,14,16])
 k('Forefoot',0,[-9,-14,-14,-7,0,0,0])
 k('ShoulderLift',1,[18,16,16,34,61,53,55],-s)
 k('Shoulder',0,[v-s*5.44 for v in [-56,-68,-68,-31,8,4,5]])
 k('BicepRoll',2,[-5,4,4,-11,-4,-1,-2],-s)
 c=bones['Elbow.'+side].constraints[0]
 lo=m.degrees(c.min_x);hi=m.degrees(c.max_x)
 k('Elbow',0,[lo+8,lo,lo,lo+26,hi,hi,hi],1,(1,19,34,44,56,70,96))
 k('ForearmRoll',2,[24,31,31,34,58,48,52],s)
 k('Wrist',1,[3,6,6,0,-9,-4,-6],s)
 for j,(n,v,end) in enumerate(zip(['Opposition','Thumb.1','Thumb.2','Thumb.3'],[56,17,0,38],[-10,1,-15,-12])):
  k(n,min(j,1),[v*.85,v,v,(29 if j==1 else v*.67),end,end+3,end],1 if j==0 else -s,(1,19,31,39,52,69,96))
 for j,(digit,row) in enumerate(zip(['Index','Middle','Ring','Little'],[[68,64,42],[62,62,43],[60,61,42],[52,58,38]])):
  spread=[-11,-3,5,13][j]
  k(digit+'Spread',0,[0,0,0,0,spread,.83*spread,spread])
  for i,(a,e) in enumerate(zip(row,[-9-j*5,-34-j*2,-33])):
   k(digit+'.'+str(i+1),1,[.85*a,a,a,.54*a,e,e+5,e],s,(1,19,33+j,43+j,55+j,72,96))
for t,y,z in [(1,.18,-.18),(19,.24,-.245),(31,.24,-.245),(44,.10,-.09),(58,0,.145),(76,0,.08),(96,0,.10)]:
 bones['Hips'].location=(0,y,z)
 bones['Hips'].keyframe_insert('location',frame=t,group='Hips')
for fc in act.layers[0].strips[0].channelbags[0].fcurves:
 for pt in fc.keyframe_points:
  pt.interpolation='BEZIER'
  pt.handle_left_type=pt.handle_right_type='AUTO_CLAMPED'
 fc.update()
ob['Stage'].hide_render=True
sc.frame_set(19)
cam=sc.camera
cam.data.type='ORTHO'
for t,span,h,y,angle in [(1,1.66,1.01,-.03,36),(27,1.55,1.01,-.03,29),(46,2.38,.95,0,17),(59,2.48,1.04,0,12),(96,2.48,1,0,-10)]:
 center=V((0,y,h))
 a=m.radians(angle)
 d=V((5*m.sin(a),-5*m.cos(a),.86 if t<30 else .08))
 cam.location=center+d
 cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=span
 cam.data.keyframe_insert('ortho_scale',frame=t)
 cam.keyframe_insert('location',frame=t)
 cam.keyframe_insert('rotation_euler',frame=t)
sc.render.resolution_x=sc.render.resolution_y=960
sc.render.resolution_percentage=100
sc.render.filepath='//Preview/'
for t,label in [(1,'Gather'),(19,'Full tuck'),(31,'Push'),(43,'Unfold'),(56,'Arms straight'),(59,'Release'),(76,'Settle'),(96,'Reach')]:
 sc.timeline_markers.new(label,frame=t)
sc.frame_set(19)
for a in b.context.screen.areas:
 if a.type=='VIEW_3D':
  sp=a.spaces.active
  sp.region_3d.view_perspective='ORTHO'
  sp.region_3d.view_location=(0,0,1)
  sp.region_3d.view_distance=3.45
  sp.region_3d.view_rotation=(V((-.32,1,-.14))).to_track_quat('-Z','Y')
sc.sync_mode='NONE'
report=['# Kestrel | Coil and release','', '24 fps / 96 frames. Scrub the timeline or use Space. Numpad 0 toggles the animated camera.',
'19–31   Hip flexion, knee bend, spine curl and both elbow bends at their stops.',
'56–59   Straight elbows, open hands and upward gaze. Head and wrist angles are artistic choices.',
'76–96   Suspended stretch. Stage hidden for the airborne pose.',
'','Select a bone in the Outliner. N > Item shows its rotation and limit switches.',
'All stops are enabled. Unbounded axes have no formal rotation stop. Mechanical interference can still occur.',
'The values below are local Euler degrees sampled on whole frames. The hips are the free root.',
'','Control                    Axis      Animated        Rotation stop']
rows={}
for t in range(1,97):
 sc.frame_set(t)
 for p in bones:
  for i,axis in enumerate('xyz'):
   if p.lock_rotation[i]:continue
   lim=next((c for c in p.constraints if c.type=='LIMIT_ROTATION' and getattr(c,'use_limit_'+axis)),None)
   value=p.rotation_euler[i]
   stop='Unbounded'
   if lim:
    low=getattr(lim,'min_'+axis)
    high=getattr(lim,'max_'+axis)
    assert low-1e-5 <= value <=high+1e-5 and lim.influence>.99 and not lim.mute
    stop=f'{m.degrees(low):6.1f} to {m.degrees(high):5.1f}'
   rows.setdefault((p.name,axis.upper(),stop),[]).append(m.degrees(value))
for (n,a,stop),v in rows.items():
 report.append(f'{n:27} {a}   {min(v):6.1f} to {max(v):5.1f}    {stop}')
guide=b.data.texts.new('Release limits.md')
guide.write(chr(10).join(report))
folder=Path(b.data.filepath).parent/'ReleaseStudy'
folder.mkdir(exist_ok=True)
(folder/'Limits.txt').write_text(guide.as_string(),encoding='utf-8')
sc.frame_set(19)
b.ops.wm.save_as_mainfile(filepath=str(folder/'Kestrel.blend'),compress=True)
