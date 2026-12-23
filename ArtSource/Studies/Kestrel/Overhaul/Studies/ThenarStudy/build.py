"""Finish the main rig in memory, or rebuild the study from BeforeThenarStudy."""
import ast
import bpy as b, bmesh, math as m
from pathlib import Path
from math import sin, cos, pi, radians as rad
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree

folder = Path(__file__).resolve().parent
if __name__=='__main__':
    assert Path(b.data.filepath).resolve() == folder.parents[1]/'History'/'Checkpoints'/'BeforeThenarStudy'/'Kestrel.blend'
sc = b.context.scene
ob = b.data.objects
rig = ob['Kestrel Rig']
layer = b.context.view_layer
T = Matrix.Translation
src = (folder.parents[1]/'build.py').read_text(encoding='utf-8-sig')
# Only import mesh builders. Don't execute the main scene generator.
for node in ast.parse(src).body:
    if isinstance(node, ast.FunctionDef) and node.name in ('obj','finish','mesh','form_part','rod','plate'):
        exec(ast.get_source_segment(src,node))
exec(src[src.index('def knuckle_line'):src.index('# Paired traction pads')])
exec(src[src.index('def join_cheek'):src.index('def palm_fork')])
from sys import path
path.insert(0, str(folder.parents[1]))
from rig import limit

def P(x,y,z):
    return (s*x,y,z)

def palm_casting():
 # Plane equations in mm. The middle knuckle projects the farthest.
 # Leave a full flat seat for the recessed rotary cartridge.
 from mathutils.geometry import points_in_planes
 import bmesh
 # Taper both sides of the thumb corner toward the wrist. The inner
 # face hugs the race, the outer face supports the ceramic back.
 def thumb_edge(slope,reach,flare):
  return (-flare,-1,slope,flare*289.5-reach-slope*775)
 planes=[
  (-1,0,0,289.5), (1,0,-.033,-290.695),
  (0,1,0,75.4), (0,1,-.11,75.4+.11*758),
  (0,sin(rad(18)),cos(rad(18)),25.5-831*cos(rad(18))+94*sin(rad(18))),
  thumb_edge(.09,166.5,.108), thumb_edge(.5,167.4,.13),
  thumb_edge(1.18,175.2,.13)]
 # Keep each hinge on one flat land. The last two share the same return.
 for slope,height in knuckle_lands():
  planes.append((0,slope,-1,height))
 points,_=points_in_planes([V(p) for p in planes],.001,.001)
 bm=bmesh.new()
 for p in points:bm.verts.new(P(*(.001*p)))
 bmesh.ops.convex_hull(bm,input=list(bm.verts))
 bmesh.ops.dissolve_limit(bm,angle_limit=.001,verts=list(bm.verts),edges=list(bm.edges))
 bmesh.ops.bevel(bm,geom=list(bm.edges),offset=.0015,segments=6,profile=.5)
 bm.verts.index_update()
 palm=mesh('Palm chassis',[v.co for v in bm.verts],
           [[v.index for v in f.verts] for f in bm.faces],G)
 bm.free()
 return palm

# Local millimetres. U goes toward the thumb, V toward fingertips and N out
# of the gripping surface. Reflect only the completed mechanism.
U, F, N = (V(a) for a in ((1,0,0),(0,1,0),(0,0,1)))
sweep, rise, tilt = map(rad,(19,24,59))
along = U*cos(sweep)+F*sin(sweep)
cross = F*cos(sweep)-U*sin(sweep)
B = along*cos(rise)+N*sin(rise)
R = N*cos(rise)-along*sin(rise)
curl = R*cos(tilt)+cross*sin(tilt)
hinge = B.cross(curl)
root = N*9.45
joint2 = root+B*46
bend = rad(31)
second = B*cos(bend)+curl*sin(bend)
joint3 = joint2+second*m.hypot(12,26)

