"""Two authored DIH deck meshes, shared across the exported Homage pad positions."""
from pathlib import Path
from math import cos, sin, tau
import bpy as b
from mathutils import Vector

base = Path(__file__).resolve().parent
b.ops.wm.open_mainfile(filepath=str(base/'HomageCollision.blend'))
b.context.preferences.filepaths.save_version = 0
layout = b.context.scene
layout.name = 'Homage | Pad placement'


def finish(name, rgb, metallic=0, glow=0):
    mat = b.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*rgb,1)
    p = mat.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*rgb,1)
    p.inputs['Metallic'].default_value = metallic
    p.inputs['Roughness'].default_value = .41
    if glow:
        p.inputs['Emission Color'].default_value = (*rgb,1)
        p.inputs['Emission Strength'].default_value = glow
    return mat


steel = finish('Phosphate steel',(.075,.101,.124),.68)
ceramic = finish('Warm enamel',(.66,.61,.49),.32)
rubber = finish('Grip',(.013,.02,.027))
alloy = finish('Machined rim',(.34,.395,.42),.83)


def deck(mega):
    tag = 'MegaPad' if mega else 'JumpPad'
    radius = 3 if mega else 1.5
    accent = (.46,.048,1) if mega else (.019,.86,.129)
    materials = [steel,ceramic,rubber,alloy,finish(tag+' | paint',accent,.22),
                 finish(tag+' | light',accent,0,2.5)]
    verts, faces, indices = [], [], []

    def face(ids, material):
        faces.append(tuple(ids))
        indices.append(material)

    def surface(points, material):
        k = len(verts)
        verts.extend(points)
        face(range(k,len(verts)), material)

    # Z=0 is always the gameplay contact plane. Build downwards from it.
    def arc(lo,hi,r1,r2,z1,z2,mat,n):
        k = len(verts)
        for i in range(n+1):
            a = lo+(hi-lo)*i/n
            for r,z in ((r1,z1),(r2,z2)):
                verts.append((radius*r*cos(a),radius*r*sin(a),z))
            if i:
                face((k,k+1,k+3,k+2),mat)
                k += 2

    def band(r1,r2,z1,z2,mat,n=80):
        arc(0,tau,r1,r2,z1,z2,mat,n)

    band(1,1,-.009,-.08267,0,20)
    band(.965,1,-.006,-.009,3,20)
    band(.12,.965,-.035,-.035,2,20)
    band(.965,.965,-.035,-.006,0,20)
    surface([(.126*radius*cos(i*tau/80),.126*radius*sin(i*tau/80),-.035) for i in range(80)],2)
    surface([(radius*cos(i*tau/20),radius*sin(i*tau/20),-.08267) for i in reversed(range(20))],2)
    band(.784,.812,-.008,-.008,5)
    band(.752,.782,-.016,-.009,3)
    band(.49,.505,-.011,-.011,3)
    if mega:
        band(.524,.558,-.009,-.009,5)
    for i in range(20):
        a = i*tau/20
        step = tau/20
        latch = i % (5 if mega else 4) == 0
        arc(a+.009,a+step-.009,.822,.947,-.004,-.004,1 if latch else 0,4)
        arc(a+.014,a+step-.014,.822,.822,-.02,-.004,3,4)
        if latch:
            for offset in (-.045,.045):
                t = a+step/2+offset
                surface([(radius*(.887*cos(t)+.013*cos(j*tau/6)),
                          radius*(.887*sin(t)+.013*sin(j*tau/6)),0) for j in range(6)],2)
        else:
            for k in range(4):
                t = a+.036+k*.064
                arc(t,t+.027,.85,.919,-.002,-.002,3 if k<3 else 4,1)
        arc(a+.005,a+step-.005,.568 if mega else .518,.74,-.008,-.006,4,4)
        arc(a+.023,a+step-.023,.694,.724,-.005,-.005,5,4)
    # Recessed tread and a single or double launch emblem.
    surface([(.477*radius*cos(i*tau/80),.477*radius*sin(i*tau/80),-.012) for i in range(80)],0)
    for i in range(32):
        a = i*tau/32
        arc(a,a+.14,.383,.466,-.009,-.009,2,3)
    for y in ((-.105,.105) if mega else (0,)):
        for half in (-1,1):
            pts = [(0,y+.129),(.266*half,y-.019),(.266*half,y-.133),(0,y+.015)]
            if half>0:
                pts.reverse()
            surface([(radius*x,radius*v,0) for x,v in pts],5)
    mesh = b.data.meshes.new('DIH | '+tag)
    mesh.from_pydata(verts,[],faces)
    for mat in materials:
        mesh.materials.append(mat)
    for poly,index in zip(mesh.polygons,indices):
        poly.material_index = index
    mesh.update()
    assert not mesh.validate()
    return mesh


