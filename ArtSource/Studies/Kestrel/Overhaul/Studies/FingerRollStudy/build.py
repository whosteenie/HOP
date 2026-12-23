"""Run in Blender on the neutral Overhaul/Kestrel.blend. Writes only this study."""
import bpy as b
import math as m
from mathutils import Vector as V, Matrix
from pathlib import Path
import runpy

folder=Path(__file__).resolve().parent
standalone=__name__=='__main__'
if standalone:
    assert Path(b.data.filepath).resolve() in (folder.parents[1]/'Kestrel.blend',folder.parents[1]/'History'/'Checkpoints'/'BeforeFingerRoll'/'Kestrel.blend')
limit=runpy.run_path(str(folder.parents[1]/'rig.py'))['limit']
rig=b.context.object
layer=b.context.view_layer
ob=b.data.objects
assert rig.name=='Kestrel Rig' and b.context.mode=='POSE'
assert not rig.animation_data.action and all(p.matrix_basis==Matrix.Identity(4) for p in rig.pose.bones)
digits=['Index','Middle','Ring','Little']
ranges=[(-8,12),(-4,2),(-2,6),(-3,15)]
bones=rig.pose.bones
assert 'IndexRoll.L' not in bones, 'Use the pre-roll backup to regenerate the study'
active=rig.data.bones.active.name
selected={p.name for p in bones if p.select}
parts=[]
before={}
for side in ('.L','.R'):
    for digit,travel in zip(digits,ranges):
        base=ob[digit+'.1'+side]
        next_joint=ob[digit+'.2'+side]
        root=base.matrix_world.translation
        axis=(next_joint.matrix_world.translation-root).normalized()
        eye=next(w for w in base.children if 'Hinge eye' in w.name)
        moving=[w for w in base.children if w!=eye]
        for w in base.children_recursive:
            before[w]=w.matrix_world.copy()
        link=next(w for w in moving if 'Articulated link' in w.name)
        seat=min((link.matrix_world@v.co-root).dot(axis) for v in link.data.vertices)
        parts.append((digit+'Roll'+side,base,next_joint,axis,eye,moving,seat,travel))

# The roll follows the proximal link's actual centerline, after spread and curl.
b.ops.object.mode_set(mode='EDIT')
ed=rig.data.edit_bones
for name,base,nxt,axis,eye,moving,seat,travel in parts:
    ctrl=ed.new(name)
    ctrl.parent=ed[base.name]
    ctrl.head=base.matrix_world.translation+axis*seat*1.96
    ctrl.tail=ctrl.head+base.matrix_world.to_3x3().col[1]*seat*.93
    ctrl.align_roll(-axis)
    ctrl.use_deform=False
    ed[nxt.name].parent=ctrl
b.ops.object.mode_set(mode='POSE')
layer.update()
for name,base,nxt,axis,eye,moving,seat,travel in parts:
    ctrl=bones[name]
    for group in list(ctrl.bone.collections):
        group.unassign(ctrl.bone)
    rig.data.collections['Fingers'].assign(ctrl.bone)
    ctrl.rotation_mode='XYZ'
    ctrl.lock_rotation=(True,True,False)
    ctrl.lock_location=ctrl.lock_scale=(True,)*3
    ctrl.custom_shape=bones['ForearmRoll.L'].custom_shape
    ctrl.custom_shape_wire_width=2
    ctrl.bone.color.palette='CUSTOM'
    color=ctrl.bone.color.custom
    color.normal,color.select,color.active=(.64,.32,1),(1,.8,.13),(1,1,1)
    lo,hi=travel if name.endswith('.L') else (-travel[1],-travel[0])
    limit(rig,ctrl,'Z',lo,hi)
    collection=eye.users_collection[0]
    pivot=ob.new(name,None)
    collection.objects.link(pivot)
    pivot.empty_display_size=.004
    pivot.parent=base
    pivot.matrix_world=rig.matrix_world@ctrl.matrix
    layer.update()
    assert pivot.matrix_world.to_3x3().col[2].dot(-axis)>.99999
    for w in moving:
        inv=pivot.matrix_world.inverted()@base.matrix_world@w.matrix_parent_inverse
        w.parent=pivot
        w.matrix_parent_inverse=inv
    follow=pivot.constraints.new('COPY_TRANSFORMS')
    follow.name='Rigid pose'
    follow.target=rig
    follow.subtarget=name
    follow.target_space=follow.owner_space='WORLD'

    # Retain the fixed eye and axle. Replace the buried rectangular tang
    # with a black-oxide journal, leaving a narrow reveal under the plate.
    root=base.matrix_world.translation
    for v in eye.data.vertices:
        z=(eye.matrix_world@v.co-root).dot(axis)
        if z>seat:
            v.co+=eye.matrix_world.inverted().to_3x3()@axis*(seat*.89-z)
    eye.data.update()
    mesh=b.data.meshes.new(name+' journal')
    rings=[(.78,.45),(.87,.50),(1.04,.50),(1.12,.45)]
    verts=[]
    faces=[]
    N=32
    for z,r in rings:
        for i in range(N):
            a=i*m.tau/N
            verts.append((seat*r*m.cos(a),seat*r*m.sin(a),seat*(1.96-z)))
    for j in range(len(rings)-1):
        for i in range(N):
            a=j*N+i
            c=j*N+(i+1)%N
            faces.append((a,a+N,c+N,c))
    faces.extend([tuple(range(N)),tuple(reversed(range(3*N,4*N)))])
    mesh.from_pydata(verts,[],faces)
    mesh.materials.append(eye.active_material)
    for f in mesh.polygons:
        f.use_smooth=len(f.vertices)==4
    mesh.update()
    shaft=ob.new(name+' | Journal',mesh)
    collection.objects.link(shaft)
    shaft.parent=pivot