def coord(point):
    u,f,h = point
    return V(P(289.5-h,-142-u,775-f))*.001

def direction(d):
    return V((-s*d.z,-d.x,-d.y))

def fix(o):
    bm=bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    return o

def solid(name,verts,faces,material,edge=0):
    return fix(mesh('Thenar | '+name,[coord(v) for v in verts],faces,material,.001*edge))

def cylinder(name,p,axis,start,end,r,ma,edge=.2,n=64):
    return rod('Thenar | '+name,coord(p+axis*start),coord(p+axis*end),r*.001,ma,edge=edge*.001,N=n)

def ring(name,p,axis,profile,ma,n=72):
    a=axis.orthogonal().normalized()
    c=axis.cross(a)
    verts=[]
    faces=[]
    for j,(d,r) in enumerate(profile):
        for i in range(n):
            phi=2*pi*i/n
            verts.append(p+axis*d+(a*cos(phi)+c*sin(phi))*r)
            k=j*n+i
            l=j*n+(i+1)%n
            faces.append((k,l,(l+n)%(len(profile)*n),(k+n)%(len(profile)*n)))
    return solid(name,verts,faces,ma)

def smooth_edges(o,width):
    bevel=o.modifiers.new('Edge radii','BEVEL')
    bevel.width=width*.001
    bevel.segments=4
    bevel.angle_limit=.42
    o.modifiers.new('Face normals','WEIGHTED_NORMAL').keep_sharp=True

def grip_outlines():
    # Clockwise boundaries on the flat casting in (Y,Z) millimetres.
    # Use the same path normals for the milled recess and the rubber lip.
    from mathutils.geometry import interpolate_bezier
    def outline(start,*segments):
        points=[V(start)]
        for seg in segments:
            if len(seg)==2:
                points.append(V(seg))
            else:
                points.extend(interpolate_bezier(points[-1],*map(V,seg),13)[1:])
        points.pop()  # closed
        for i,p in enumerate(points):
            tangent=(p-points[i-1]).normalized()+(points[(i+1)%len(points)]-p).normalized()
            yield p,V((tangent.y,-tangent.x)).normalized()

    wrist=outline((-135.96,796.73),
        ((-138.74,797.5),(-139.52,801.08),(-137.32,802.95)),(-130.6,808.1),
        ((-128.5,809.9),(-126,810),(-123.4,809.15)),(-84.6,796.54),
        ((-81.4,795.5),(-79.9,793.4),(-79.9,790)),(-79.9,773),
        ((-79.9,769),(-82,767),(-86,767)),(-101.5,767),
        ((-107,767),(-107,771.9),(-114.8,771.9)),
        ((-119.3,771.9),(-120.4,773.1),(-120.9,778.8)),
        ((-122,787.1),(-128.3,794.6),(-135.96,796.73)))
    front=outline((-162.6,746.5),
        ((-162.6,750.6),(-160.2,753),(-156,753)),(-142,753),
        ((-132.7,753),(-126.7,757.3),(-122.2,764.8)),
        ((-118,771.8),(-109.7,769.6),(-109.7,762.1)),(-109.7,723.2),
        ((-109.7,719),(-112,717.2),(-116,716.7)),(-126.3,715.45),
        ((-128.7,715.16),(-131,715.3),(-133.1,715.83)),(-151,720.33),
        ((-152.9,720.81),(-154.4,721.5),(-156,722.7)),(-160,725.7),
        ((-162.1,727.28),(-162.6,729.2),(-162.6,732)),(-162.6,746.5))
    outer=outline((-106.7,758.1),
        ((-106.7,762),(-104.7,764),(-100.8,764)),(-86.7,764),
        ((-82.4,764),(-80.4,761.8),(-80.9,757.3)),(-84.1,728.2),
        ((-84.5,724.56),(-86.3,722.6),(-90,721.9)),(-100,720),
        ((-104,719.24),(-106.7,721.3),(-106.7,725.4)),(-106.7,758.1))
    return [list(path) for path in (wrist,front,outer)]