decks = {key:deck(key=='MegaPad') for key in ('JumpPad','MegaPad')}
counts = dict.fromkeys(decks,0)
for obj in list(layout.objects):
    tag = obj.get('tag')
    if tag not in decks:
        continue
    # Preserve the source collider as a hidden guide and use the same pivot in XY.
    guide = obj.data.vertices
    top = max(v.co.z for v in guide)
    pad = b.data.objects.new(tag+' | '+obj.parent.name,decks[tag])
    obj.users_collection[0].objects.link(pad)
    pad.parent = obj.parent
    pad.location.z = top
    pad.color = obj.color
    pad['source_id'] = obj.parent['unity_id']
    obj.hide_viewport = obj.hide_render = True
    counts[tag] += 1
    assert abs(max(v.co.x for v in guide)-max(v.co.x for v in pad.data.vertices)) < .001
    assert abs(min(v.co.z for v in guide)-(top-.08267)) < .001
assert counts == {'JumpPad':13,'MegaPad':5}
print(counts)

studio = b.data.scenes.new('DIH | Launch decks')
b.context.window.scene = studio
studio.world = b.data.worlds.new('Studio')
studio.world.color = (.19,.22,.28)


def place(name,data,p):
    obj = b.data.objects.new(name,data)
    studio.collection.objects.link(obj)
    obj.location = p
    return obj


place('Normal | 3 m',decks['JumpPad'],(-3,-.45,0))
place('Mega | 6 m',decks['MegaPad'],(1.92,.28,0))
floor = b.data.meshes.new('Floor')
floor.from_pydata([(-20,-20,0),(20,-20,0),(20,20,0),(-20,20,0)],[],[(0,1,2,3)])
floor.materials.append(finish('Graphite',(.055,.058,.066)))
place('Studio floor',floor,(0,0,-.084))
for x,y,z,power,size in [(-3,3,6,1000,5),(3,-4,4,550,3)]:
    light = b.data.lights.new('Softbox','AREA')
    light.energy = power
    light.size = size
    place('Softbox',light,(x,y,z))
cam = place('Overview',b.data.cameras.new('Overview'),(0,-10,9))
cam.rotation_euler = (Vector((.2,.23,0))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type = 'ORTHO'
cam.data.ortho_scale = 10.7
studio.camera = cam
studio.render.engine = 'CYCLES'
studio.cycles.samples = 12
studio.cycles.use_denoising = True
studio.render.resolution_x = 1440
studio.render.resolution_y = 800
studio.render.resolution_percentage = 100
studio.render.filepath = str(base/'LaunchDecks.png')
for area in b.context.screen.areas:
    if area.type == 'VIEW_3D':
        view = area.spaces.active
        view.region_3d.view_perspective = 'CAMERA'
        view.overlay.show_overlays = False
        view.shading.color_type = 'MATERIAL'
b.ops.wm.save_as_mainfile(filepath=str(base/'LaunchDecks.blend'),compress=True)
b.ops.render.render(write_still=True)
