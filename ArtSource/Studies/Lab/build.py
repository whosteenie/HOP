import bpy as b, math as m, random as R, os
from mathutils import Vector as V, Euler, noise
from math import sin,cos,pi
R.seed(18); rand=R.uniform; noise.seed_set(32)
out=os.path.dirname(os.path.abspath(__file__))
b.ops.wm.read_factory_settings(use_empty=True); b.context.preferences.filepaths.save_version=0
sc=b.context.scene
def group(n):
 global C
 C=b.data.collections.new(n);sc.collection.children.link(C)
def mat(n,c,d=None,scale=.4,metal=.05):
 a=b.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1)
 t=a.node_tree;p=t.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=.66;p.inputs['Metallic'].default_value=metal
 if d:
  co=t.nodes.new('ShaderNodeTexCoord');co.location=(-980,150)
  tex=t.nodes.new('ShaderNodeTexNoise');tex.location=(-740,150);tex.inputs['Scale'].default_value=scale;tex.inputs['Detail'].default_value=6
  t.links.new(co.outputs['Object'],tex.inputs[0])
  ramp=t.nodes.new('ShaderNodeValToRGB');ramp.location=(-480,220)
  for e,x,k in zip(ramp.color_ramp.elements,[.31,.69],[c,d]):e.position=x;e.color=(*k,1)
  t.links.new(tex.outputs[0],ramp.inputs[0]);t.links.new(ramp.outputs[0],p.inputs[0])
  bump=t.nodes.new('ShaderNodeBump');bump.location=(-420,-100);bump.inputs['Strength'].default_value=.29;bump.inputs['Distance'].default_value=.09;t.links.new(tex.outputs[0],bump.inputs['Height']);t.links.new(bump.outputs[0],p.inputs['Normal'])
 return a
steel=mat('Titanium',(.052,.083,.115),metal=.6)
def obj(n,d,p,ma,rot=(0,0,0),bev=0):
 o=b.data.objects.new(n,d);C.objects.link(o);o.location=p;o.rotation_euler=rot
 if ma:d.materials.append(ma)
 if bev:
  q=o.modifiers.new('Soft edges','BEVEL');q.width=bev;q.segments=2
 return o
def mesh(n,v,f,p,ma,rot=(0,0,0),bev=0):
 d=b.data.meshes.new(n);d.from_pydata(v,[],f);d.update();return obj(n,d,p,ma,rot,bev)
def box(p,d,ma,ang=0,bev=0,n='Panel'):
 x,y,z=[a*.5 for a in d]
 return mesh(n,[(i*x,j*y,k*z) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)],p,ma,(0,0,ang) if isinstance(ang,(int,float)) else ang,bev)
def cyl(p,r,h,ma,N=32,rot=(0,0,0),r2=None):
 v=[(a*cos(i*2*pi/N),a*sin(i*2*pi/N),z) for a,z in [(r,-h/2),(r2 or r,h/2)] for i in range(N)]
 o=mesh('Drum',v,[tuple(reversed(range(N))),tuple(range(N,2*N))]+[(i,(i+1)%N,N+(i+1)%N,N+i) for i in range(N)],p,ma,rot)
 for i in range(2,N+2):o.data.polygons[i].use_smooth=True
 return o
def pipe(a,c,r,ma=steel):
 a=V(a);c=V(c);return cyl((a+c)/2,r,(c-a).length,ma,12,(c-a).to_track_quat('Z','Y').to_euler())
def label(text,p,size,ma,angle=0):
 d=b.data.curves.new('Stencil','FONT');d.body=text;d.align_x='CENTER';d.align_y='CENTER';d.size=size;d.extrude=.012
 return obj(text,d,p,ma,(pi/2,0,angle))

white=mat('Porcelain',(.87,.91,.96))
floor=mat('Runway',(.55,.63,.71))
red=mat('Signal vermilion',(.86,.012,.021))
glass=mat('Laminated shield',(.045,.47,.73))
t=glass.node_tree;p=t.nodes.get('Principled BSDF');p.inputs['Roughness'].default_value=.13
mix=t.nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=.19
t.links.new(t.nodes.new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[1]);t.links.new(p.outputs[0],mix.inputs[2]);t.links.new(mix.outputs[0],t.nodes.get('Material Output').inputs[0])
def lightmat(n,c,w):
 a=mat(n,c);p=a.node_tree.nodes.get('Principled BSDF');p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=w;return a
ice=lightmat('Cold cathode',(.45,.9,1),3)
def xy(a,r,z=0,x=0,y=0):return (x+r*cos(a),y+r*sin(a),z)
def arc(a,r,w,z,h,d,ma,x=0,y=0):
 N=max(5,int(w*30))
 v=[xy(a+w*(i/N-.5),rr,zz,x,y) for i in range(N+1) for rr,zz in [(r,z),(r+d,z),(r+d,z+h),(r,z+h)]]
 f=[(i+j,i+4+j,i+4+(j+1)%4,i+(j+1)%4) for i in range(0,N*4,4) for j in range(4)]
 return mesh('Sweep',v,f+[(0,1,2,3),(-1+4*N+4,4*N+2,4*N+1,4*N)],(0,0,0),ma)