def grip_insert(path,profile,name,material):
    verts=[]
    faces=[]
    n=len(path)
    for row,(depth,inset) in enumerate(profile):
        for i,(p,normal) in enumerate(path):
            y,z=p+normal*inset
            verts.append(V(P(289.5-depth,y,z))*.001)
            if row:
                a=row*n+i
                c=row*n+(i+1)%n
                faces.append((a-n,c-n,c,a))
    faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
    part=fix(mesh(name,verts,faces,material))
    part.data.set_sharp_from_angle(angle=.65)
    return part

def palm_parts():
    global J
    J=None
    cast=palm_casting()
    for i in range(4):
        for sign in (-1,1):
            join_cheek(cast,knuckle_pin(i),V((1,0,0)),sign)
    form_part(cast,cylinder('Bearing pocket',V(),N,-5.9,2,18.55,D,0,96))
    paths=grip_outlines()
    # Cut a small chamfer into the steel at the mouth of each pocket.
    pocket=[(-1.6,0),(-.24,0),(.16,-.4)]
    for path in paths:
        form_part(cast,grip_insert(path,pocket,'Pad pocket',G))
    old.modifiers.clear()
    old.data=cast.data
    old.data.transform(T(cast.location-old.location))
    old.data.update()
    b.data.objects.remove(cast,do_unlink=True)
    smooth_edges(old,.26)
    old.modifiers[-1].weight=12
    for o in list(hand.children):
        if o.name.startswith(('Thumb |','Palm grip')):
            ob.remove(o,do_unlink=True)
    # Buried foot, reveal, radiused shoulder and flat rubber contact face.
    profile=[(-1.7,.12),(-1.05,.12),(-.8,.55),(.32,.55),(.56,.59),
             (.78,.72),(2.12,2.06),(2.26,2.26),(2.33,2.48),(2.34,2.65)]
    J=hand
    for path in paths:
        o=grip_insert(path,profile,'Palm grip',palm_rubber)
        o.matrix_parent_inverse=hand_inv
    J=None
    ring('Dust seal',V(),N,[(-5.97,18.63),(-.24,18.63),(.24,18.42),(.55,18),(.58,17.3),(.4,16.8),(.05,16.48),(-5.97,16.48)],D,96)
    ring('Race',V(),N,[(-5.95,16.5),(.08,16.5),(.32,16.27),(.32,15.9),(.08,15.72),(-5.95,15.72)],H,96)
    cylinder('Bearing bed',V(),N,-6,-3.8,16,D)

def carriage():
    face=cylinder('Swivel',V(),N,-3.74,.38,15.46,G,0,96)
    for side in (-1,1):
        outline=[(-7.6,-10.0),(-6.55,0)]
        outline+=[(-6.55*cos(i*pi/24),6.55*sin(i*pi/24)) for i in range(1,25)]
        outline.append((7.6,-10.0))
        ear=plate('Cheek',G,[coord(root+along*x+N*y+cross*side*8.6) for x,y in outline],direction(cross)*side*.0043,0)
        form_part(face,ear,'UNION')
    form_part(face,cylinder('Pin bore',root,cross,-16,16,2.72,D,0,48))
    smooth_edges(face,.38)
    cylinder('Spindle',root,cross,-13,13,2.62,H)
    for side in (-1,1):
        ax=cross*side
        cylinder('Axial washer',root,ax,8.23,8.55,5.9,H,.08)
        cylinder('Lock seat',root,ax,12.82,13.24,4.65,D,.12)
        cylinder('Satin steel',root,ax,13.14,13.86,4.02,H,.20)
        cylinder('Socket',root,ax,13.76,14.04,2.5,oxide,.10,6)

