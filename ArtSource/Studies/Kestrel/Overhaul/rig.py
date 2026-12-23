"""Pose controls for the mechanical assembly. Run after setting the display pose."""
import bpy
from mathutils import Vector, Matrix
from math import sin, cos, tau, radians, degrees

def install_limits(rig):
    # Angles are relative to the saved stance. Keep the measured ranges
    # on the selected bone so the Item sidebar works without an add-on.
    for side in ('.L', '.R'):
        lift, spread = ((-90, 0), (-40, 0)) if side == '.L' else ((0, 90), (0, 40))
        bend = degrees(.29 if side == '.L' else .09)
        for name, axis, (lo, hi) in [
            ('ShoulderLift', 'Y', lift), ('Elbow', 'X', (bend-78, bend+29)),
            ('Hip', 'X', (-90, 40)), ('HipSpread', 'Y', spread),
            ('ThighRoll', 'Z', (-15, 15)), ('Knee', 'X', (0, 90)),
            ('AnkleBank', 'Y', (-15, 15)), ('Ankle', 'X', (-20, 20)), ('ForearmRoll','Z',(-80,80)),
            ('Forefoot','X',(-35,0)), ('IndexSpread','X',(-12,2)),
            ('MiddleSpread','X',(-4,3)), ('RingSpread','X',(-3,6)),
            ('LittleSpread','X',(-2,14))]:
            bone = rig.pose.bones[name+side]
            limit(rig,bone,axis,lo,hi)
    for name in ('Spine','Chest','UpperChest'):
        for axis,lo,hi in [('X',-10,15),('Y',-25/3,25/3),('Z',-15,15)]:
            limit(rig,rig.pose.bones[name],axis,lo,hi)
    install_travel_stops(rig)


def install_travel_stops(rig):
    """Complete the original rig's limits after the stance has been set."""
    bones = rig.pose.bones
    for axis, low, high in [('X', -29, 17), ('Y', -15, 15), ('Z', -65, 65)]:
        limit(rig, bones['Head'], axis, low, high)
    for side, sign in [('.L', 1), ('.R', -1)]:
        for axis, angle in [('X', 30), ('Y', 40), ('Z', 15)]:
            limit(rig, bones['Wrist'+side], axis, -angle, angle)
        limit(rig, bones['BicepRoll'+side], 'Z', -80, 80)
        limit(rig, bones['Ankle collar'+side], 'Z', -20, 20)

        # The display stance offsets shoulder swing by about five degrees.
        low = -160 - 5*sign
        swing = limit(rig, bones['Shoulder'+side], 'X', low, 55-5*sign)
        clearance_driver(rig, swing, 'min_x',
                         [('lift', 'ShoulderLift'+side, 'Y')],
                         f'{radians(low)} + 0.8*max(0, {-sign}*lift - {radians(25)})')
        pitch = next(c for c in bones['Ankle'+side].constraints
                     if c.type == 'LIMIT_ROTATION' and c.use_limit_x)
        # Reduce positive pitch as the heel cylinder approaches the shin.
        clearance_driver(rig, pitch, 'max_x',
                         [('turn', 'Ankle collar'+side, 'Z'), ('bank', 'AnkleBank'+side, 'Y')],
                         f'{radians(20)} - max(0, {sign}*(0.55*turn - 0.35*bank) - {radians(7)})')

        # Straight hand offsets and measured clearances at each link.
        for j, (digit, curls) in enumerate([
                ('Index', (68, 65, 64)), ('Middle', (62, 63, 64)),
                ('Ring', (61, 61, 64)), ('Little', (52, 58, 63))]):
            straight = (-9-5*j, -34-2*j, -33)
            for link, (lo, hi) in enumerate(zip(straight, curls), 1):
                bone = bones[f'{digit}.{link}{side}']
                limit(rig, bone, 'Y', *sorted((sign*lo, sign*hi)))


def clearance_driver(rig, constraint, prop, inputs, expression):
    driver = constraint.driver_add(prop).driver
    driver.type = 'SCRIPTED'
    for name, bone, axis in inputs:
        variable = driver.variables.new()
        variable.name = name
        variable.type = 'TRANSFORMS'
        target = variable.targets[0]
        target.id = rig
        target.bone_target = bone
        target.transform_space = 'LOCAL_SPACE'
        target.transform_type = 'ROT_'+axis
        target.rotation_mode = 'XYZ'
    driver.expression = expression

def limit(rig,bone,axis,lo,hi):
    label = f'Limit {axis} {lo:.1f} to {hi:.1f}°'.replace('.0','')
    bone[label] = True
    bone.id_properties_ui(label).update(description='Uncheck to explore beyond the tested pose range')
    stop = bone.constraints.new('LIMIT_ROTATION')
    stop.name = label
    stop.owner_space = 'LOCAL'
    stop.use_transform_limit = True
    setattr(stop, 'use_limit_'+axis.lower(), True)
    setattr(stop, 'min_'+axis.lower(), radians(lo))
    setattr(stop, 'max_'+axis.lower(), radians(hi))
    driver = stop.driver_add('influence').driver
    driver.type = 'AVERAGE'
    toggle = driver.variables.new()
    toggle.type = 'SINGLE_PROP'
    toggle.targets[0].id = rig
    toggle.targets[0].data_path = bone.path_from_id()+f'["{label}"]'
    return stop

