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
steel=mat('Iron',(.035,.055,.065),metal=.45)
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

moss=mat('Moss and sorrel',(.041,.106,.058),(.345,.414,.128),.109)
rock=mat('Basalt',(.047,.068,.077),(.26,.29,.26),.39)
road=mat('Crushed shale',(.24,.18,.105),(.56,.42,.23),.64)
wood=mat('Cedar',(.092,.028,.01),(.39,.145,.045),.55)
fir=[mat('Hemlock',c) for c in [(.018,.095,.072),(.023,.158,.103),(.091,.226,.108),(.24,.35,.092)]]
gold=mat('Safety orange',(.99,.26,.022))
red=mat('Vermilion',(.63,.057,.016))
wall=mat('Sea green',(.04,.175,.18))
iv=mat('Enamel',(.93,.83,.61))
glass=mat('Blue glass',(.04,.16,.21),metal=.52)
lamp=mat('Lantern',(1,.57,.14));p=lamp.node_tree.nodes.get('Principled BSDF');p.inputs['Emission Color'].default_value=(1,.39,.04,1);p.inputs['Emission Strength'].default_value=3
def at(x,y,z,a=0):
 return lambda u,v,w:(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z+w)
def local(P,a):
 return lambda x,y,z,l,w,h,c:box(P(x,y,z),(l,w,h),c,a,.035)
group('01 | Gorge')
edge=[(-81,-49),(-81,-19),(-77,0),(-65,3),(-53,14),(-36,24),(-30,31),(-20,34),(-7,38),(10,42),(10,56),(29,57),(48,54),(72,55),(80,48),(77,24),(69,-9),(57,-10),(53,-25),(42,-37),(36,-42),(24,-34),(3,-40),(-17,-47),(-31,-57),(-53,-51),(-77,-53)]
def island(path,z,bottom,c):
 n=len(path)
 mesh('Strata',[(x,y,h) for h in (z,bottom) for x,y in path],[tuple(reversed(range(n)))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],(0,0,0),c)
edge=[(2*x,2*y) for x,y in edge]
island(edge,0,-48,moss)
def stone(x,y,z,r,h):
 n=8;v=[];f=[]
 for k,(s,u) in enumerate([(1,-.2),(.94,.62),(.71,.95)]):
  for j in range(n):
   a=j*pi/4+x;w=r*s*rand(.73,1.23)
   v.append((cos(a)*w,sin(a)*w,h*(u+rand(-.11,.08))))
   if k:
    i=(k-1)*n+j;l=(k-1)*n+(j+1)%n;f.append((i,l,l+n,i+n))
 o=mesh('Basalt',v,f+[tuple(range(16,24))],(x,y,z),rock)
 o.data.materials.append(moss);o.data.polygons[-1].material_index=1
def ridge(x,y,X,Y,r,h,z=0):
 n=int(m.hypot(X-x,Y-y)/r*1.75)+1
 for i in range(n+1):stone(x+(X-x)*i/n+rand(-.6,.6),y+(Y-y)*i/n,z,r*rand(.72,1.17),h*rand(.61,1.2))