def metacarpal():
    # A hollow journal grows into a twisted, rounded rectangular section.
    eye=cylinder('Saddle',root,cross,-8.12,8.12,6.86,G,0)
    form_part(eye,cylinder('Pin bore',root,cross,-9,9,2.82,D,0))

    # Distance, half width, half thickness, roll, grip offset.
    sections=[(3.2,7.95,5.1,0,0),(6,8.05,6,0,0),(10,8.12,6.7,1,.1),
              (13.8,9.13,7.6,6,.8),(17,11.9,8.3,16,1.6),
              (21,14.0,9.1,29,2.0),(26,14.5,9.5,42,1.9),
              (31,12.9,9.45,51,1.15),(35,10.75,8.55,58,.35),(37,9.65,7.5,59,0)]
    def curve(values):
        # Smooth, interpolating cross sections with end tangents.
        for j in range(len(values)-1):
            for k in range(4):
                t=k/4
                yield tuple(y+.5*t*((z-x)+t*((2*x-5*y+4*z-w)+t*(-x+3*y-3*z+w)))
                            for x,y,z,w in zip(values[max(j-1,0)],values[j],values[j+1],values[min(j+2,len(values)-1)]))
        yield values[-1]
    def station(d,w,h,twist,off,u,v):
        a=rad(twist)
        return root+B*d+(cross*sin(a)+R*cos(a))*(h*v+off)+(cross*cos(a)-R*sin(a))*w*u
    def loft(name,rows,mat,edge):
        n=len(rows[0])
        end=n*(len(rows)-1)
        faces=[tuple(range(n)),tuple(range(end,end+n))]
        for start in range(0,end,n):
            for i in range(n):
                p=start+i
                q=start+(i+1)%n
                faces.append((p,q,q+n,p+n))
        return solid(name,[v for row in rows for v in row],faces,mat,edge)
    def power(t):
        return m.copysign(abs(t)**.56,t)
    shell=loft('Metacarpal',[[station(*st,power(cos(i*pi/24)),power(sin(i*pi/24))) for i in range(48)] for st in curve(sections)],G,0)
    form_part(shell,eye,'UNION')
    smooth_edges(shell,.18)
    # The rubber wraps the inside of the bend. Two inset lips keep
    # the outer ceramic panel clear of the fork and its hinge bolts.
    for sign in (1,-1):
        rows=[]
        for row in curve([(*st,width) for st,width in zip(sections[2:-1],[.39,.77,.85,.86,.86,.8,.52])]):
            st,width=row[:-1],row[-1]
            strip=[]
            for height,span in ((.80,1), (1.047,1),(1.13,.94),(1.16,.86)):
                strip.extend(station(*st,width*span*i/10,sign*(height-.115*(width*span*i/10)**4)) for i in range(-10,11))
            rows.append(strip[:1]+strip[21:22]+strip[42:43]+strip[63:]+[strip[62],strip[41],strip[20]])
        part=loft('Contact pad' if sign==1 else 'Shield',rows,traction if sign==1 else W,0)
        part.data.set_sharp_from_angle(angle=.6)
        if sign==-1:
            part.data.materials.append(D)
            part.data.materials.append(A)
            for face in list(part.data.polygons)[2:]:
                j,i=divmod(face.index-2,len(rows[0]))
                if i in (0,24,25):face.material_index=1
                elif 16<=j<=18:face.material_index=2

def axes(x,y,z):
    return Matrix((x,y,z)).transposed()

def at(point,rot):
    mat=rot.to_4x4()
    mat.translation=coord(point)
    return mat

def plane(f,ax):
    return axes(f,ax,f.cross(ax))

def attach(o,parent,frame):
    o.parent=parent
    o.matrix_parent_inverse=frame.inverted()