def install_rig(folder):
    scene = bpy.context.scene
    layer = bpy.context.view_layer
    layer.update()
    data = bpy.data.armatures.new("Kestrel controls")
    rig = bpy.data.objects.new("Kestrel Rig", data)
    scene.collection.objects.link(rig)
    rig.show_in_front = True
    data.display_type = 'STICK'
    groups = {n: data.collections.new(n) for n in ('Body','Arms','Legs','Fingers')}
    controls = []
    def add(name, group, axis, size, source=None):
        obj = bpy.data.objects[source or name]
        controls.append((name, obj, group, axis, size, obj.matrix_world.copy()))
    add('Hips','Body','XYZ',.102,'ROOT • Kestrel 07')
    add('Spine','Body','XYZ',.074)
    add('Chest','Body','XYZ',.083)
    add('UpperChest','Body','XYZ',.093)
    add('Head','Body','XYZ',.082)
    for side in ('.L','.R'):
        for n,a,r in [('ShoulderLift','Y',.037), ('Shoulder','X',.046),
                      ('BicepRoll','Z',.056), ('Elbow','X',.042), ('ForearmRoll','Z',.054), ('Wrist','XYZ',.042)]:
            add(n+side,'Arms',a,r)
        for n,a,r in [('Hip','X',.042), ('HipSpread','Y',.065), ('ThighRoll','Z',.057),
                      ('Knee','X',.044), ('Ankle collar','Z',.084), ('AnkleBank','Y',.057),
                      ('Ankle','X',.031), ('Forefoot','X',.025)]:
            add(n+side,'Legs',a,r)
        add('Opposition'+side,'Fingers','X',.011)
        for digit in ('Thumb','Index','Middle','Ring','Little'):
            if digit!='Thumb':
                add(digit+'Spread'+side,'Fingers','X',.009)
            for i in range(1,4):
                add(f'{digit}.{i}'+side,'Fingers','Y',.008)
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    parents = {}
    for name,obj,group,axis,size,rest in controls:
        bone = data.edit_bones.new(name)
        bone.head = rest.translation
        bone.tail = rest @ Vector((0,size,0))
        bone.align_roll(rest.to_3x3().col[2])
        parent = obj.parent
        while parent and parent not in parents:
            parent = parent.parent
        if parent:
            bone.parent = parents[parent]
        bone.use_deform = False
        parents[obj] = bone
    bpy.ops.object.mode_set(mode='POSE')
    # Wire controls remain legible from the front and the side. Empty
    # helpers stay in the original hierarchy for the slider constraints.
    shapes = {}
    for axis in ('X','Y','Z','XYZ'):
        vertices,edges = [],[]
        def loop(points):
            start = len(vertices)
            vertices.extend(points)
            edges.extend((start+i,start+(i+1)%len(points)) for i in range(len(points)))
        if axis in ('Z','XYZ'):
            loop([(cos(i*tau/48),sin(i*tau/48),0) for i in range(48)])
        for sideview in (False,True):
            points = []
            count = 4 if axis=='Y' else 48
            for i in range(count):
                u,v = cos(i*tau/count), sin(i*tau/count)
                if axis=='Z':
                    v *= .2
                points.append((0,u,v) if sideview else (u,0,v))
            loop(points)
        mesh = bpy.data.meshes.new('Widget '+axis)
        mesh.from_pydata(vertices,edges,[])
        shapes[axis] = bpy.data.objects.new('Control '+axis,mesh)
    colors = {'X':(.98,.32,.07),'Y':(.08,.92,.62),'Z':(.62,.32,1),'XYZ':(.14,.68,1)}
    links = []
    for name,obj,group,axis,size,rest in controls:
        p = rig.pose.bones[name]
        for col in list(p.bone.collections):
            col.unassign(p.bone)
        groups[group].assign(p.bone)
        p.rotation_mode = 'XYZ'
        p.lock_rotation = tuple(a not in axis for a in 'XYZ')
        p.lock_scale = (True,)*3
        p.lock_location = (name!='Hips',)*3
        p.custom_shape = shapes[axis]
        p.custom_shape_wire_width = 2.5
        p.bone.color.palette = 'CUSTOM'
        c = p.bone.color.custom
        c.normal,c.select,c.active = colors[axis],(1,.8,.13),(1,1,1)
        p.select = False
        link = obj.constraints.new('COPY_TRANSFORMS')
        link.name = 'Rigid pose'
        link.target = rig
        link.subtarget = name
        link.target_space = link.owner_space = 'WORLD'
        links.append(link)
    install_limits(rig)
    groups['Fingers'].is_visible = True
    data.bones.active = data.bones['Spine']
    rig.pose.bones['Spine'].select = True
    scene.tool_settings.use_keyframe_insert_auto = False
    for area in bpy.context.screen.areas:
        if area.type!='VIEW_3D':
            continue
        sp = area.spaces.active
        sp.overlay.show_overlays = False
        sp.overlay.show_extras = False
        sp.overlay.show_relationship_lines = False
        sp.overlay.show_floor = False
        sp.overlay.show_cursor = False
        sp.region_3d.view_rotation = Matrix.Rotation(radians(90),3,'X').to_quaternion()
        sp.region_3d.view_perspective = 'ORTHO'
        sp.region_3d.view_location = (0,0,.91)
        sp.region_3d.view_distance = 3.2
        sp.shading.color_type = 'MATERIAL'
        sp.shading.type = 'MATERIAL'
        sp.show_region_ui = True
    layer.update()
    for name,obj,group,axis,size,rest in controls:
        assert max(abs(x-y) for a,b in zip(obj.matrix_world,rest) for x,y in zip(a,b)) < .00001, name
    bpy.data.texts.load(str(folder/'Posing.md'),internal=True)
    return links