for i,q in enumerate(edge):ridge(*q,*edge[i-1],4.3,34,-32)
for seg in [(-61,0,-38,21,4,9),(-20,31,10,37,4,10),(47,-35,54,-13,5,11),(-14,-43,18,-33,5,10),(-68,-23,-65,-34,3,6),(-65,-34,-56,-38,3,5),(-45,-41,-35,-44,3,5),(-45,-14,-43,-8,2,2),(-36,-20,-32,-19,3,7),(3,21,10,23,1.7,2),(40,48,54,42,3,7),(30,39,35,41,2,5),(40,33,48,25,2,4),(52,14,52,8,2,4)]:ridge(*(u*2 for u in seg[:4]),seg[4]*1.5,seg[5]*1.24)
group('02 | Freight yard')
a=-.43;P=at(2,0,2.6,a);B=local(P,a)
island([P(u,v,0)[:2] for u,v in [(-28,-9),(-27,10),(-18,15),(14,15),(27,10),(28,-9),(15,-15),(-17,-15)]],2.57,-1,road)
for s in [-1,1]:
 box(P(35*s,0,-1.34),(15,9,.35),road,(0,s*.18,a))
 B(0,9*s,3,32,.4,6,wall);B(0,9*s,1,32,.54,1.88,iv)
 B(0,9*s,7,32,.3,2,glass)
 for i in range(-16,17,2):B(i,9*s,4,.14,.6,8,steel)
 B(0,9*s,8,33,.64,.42,gold)
 for i in range(10):
  B(16*s,0,8.1+i*.18,.4,18-i*1.8,.21,wall)
 B(16*s,0,7, .5,18,2,red)
 for t in [-1,1]:
  B(16*s,6.55*t,3,.5,5,6,wall)
  B(16.32*s,4.12*t,3,.26,.28,6,gold)
  B(16.32*s,6*t,4,.22,2,.16,iv)
  B(16.32*s,6*t,4.4,.22,2,.16,iv)
 B(16.36*s,0,5.96,.19,7,.13,lamp)
 label('F R E I G H T   /   0 7',P(16.34*s,0,7),.98,iv,a+s*pi/2)
 box(P(0,4.7*s,9),(34,9.95,.3),steel,(s*-.19,0,a))
 for i in range(-16,17,2):pipe(P(i,0,10.05),P(i,9.6*s,8.2),.074,wall)
 for i in [-10,0,10]:box(P(i,4.8*s,9.28),(6,1.6,.16),glass,(-.19*s,0,a))
 for i in range(10):B(17*s,(i-4.5)*.81,.02,1,.38,.04,iv)
 for i in range(5):B(-8+i*4,0,.02,2,.17,.04,gold)
 for i in range(4):
  u=rand(-15,15);v=s*rand(10,12)
  B(u,v,.71,1.4,1.4,1.4,wood);B(u,v,1.28,1.42,1.42,.14,gold)
def tower(x,y,z,w,h,tag):
 F=local(at(x,y,z),0)
 if tag=='HQ':
  F(0,0,-1.6,17,16,3.2,road);F(0,0,h/2,w,w,h,wall)
  F(0,-w/2,h/2,w*.47,.24,h,red)
  label('HQ',(x,y-w/2-.22,z+.56*h),2.4,iv)
  for i in range(4):F(0,0,2+i*3,w+.22,w+.22,.3,steel)
 for s in [-1,1]:
  for t in [-1,1]:
   u=s*w*.43;v=t*w*.43
   F(u,v,h/2,.38,.38,h,steel)
   pipe((x+u,y+v,z),(x-u,y+v,z+h),.14)
   pipe((x+u,y+v,z),(x+u,y-v,z+h),.14)
   F(s*w/2,v,h+2,.25,.25,4,iv)
 F(0,0,h,w+3,w+3,.46,gold)
 F(0,0,h+1,w,w,2,red);F(0,0,h+2.52,w,w,1.76,glass)
 F(0,0,h+3.6,w+1.8,w+1.8,.6,steel)
 F(0,0,h+3.23,w+1,w+1,.11,lamp)
 for i in range(3):F(i,0,h+5,.14,.14,7+i*2,steel)
 F(2,0,h+10.5,.3,.3,.32,lamp)
tower(54,44,3.2,10,14,'HQ');tower(-152,-96,0,5,12,'W');tower(146,100,0,5,12,'E')
def truck(x,y,z,a,L):
 T=at(x,y,z,a);F=local(T,a)
 F(0,0,1,L+3,2.6,.58,steel);F(-1.5,0,2.8,L,2.65,3,iv)
 F(-1.5,0,2,L+.05,2.7,.53,red)
 u=L/2
 F(u,0,1.8,2.95,2.75,1.45,gold);F(u-.38,0,3,2.14,2.66,1.15,glass);F(u-.4,0,3.64,2.32,2.76,.2,gold)
 F(u+1.5,0,1.6,.13,2,.76,steel)
 for s in [-1,1]:
  F(u+1.6,s,1.7,.1,.42,.26,lamp)
  for l in [u+.4,u-2.75,-u,-u-1.4]:
   for d,r,c in [(1.19,.74,steel),(1.46,.37,iv)]:cyl(T(l,d*s,.74),r,.44 if d<1.3 else .12,c,16,(pi/2,0,a))