def palm_finish():
    # Finer grain on the three inserts. Keep the finger and sole rubber intact.
    rubber=ob['Palm grip'].active_material.copy()
    rubber.name='Traction | Palm inserts'
    rubber.diffuse_color=(.016,.016,.017,1)
    for node in rubber.node_tree.nodes:
        if node.type=='VALTORGB':
            for stop in node.color_ramp.elements:
                stop.color=tuple(x * stop.color[0]/.023 for x in rubber.diffuse_color[:3])+(1,)
        if node.type=='BUMP':
            node.inputs['Strength'].default_value=.36
        if node.type=='TEX_NOISE' and node.inputs['Scale'].default_value>500:
            node.inputs['Scale'].default_value=1250
    return rubber

palm_rubber=palm_finish()

def hands():
    global hand,hand_inv,C,G,D,H,W,A,traction,oxide,J,s,old
    states={}
    for side,s,suffix in [('R',-1,''),('L',1,'.001')]:
        old=ob['Palm chassis'+suffix]
        hand=old.parent
        C=old.users_collection[0]
        hand_inv=old.matrix_parent_inverse.copy()
        opp,base,mid,tip=[ob[name+'.'+side] for name in ['Opposition','Thumb.1','Thumb.2','Thumb.3']]
        W,G,D,_,A,_,_=ob['Dorsal shell'+suffix].data.materials
        traction=next(o for o in hand.children if o.name.startswith('Palm grip')).active_material
        H=next(o for o in hand.children if o.name.startswith('Thumb | Pivot')).active_material
        oxide=next(o for o in base.children if o.name.startswith('Thumb | Hinge eye')).active_material
        span=direction(cross)
        pivot=at(V(),axes(direction(N)*(-s),direction(along),span))
        axis=-span
        saddle=at(root,plane(direction(B),axis))
        axis=direction(hinge)
        knuckle=at(joint2,plane(direction(second),axis))
        end=at(joint3,knuckle.to_3x3())
        frames={opp:pivot,base:saddle,mid:knuckle,tip:end}
        for joint,frame in frames.items():
            states[joint.name]=hand.matrix_world@hand_inv@frame
            joint.matrix_parent_inverse=hand_inv if joint==opp else frames[joint.parent].inverted()
            joint.matrix_basis=frame
        for o in list(opp.children_recursive):
            if o.type!='MESH':continue
            if o.parent==opp or (o.parent==base and not o.name.startswith(('Thumb | Fork','Thumb | Socket axle'))):
                ob.remove(o,do_unlink=True)
                continue
            # Transport the existing two phalanges intact, including their
            # fork hardware, rubber pads, socket heads and fingertip ribs.
            first=o.parent==base
            f=V(P(-19.5,0,-23) if first else P(-12,0,-26)).normalized()
            rot=plane(direction(B if first else second),axis)@plane(f,V((0,1,0))).transposed()
            o.matrix_basis=T(coord(joint2))@rot.to_4x4()@T(-V(P(.251,-.155,.763)))@o.matrix_basis
            o.matrix_parent_inverse=frames[o.parent].inverted()
        for fn,parent,frame in [(palm_parts,hand,hand_inv.inverted()),(carriage,opp,pivot),(metacarpal,base,saddle)]:
            fn()
            for o in list(C.objects):
                if o.name.startswith('Thenar |') and not o.parent:
                    attach(o,parent,frame)
    layer.objects.active=rig
    b.ops.object.mode_set(mode='EDIT')
    for name,frame in states.items():
        bone=rig.data.edit_bones[name]
        bone.matrix=rig.matrix_world.inverted()@frame
    b.ops.object.mode_set(mode='POSE')
    layer.update()
    for name,frame in states.items():
        assert max(abs(x-y) for a,b1 in zip(frame,ob[name].matrix_world) for x,y in zip(a,b1))<.00001,name

b.ops.object.mode_set(mode='OBJECT')
hands()