layer.update()
assert all((w.matrix_world.translation-mat.translation).length<.000002 for w,mat in before.items())
def pose(amount):
    for side,s in [('.L',1),('.R',-1)]:
        for d,angle in zip(digits,[-8,-2,5,12]):
            bones[d+'Roll'+side].rotation_euler.z=m.radians(angle*amount*s)
            for i,value in enumerate([32,25,18]):
                bones[d+'.'+str(i+1)+side].rotation_euler.y=m.radians(value*s)
        for d,val in zip(['Opposition','Thumb.1','Thumb.2','Thumb.3'],[28,24,23,18]):
            bones[d+side].rotation_euler[0 if d=='Opposition' else 1]=m.radians(val*(1 if d=='Opposition' else -s))
    layer.update()

# Add a matched pair of static pose assets for A/B comparison.
for amount,label,image in [(0,'Parallel','Parallel'),(1,'Converging','Rolled')]:
    action=b.data.actions.new('Finger roll | '+label)
    rig.animation_data.action=action
    pose(amount)
    for p in bones:
        if p.name.startswith(tuple(digits)+('Thumb.','Opposition.')):
            p.keyframe_insert('rotation_euler',frame=1,group=p.name)
    rig.animation_data.action=None
    action.asset_mark()
    action.use_fake_user=True
    action.asset_data.description='Matched grip on both hands, '+label.lower()+' fingertips'
    preview=folder/(image+'.png')
    if preview.exists():
        with b.context.temp_override(id=action):
            b.ops.ed.lib_id_load_custom_preview(filepath=str(preview))
for p in bones:
    p.rotation_euler=(0,0,0)
    p.select=(p.name=='IndexRoll.L') if standalone else p.name in selected
rig.data.bones.active=rig.data.bones['IndexRoll.L' if standalone else active]
layer.update()
assert all(p.matrix_basis==Matrix.Identity(4) for p in bones)
for area in (b.context.screen.areas if standalone else ()):
    if area.type=='VIEW_3D':
        sp=area.spaces.active
        sp.show_region_ui=True
        sp.shading.type='MATERIAL'
        region=sp.region_3d
        region.view_location=ob['Index.1.L'].matrix_world@V((-.012,.03,-.01))
        region.view_rotation=V((-1,.25,.08)).to_track_quat('-Z','Y')
        region.view_distance=.36
        region.view_perspective='ORTHO'
notes=b.data.texts['Posing.md']
if standalone:
    notes.from_string("""# Finger roll study

Select IndexRoll, MiddleRoll, RingRoll or LittleRoll on either hand.
Use the Item sidebar's Z Rotation field or R Z Z for local roll. Alt R resets.
Toggle overlays with Shift Alt Z to see the purple controls.
The enabled limit property shows each range. The hands mirror one another.
Try Finger roll | Parallel and Finger roll | Converging in the pose library.
They use identical curl angles. Other older assets do not key the new controls.
The stops constrain individual joints. They cannot prevent every collision in a grip.

"""+notes.as_string())
    b.ops.wm.save_as_mainfile(filepath=str(folder/'Kestrel.blend'),compress=True)
else:
    notes.from_string((folder.parents[1]/'Posing.md').read_text(encoding='utf-8-sig'))