truck(*P(21,3.1,0),a,8);truck(-134,-22,0,.43,10);truck(122,8,0,.98,10);truck(*P(-24,-4,0),a+pi,5)

group('03 | Old growth')
def crown(k):
 v=[];f=[];mats=[]
 for i in range(13):
  n=24;r=(1-i/15)*rand(.13,.21);z=i*.053+.28
  for j in range(n):
   a=j*pi/12+i;w=r*rand(.7,1.26)*(1 if j%2 else .44)
   idx=len(v);v.extend([(w*cos(a),w*sin(a),z+rand(-.035,.035)),(.024*cos(a),.024*sin(a),z+.15*(1-i/22)),(0,0,z+.05)])
   l=idx+3 if j<23 else idx-69
   f.extend([(idx,l,l+1,idx+1),(idx,idx+2,l)]);mats.extend([min(3,k+int(i>9)+int(rand(0,1)>.86)),k])
 d=b.data.meshes.new('Douglas fir');d.from_pydata(v,[],f)
 for c in fir:d.materials.append(c)
 for p,j in zip(d.polygons,mats):p.material_index=j
 return d
crowns=[crown(i) for i in [0,1,0,1]]
def tree(x,y,h,z=0,big=False):
 r=2.9 if big else .027*h
 cyl((x,y,z+h*.44),r,h*.92,wood,12,r2=r*.41)
 o=obj('Fir',R.choice(crowns),(x,y,z),None,(0,0,x));o.scale=(h,h,h)
 if big:o.location.z+=5;o.scale=(h*.88,h*.88,h*.96)
 if big:
  for i in range(9):
   a=i*pi/4.5
   pipe((x+cos(a)*3.8,y+sin(a)*3.8,z),(x+cos(a)*2,y+sin(a)*2,z+5),.5,wood)
  for i in [-1,1]:
   cyl((x,y,z+7+i*.31),5.48,.25,gold if i>0 else steel,12)
   box((x,y+i*4,z+7.5),(7,3,.32),wood)
   for j in [-1,1]:pipe((x,y,z+2),(x+j*3,y+i*4,z+7),.22)
  cyl((x,y,z+7),5.52,.54,wood,12)
  for a in range(3):cyl((x,y,z+4+a*.39),2.64-a*.02,.17,iv,24)
for x,y in [(-55,-27),(-31,-5),(-14,-25),(-27,24),(44,4),(62,31)]:tree(x*2,y*2,rand(42,56),0,True)
box((-62,62,6.8),(18,12,.6),wood,.52)
for i in range(10):box((-62+cos(.52)*i-4,62+sin(.52)*i-2,7.15),(.07,8,.1),gold,.52)
for x,y in [(-73,0),(-59,-16),(-40,-31),(-21,-40),(23,-28),(47,-14),(58,18),(45,39),(21,46),(-15,26),(3,28),(-39,12),(-24,-16),(-7,-17),(25,0)]:tree(x*2,y*2,rand(14,24))

group('04 | Access roads')

paths=[[(-148,-80),(-138,-43),(-128,-19),(-109,-11),(-92,11),(-76,23),(-51,22),(-34,17)],[(35,-15),(56,-23),(75,-22),(91,-11),(112,10),(118,33),(141,68),(145,90)],[(75,-22),(68,-6),(54,13),(54,29)],[(-92,11),(-77,-7),(-49,-29),(-27,-36),(6,-40),(38,-35),(56,-23)],[(-51,22),(-20,34),(7,32),(33,18),(54,13)]]
def distance(x,y,p,q):
 u,w=q[0]-p[0],q[1]-p[1];k=max(0,min(1,((x-p[0])*u+(y-p[1])*w)/(u*u+w*w)))
 return m.hypot(x-p[0]-k*u,y-p[1]-k*w)