def coaxial_shell(shell, side, frame):
    # Reuse the window, intake, seals and collar from the main loft.
    # In the roll frame each section is normal to Z, including vent depth.
    env = dict(globals(), J=None, C=shell.users_collection[0])
    names = ['W','D','E','G','H','B','indicator','rubber']
    env.update(zip(names,shell.data.materials))
    section = src[src.index('def gauntlet_collar'):src.index('# A matte rubber finish')]
    section = section.replace('-.304*sin(a)','0').replace('-.34*depth','0')
    env['roll_frame'] = Matrix.Identity(3)
    exec(section,env)
    # The top land stays registered to the roll bearing.
    length = (shell.parent.matrix_world.translation-frame.translation).length
    z = 1.033375-length
    profile = [(z+.0377,side*.303,0,.041,.048),
               (z+.1834,side*.303,0,.051,.055),
               (1.033375,side*.303,0,.048,.048)]
    tmp = env['loft']('Gauntlet',env['W'],profile,.006)
    assert len(tmp.data.vertices)==len(shell.data.vertices)
    fit = shell.matrix_world.inverted() @ frame @ T((-side*.303,0,-z))
    for v,point in zip(shell.data.vertices,tmp.data.vertices):
        v.co = fit @ (point.co+tmp.location)
    shell.data.update()
    ob.remove(tmp,do_unlink=True)
    if side==1:
        # Only reseat the molded side of the winch saddle. The flat rail
        # and its working hardware keep their original positions.
        layer.update()
        saddle=ob['Winch | Fitted saddle']
        local=shell.matrix_world.inverted() @ saddle.matrix_world
        surface=shell.evaluated_get(b.context.evaluated_depsgraph_get())
        n=len(saddle.data.vertices)//6
        for v in saddle.data.vertices[:4*n]:
            p=local@v.co
            p.x=-.18
            hit,where,_,_=surface.ray_cast(p,V((1,0,0)))
            assert hit, v.index
            where.x-=(-.0015,.0012,.002,.002)[v.index//n]
            v.co=local.inverted()@where
        saddle.data.update()

def level_rings(part,frame,count):
    # Keep the actual depth and radius of each fold and its moving weights.
    space=frame.inverted()@part.matrix_world
    inv=space.inverted()
    verts=part.data.vertices
    for i in range(0,len(verts),count):
        row=verts[i:i+count]
        points=[space@v.co for v in row]
        center=sum(points,V())/count
        for v,p in zip(row,points):
            y=m.copysign(m.hypot(p.y-center.y,p.z-center.z),p.y-center.y)
            v.co=inv@V((p.x,y,center.z))
    part.data.update()

def fit_spindle(part,frame):
    # Wrist-local (depth, thickness radius, width radius) in mm. The first
    # ring seats inside the palm, leaving a steel rim at the -25.5 mm face.
    profile=[V(p) for p in [(-26.35,11.2,25),(-22,13.3,25.5),
                            (-18.7,19,26.7),(-14.76,21,27.17)]]
    rows=[]
    for i in range(13):
        t=i/12
        u=1-t
        rows.append(sum((p*k for p,k in zip(profile,(u**3,3*u*u*t,3*u*t*t,t**3))),V()))
    rows.append(V((-11.6,22,27.17)))  # inside the bellows
    local=part.matrix_world.inverted()@frame
    count=96
    verts=[]
    faces=[tuple(reversed(range(count)))]
    for row,(z,rx,ry) in enumerate(rows):
        for i in range(count):
            angle=m.tau*i/count
            verts.append(local@(V((rx*m.cos(angle),ry*m.sin(angle),z))*.001))
            if row:
                a=row*count+i
                b=row*count+(i+1)%count
                faces.append((a-count,b-count,b,a))
    faces.append(tuple(range(len(verts)-count,len(verts))))
    mesh=part.data
    mesh.clear_geometry()
    mesh.from_pydata(verts,[],faces)
    for face in mesh.polygons:
        face.use_smooth=len(face.vertices)==4
    mesh.update()

def align_wrists():
    bindings={}
    sleeves=[]
    for suffix,side,sign in [('', 'R',-1),('.001','L',1)]:
        wrist=ob['Wrist.'+side]
        aft=wrist.matrix_world.copy()
        frame=wrist.parent.matrix_world.copy()
        frame.translation=aft.translation
        coaxial_shell(ob['Gauntlet'+suffix],sign,frame)
        boot=ob['Wrist | Bellows'+suffix]
        sleeves.append((wrist,boot))
        level_rings(boot,frame,96)
        level_rings(ob['Wrist | Ferrule'+suffix],frame,64)
        # Align the metacarpals as one rigid group. The wrist control
        # now shares the roll axis, while its children retain their curl.
        bank=ob['Knuckles.'+side]
        rotation=frame.to_3x3()@bank.matrix_world.to_3x3().inverted()
        delta=T(frame.translation)@rotation.to_4x4()@T(-frame.translation)
        bindings[wrist.name]=frame
        for child in rig.data.bones[wrist.name].children_recursive:
            bindings[child.name]=delta@ob[child.name].matrix_world
        local=frame.inverted()@delta@aft
        for child in wrist.children:
            child.matrix_parent_inverse=local@child.matrix_parent_inverse
        wrist.matrix_basis=(wrist.parent.matrix_world@wrist.matrix_parent_inverse).inverted()@frame
        spindle=ob['Wrist | Palm spindle'+suffix]
        fit_spindle(spindle,delta.inverted()@frame)
        cover=ob['Dorsal shell'+suffix]
        # The old slanted wrist line ran into the upper rim of the plate.
        # Square the return, tapering the correction out above the knuckles.
        fit=frame.inverted()@delta@cover.matrix_world
        def ramp(u):
            t=max(0,min(1,u))
            return t*t*(3-2*t)
        for v in cover.data.vertices:
            p=fit@v.co
            p.z-=.118*p.y*ramp((p.z+.065)/.03)
            p.y+=.005*ramp((-p.y-.012)/.02)*ramp((p.z+.057)/.025)
            # Register the three-bar display with the cuff's status strip.
            point=cover.location+v.co
            u=point.y+.116-.22*(point.z-.783)
            vdist=point.z-.783+(.375/2.18)*u
            weight=ramp((.026-abs(u))/.014)*ramp((.018-abs(vdist))/.010)
            old_y=p.y
            p.y+=(u-p.y)*weight
            p.x+=sign*1.75*((old_y+.006)**2-(p.y+.006)**2)
            p.z+=(vdist-.052-p.z)*weight
            v.co=fit.inverted()@p
        # Keep the steep edges of the dark insert out of the white
        # ceramic's interpolated shading.
        bm=bmesh.new()
        bm.from_mesh(cover.data)
        for edge in bm.edges:
            if {f.material_index for f in edge.link_faces}=={0,3}:
                edge.smooth=False
        bm.to_mesh(cover.data)
        bm.free()
        cover.data.update()
    layer.objects.active=rig
    b.ops.object.mode_set(mode='EDIT')
    for name,mat in bindings.items():
        rig.data.edit_bones[name].matrix=rig.matrix_world.inverted()@mat
    b.ops.object.mode_set(mode='POSE')
    layer.update()
    for wrist,sleeve in sleeves:
        sleeve.modifiers[0].matrix_inverse=wrist.matrix_world.inverted()@sleeve.matrix_world
    layer.update()
    for name,mat in bindings.items():
        assert max(abs(x-y) for a,row in zip(mat,ob[name].matrix_world) for x,y in zip(a,row))<.00001,name

align_wrists()

for side in ['R','L']:
    for name,axis,lo,hi in [('Opposition','X',-12,62),('Thumb.1','Y',-4,60),
                            ('Thumb.2','Y',-20,34),('Thumb.3','Y',-20,46)]:
        if side=='L' and axis=='Y':
            lo,hi=-hi,-lo
        limit(rig,rig.pose.bones[name+'.'+side],axis,lo,hi)
cases={
 'Rest':((0,0,0,0),[[0]*3]*4),
 'Wide':((-9,4,-10,-6),[[0]*3]*4),
 'Grip':((28,24,23,18),[[32,25,18]]*4),
 'Pinch':((19,-4,22,-15),[[35.4,32,14],[13,14,10],[12,16,12],[11,18,14]]),
 'Reach':((47,41,34,39),[[-9-5*i,-34-2*i,-33] for i in range(4)]),
}

# Pose assets use the hand bones only. Don't leave an active action on the rig.
assert not rig.animation_data.action
for name,(angles,rows) in cases.items():
    action=b.data.actions.new('Hands | '+name)
    rig.animation_data.action=action
    for side in ['R','L']:
        def key(bone,i,x):
            joint=rig.pose.bones[bone+'.'+side]
            joint.rotation_euler[i]=rad(-x if side=='L' and i==1 else x)
            joint.keyframe_insert('rotation_euler',index=i,frame=1,group=joint.name)
        for i,bone in enumerate(['Opposition','Thumb.1','Thumb.2','Thumb.3']):
            key(bone,min(i,1),angles[i])
        for digit,row in zip(['Index','Middle','Ring','Little'],rows):
            key(digit+'Spread',0,0)
            for i,x in enumerate(row):
                key(digit+'.'+str(i+1),1,-x)
    rig.animation_data.action=None
    action.asset_mark()
    action.use_fake_user=True
    action.asset_data.description='Kestrel • '+name+' pose for both hands'
    image=folder/({'Rest':'Palm','Wide':'Mount'}.get(name,name)+'.png')
    if image.is_file():
        with b.context.temp_override(id=action):
            b.ops.ed.lib_id_load_custom_preview(filepath=str(image))
for joint in rig.pose.bones:
    if joint.name.startswith(('Thumb.','Opposition.','Index','Middle','Ring','Little')):
        joint.rotation_euler=(0,0,0)
layer.update()
assert all(p.matrix_basis==Matrix.Identity(4) for p in rig.pose.bones)
# A separate pose for inspecting the new centerline without wrist compensation.
extended=b.data.actions.new('Arm | Extended.R')
rig.animation_data.action=extended
right=rig.pose.bones
for bone in [right['ShoulderLift.R'].bone]+right['ShoulderLift.R'].bone.children_recursive:
    ctrl=right[bone.name]
    ctrl.rotation_euler=(0,0,0)
right['Shoulder.R'].rotation_euler.x=rad(-90)
right['Elbow.R'].rotation_euler.x=right['Elbow.R'].constraints[0].max_x
for i,digit in enumerate(['Index','Middle','Ring','Little']):
    for j,value in enumerate([9+5*i,34+2*i,33]):
        right[f'{digit}.{j+1}.R'].rotation_euler.y=rad(value)
for bone in [right['ShoulderLift.R'].bone]+right['ShoulderLift.R'].bone.children_recursive:
    ctrl=right[bone.name]
    ctrl.keyframe_insert('rotation_euler',frame=1,group=ctrl.name)
rig.animation_data.action=None
extended.asset_mark()
extended.use_fake_user=True
extended.asset_data.description='Right arm at full extension with a neutral wrist'
if (folder/'Extended.png').is_file():
    with b.context.temp_override(id=extended):
        b.ops.ed.lib_id_load_custom_preview(filepath=str(folder/'Extended.png'))
for bone in [right['ShoulderLift.R'].bone]+right['ShoulderLift.R'].bone.children_recursive:
    right[bone.name].rotation_euler=(0,0,0)
layer.update()
assert all(p.matrix_basis==Matrix.Identity(4) for p in rig.pose.bones)
if __name__=='__main__':
    notes=b.data.texts['Posing.md']
    notes.from_string((folder.parents[1]/'Posing.md').read_text(encoding='utf-8-sig'))
    b.ops.wm.save_as_mainfile(filepath=str(folder/'Kestrel.blend'),compress=True)