group('01 | Flight deck')
for z,r,h,ma in [(-4,34,4,steel),(-2,38,1.8,white),(-1,39,.6,red),(-.4,39,.2,steel),(-.15,39,.3,floor)]:cyl((0,0,z),r,h,ma,192)
for r in [6,11,17,26,31,38]:
 arc(0,r,2*pi,.001,.008,.045,steel)
 arc(0,r+.11,2*pi,.001,.009,.23 if r in (6,38) else .06,red)
for i in range(96):
 a=i*pi/48
 box(xy(a,37.4,.012),(.8 if i%4==0 else .34,.09,.01),red,a)
 if i%4==0:
  box(xy(a,22,.001),(32,.027,.005),steel,a)
  box(xy(a,38,-2.25),(4,1.3,2.6),white,a,.1)
  box(xy(a,40,-2.15),(.1,1,1.7),red,a)
group('02 | Resonators')
for k,(x,y,r,h) in enumerate([(0,0,5,24),(7,18,3,15),(-7,-18,3,15)]):
 for z,R0,H,ma in [(0,r,h,white),(0,r+.15,.4,steel),(.4,r+.1,.15,ice),(.55,r+.04,.5,red),(h-4,r+.02,2.4,red),(h-1.6,r+.05,1,steel),(h-1.3,r+.06,.2,ice),(h-.6,r+.18,.65,white),(h,r*.86,.1,red),(h+.1,r*.72,.1,steel),(h+.2,r*.67,.08,white)]:
  cyl((x,y,z+H/2),R0,H,ma,96)
 for i in range(4):
  a=i*pi/2
  arc(a+.64,r, .19,1.05,h-5,.045,red,x,y)
  label('0'+str(k+1),xy(a,r+.07,h-6,x,y),r*.7,red,a+pi/2)
  label('H O P   /   L A B',xy(a,r+.11,h-3,x,y),r*.112,white,a+pi/2)
  for j in range(6):arc(a+.45,r,.085,2+j*.26,.12,.04,steel,x,y)
group('03 | Running surfaces')
for i,A in enumerate([15,135,195,315]):
 a=m.radians(A)
 for t0,w,z,h in ([(a,.73,0,7)] if i%2 else [(a-.245,.24,0,7),(a+.245,.24,0,7),(a,.25,0,1.3),(a,.25,4.5,2.5)]):
  arc(t0,20,w,z,h,1.25,white)
 for z,h,ma in [(0,.32,steel),(5.8,.85,red),(6.7,.14,steel),(7,.06,red)]:
  arc(a,19.98,.73,z,h,1.29,ma)
 for t0 in (a-.35,a+.35):arc(t0,19.95,.03,0,7,.0+1.37,red)
 arc(a+.23,18.5,.19,3,.23,1.5,steel)
for A in [20,95,155,200,275,335]:
 a=m.radians(A)
 for z,h,ma in [(5,10,white),(9,1.3,red),(.3,.6,steel),(10,.14,red)]:
  box(xy(a,34,z),(9,1.5 if ma==white else 1.54,h),ma,a,.045)
 box(xy(a,29.48,5),(.12,1.23,9.6),red,a)
 box(xy(a,29.4,5),(.05,.17,7),ice,a)
group('04 | Spawn glass')
for A,D in [(0,36),(52,36),(126,36),(180,36),(225,36),(303,36),(104,13),(-29,13)]:
 a=m.radians(A);x,y,_=xy(a,D);a+=pi
 for z,h,d,ma in [(0,.32,.4,steel),(.32,.16,.37,red),(.48,4.5,.1,glass),(4.98,.13,.22,red),(4.87,.08,.16,ice),(1.15,.048,.12,white),(1.24,.026,.12,white)]:
  arc(a,5,2.12,z,h,d,ma,x,y)
 for j in [-1,1]:
  box(xy(a+j*1.06,5.07,2.55,x,y),(.26,.16,5.1),steel,a+j*1.06,.03)
 for i in range(-9,10):arc(a+i*.105,4.99,.022,.54,.2,.14,red,x,y)
 if D>30:
  cyl((x,y,.025),1.7,.04,white,64);arc(0,1.49,2*pi,.05,.01,.11,red,x,y)
for x,y in [(10,6),(-10,-3),(-22,18),(14,28),(24,-9)]:
 box((x,y,1.25),(2.5,2.5,2.5),red,.4,.14)
 box((x,y,2.5),(2,2,.03),white,.4);box((x,y,2.53),(1.6,1.6,.04),red,.4)