track=mat('Ochre',(.157,.089,.04),(.46,.31,.155),.42)
for route_id,path in enumerate(paths):
 for off,wid,ma in [(0,4,track),(-1.32,.52,road),(1.32,.52,road)]:
  v=[]
  for i,(x,y) in enumerate(path):
   u,w=path[max(0,i-1)];X,Y=path[min(i+1,len(path)-1)];aa=m.atan2(Y-w,X-u)
   for q in [-wid,wid]:v.append((x-sin(aa)*(off+q),y+cos(aa)*(off+q),route_id*.012+(.018 if off else .012)))
  mesh('Haul road',v,[(i,i+2,i+3,i+1) for i in range(0,len(v)-2,2)],(0,0,0),ma)
for s in [-1,1]:
 for i in range(6):
  B(s*(18.3+i*1.55),-8, .37,1.45,.39,.74,steel if i%2 else gold)
 for i in range(4):
  B(s*29,(-1.5+i)*2.15,-.06,.23,1.55,.04,iv)
 for j in range(6):B(0,s*14.8, -2.44+.2*j,16,.5,.18,steel)
for i in range(10):
 box((54,33-i*.52,3.04-.32*i),(5,.59,.36),steel)
 for s in [-1,1]:box((54+2.46*s,33-i*.52,3.25-.32*i),(.15,.58,.08),gold)
for x,y in [(46,36),(46,52),(62,36),(62,52)]:
 cyl((x,y,3.66),.17,1,gold)
for x,y in [(-27,24),(-31,-5),(-55,-27),(-14,-25),(44,4),(62,31)]:
 for i in range(12):
  a=i*pi/6
  box((x*2+5.26*cos(a),y*2+5.26*sin(a),7.03),(.13,2.73,.26),gold,a)

group('04 | Logging spurs')
for x,y,ang in [(-70,34,.12),(-104,-24,.65),(-36,-23,-.42),(44,-29,-.36),(64,23,.52),(102,25,1.08),(-25,45,.1),(9,-54,.18)]:
 T=at(x,y,0,ang)
 for j in range(4):
  for i in range(5-j):
   v=(i-(4-j)*.5)*1.16;h=.61+j*1.01;l=rand(4,6)
   pipe(T(-l,v,h),T(l,v,h),.6,wood)
   for sign in [-1,1]:
    pipe(T(sign*l,v,h),T(sign*(l+.04),v,h),.48,road)
    pipe(T(sign*l,v,h),T(sign*(l+.05),v,h),.15,gold)
 for j in [-3,3]:
  for side in [-3,3]:box(T(j,side,1.36),(.23,.23,2.72),steel,ang)
group('04 | Groves')
def clear(x,y):
 if not sum(1 for j,(u,w) in enumerate(edge) if (w>y)!=(edge[j-1][1]>y) and x<u+(edge[j-1][0]-u)*(y-w)/(edge[j-1][1]-w))%2:return False
 if abs(x*.91-y*.417)<42 and abs(y*.91+x*.417)<19 or m.hypot(x-54,y-44)<17:return False
 if any(m.hypot(x-u,y-v)<10 for u,v in [(-110,-54),(-62,-10),(-28,-50),(-54,48),(88,8),(124,62),(-152,-96),(146,100)]):return False
 return all(distance(x,y,p,q)>6.6 for route in paths for p,q in zip(route,route[1:]))
groves=[]
for i in range(255):
 x=rand(-158,154);y=rand(-102,108)
 if not clear(x,y) or any(m.hypot(x-u,y-w)<13 for u,w in groves):continue
 groves.append((x,y))
 for j in range(R.randint(2,6)):
  u=x+rand(-7,7);w=y+rand(-7,7)
  if clear(u,w):
   if j<2:tree(u,w,rand(10,33))
   else:stone(u,w,0,rand(1.5,4.5),rand(1,5.2))
 for j in range(18):
  u=x+rand(-7,7);w=y+rand(-7,7)
  if clear(u,w):stone(u,w,0,rand(.26,1.1),rand(.26,1.14))
for i in range(80):
 x=rand(-150,150);y=rand(-97,99)
 if clear(x,y):
  h=rand(.65,1.6);cyl((x,y,h/2),1.04,h,wood,9,r2=.69);cyl((x,y,h),.6,.07,road,9)