group('05 | Cloud inversion')
cloud=mat('Cirrus',(.78,.86,1),(.99,.99,1),.24)
p=cloud.node_tree.nodes.get('Principled BSDF');p.inputs['Emission Color'].default_value=(.18,.24,.4,1);p.inputs['Emission Strength'].default_value=.46
N=165
v=[]
for j in range(N):
 for i in range(N):
  x=(i-N//2)*3;y=(j-N//2)*3
  z=-24+min(1,m.hypot(x,y)/70)*8*noise.fractal(V((x*.032,y*.032,1)),.85,2,5)
  v.append((x,y,z))
o=mesh('Inversion',v,[(i,i+1,i+1+N,i+N) for i in range(N*N-N) if i%N<N-1],(0,0,0),cloud)
for face in o.data.polygons:face.use_smooth=True
p.inputs['Emission Color'].default_value=(.48,.62,.86,1)
t=cloud.node_tree
edge=t.nodes.new('ShaderNodeLayerWeight')
t.links.new(edge.outputs['Facing'],p.inputs['Emission Strength'])
b.ops.mesh.primitive_ico_sphere_add(subdivisions=3)
billow=b.context.object.data;billow.materials.append(cloud)
for p in billow.polygons:p.use_smooth=True
b.data.objects.remove(b.context.object,do_unlink=True)
R.seed(129)
for i in range(225):
 a=rand(0,2*pi);r=rand(62,235);w=rand(9,28)
 center=V(xy(a,r,rand(-31,-18)))
 for j in range(9):
  off=V(xy(rand(0,2*pi),w*rand(.35,.93),w*rand(-.18,.51))) if j else V()
  size=w*rand(.24,.51) if j else w
  o=obj('Cumulus',billow,center+off,None);o.scale=(size,size,size*.9)
group('06 | Solar')
sc.world=b.data.worlds.new('Stratosphere');sc.world.use_nodes=True
t=sc.world.node_tree;bg=t.nodes.get('Background');bg.inputs[1].default_value=.74
norm=t.nodes.new('ShaderNodeTexCoord').outputs['Generated']
sep=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(norm,sep.inputs[0])
ramp=t.nodes.new('ShaderNodeValToRGB');t.links.new(sep.outputs[2],ramp.inputs[0])
for e,k,c in zip(ramp.color_ramp.elements,[0,.65],[(.81,1.08,1.38),(.024,.23,.73)]):e.position=k;e.color=(*c,1)
ramp.color_ramp.elements.new(.22).color=(.125,.54,1.25,1)
sun=V((.31,1,.24)).normalized()
add=t.nodes.new('ShaderNodeMixRGB');add.blend_type='ADD';add.inputs[0].default_value=1;t.links.new(ramp.outputs[0],add.inputs[1])
glow=t.nodes.new('ShaderNodeValToRGB');dist=t.nodes.new('ShaderNodeVectorMath');dist.operation='DISTANCE';dist.inputs[1].default_value=sun;t.links.new(norm,dist.inputs[0]);t.links.new(dist.outputs[1],glow.inputs[0])
for e,k,c in zip(glow.color_ramp.elements,[.034,.42],[(4,3.4,2.1),(0,0,0)]):e.position=k;e.color=(*c,1)
glow.color_ramp.elements.new(.12).color=(.62,.48,.33,1)
glow.color_ramp.elements.new(.032).color=(60,49,30,1)
t.links.new(glow.outputs[0],add.inputs[2]);t.links.new(add.outputs[0],bg.inputs[0])
l=b.data.lights.new('Sun','SUN');l.energy=8;l.angle=.065;l.color=(1,.88,.71)
obj('Sun',l,(0,0,60),None,(-sun).to_track_quat('-Z','Y').to_euler())
def camera(n,loc,tar,l):
 cam=obj(n,b.data.cameras.new(n),loc,None);cam.data.lens=l;cam.data.clip_end=900;cam.rotation_euler=(V(tar)-V(loc)).to_track_quat('-Z','Y').to_euler();return cam

hero=camera('01 | Skyline',(12,-44,18),(1,0,14),18)
wide=camera('02 | Orbit',(20,-65,82),(0,0,0),23)
lane=camera('03 | Shield',(-37,1,2.1),(-2,10,8),17)
sc.camera=hero;sc.render.engine='CYCLES';sc.cycles.samples=8;sc.cycles.use_denoising=True;sc.cycles.max_bounces=3
sc.render.resolution_x=1600;sc.render.resolution_y=900;sc.render.resolution_percentage=100
sc.view_settings.look='AgX - Medium High Contrast'
for a in b.context.screen.areas:
 if a.type=='VIEW_3D':
  sp=a.spaces.active;sp.clip_end=1200;sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL';sp.region_3d.view_perspective='CAMERA'
sc.render.filepath='//Skyline.png';b.ops.wm.save_as_mainfile(filepath=out+'/Lab.blend')
for cam,n in [(hero,'Skyline'),(wide,'Orbit'),(lane,'Shield')]:
 sc.camera=cam;sc.render.filepath='//'+n+'.png';b.ops.render.render(write_still=True)