group('04 | Valley')
for i in range(920):
 a=rand(0,2*pi);r=rand(1.03,2.2);x=185*r*cos(a);y=145*r*sin(a)
 z=-22+rand(-7,6)+24*(r-1)
 tree(x,y,rand(13,37),z)
 if i%4==0:stone(x,y,-53,rand(10,25),z+58)
for i in range(70):
 a=rand(0,6.29);r=rand(280,375)
 stone(cos(a)*r,sin(a)*r,-60,rand(40,83),rand(83,154))
box((0,0,-35),(600,600,1),glass)
group('05 | Understory')
v=[];f=[]
for i in range(7600):
 x,y=R.choice(groves);x+=rand(-6,6);y+=rand(-6,6)
 if not sum(1 for j,(u,w) in enumerate(edge) if (w>y)!=(edge[j-1][1]>y) and x<u+(edge[j-1][0]-u)*(y-w)/(edge[j-1][1]-w))%2:continue
 for j in range(12):
  a=j*2.4;h=rand(.19,1.38);idx=len(v)
  v.extend([(x,y,0),(x+.16*cos(a+1.55),y+.16*sin(a+1.55),0),(x+h*cos(a),y+h*sin(a),h)])
  f.append((idx,idx+1,idx+2))
mesh('Sedges',v,f,(0,0,0),fir[3])
group('05   |   Atmosphere')
world=b.data.worlds.new('Cascades');sc.world=world;world.use_nodes=True
t=world.node_tree;bg=t.nodes.get('Background');bg.inputs[0].default_value=(.48,.68,.94,1);bg.inputs[1].default_value=.58
sun=b.data.lights.new('Sun','SUN');sun.energy=9;sun.color=(1,.79,.57);sun.angle=.065
obj('Sun',sun,(0,0,110),None,V((.73,.38,-.79)).to_track_quat('-Z','Y').to_euler())
fog=b.data.materials.new('Valley mist');fog.use_nodes=True;t=fog.node_tree;t.nodes.remove(t.nodes.get('Principled BSDF'));p=t.nodes.new('ShaderNodeVolumeScatter');p.inputs['Color'].default_value=(.44,.72,.98,1);p.inputs['Density'].default_value=.0016;p.inputs['Anisotropy'].default_value=.35;t.links.new(p.outputs[0],t.nodes.get('Material Output').inputs['Volume'])
box((0,50,50),(690,690,130),fog).display_type='WIRE'
def camera(n,loc,tar,l):
 cam=obj(n,b.data.cameras.new(n),loc,None);cam.data.lens=l;cam.data.clip_end=900;cam.rotation_euler=(V(tar)-V(loc)).to_track_quat('-Z','Y').to_euler();return cam

hero=camera('01 | Depot',(58,-36,14),(8,8,6),24)
wide=camera('02 | Survey',(0,-136,390),(0,0,0),28)
lane=camera('03 | Treetops',(-79,-29,11),(-8,6,5),26)
cross=camera('04 | Gorge',(-61,96,60),(12,-7,3),29)
roadview=camera('05 | Haul road',(86,-13,3.5),(56,-22,4.2),24)
sc.camera=hero;sc.render.engine='CYCLES';sc.cycles.samples=9;sc.cycles.use_denoising=True;sc.cycles.max_bounces=3
sc.render.resolution_x=1600;sc.render.resolution_y=900;sc.render.resolution_percentage=100
sc.view_settings.look='AgX - Medium High Contrast'
for a in b.context.screen.areas:
 if a.type=='VIEW_3D':
  sp=a.spaces.active;sp.clip_end=1200;sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL';sp.region_3d.view_perspective='CAMERA'
sc.render.filepath='//Depot.png';b.ops.wm.save_as_mainfile(filepath=out+'/PNW_Wide.blend')
for cam,n in [(roadview,'Road'),(cross,'Gorge'),(lane,'Treetops'),(hero,'Depot'),(wide,'Survey')]:
 sc.camera=cam;sc.render.filepath='//'+n+'.png';b.ops.render.render(write_still=True)
