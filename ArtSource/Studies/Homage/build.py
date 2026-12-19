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
sand=mat('Hematite dunes',(.31,.038,.009),(.77,.184,.038),.17)
rock=mat('Ironstone',(.085,.024,.017),(.37,.107,.045),.28)
iv=mat('Limestone whitewash',(.51,.46,.37),(.82,.78,.66),1.28)
grey=mat('Aggregate',(.1,.104,.11),(.34,.31,.28),.33)
teal=mat('Petrol enamel',(.013,.065,.079),(.058,.22,.24),.42,.32)
red=mat('Oxide orange',(.32,.024,.004),(.96,.15,.012),.84)
rust=mat('Burnt metal',(.035,.018,.014),(.29,.084,.026),2,.48)
steel=mat('Gunmetal',(.046,.061,.078),(.13,.15,.16),.7,.5)
ink=mat('Void',(.009,.014,.018))
glass=mat('Glazing',(.016,.067,.092),metal=.48)
gold=mat('Safety',(.98,.4,.04))
lit=mat('Cold lights',(.39,.95,1));lit.node_tree.nodes.get('Principled BSDF').inputs['Emission Color'].default_value=(.3,.94,1,1);lit.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=4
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
group('01   |   Red basin')
def zf(x,y):
 d=max(0,abs(x)-90,abs(y-54)-57)
 return .34*sin(.22*x+.13*y)+.25*sin(.33*y-.12*x)+.12*noise.fractal(V((x*.4,y*.4,1)),1,2,3)+min(1,d/26)**2*(8+5*sin(x*.079+y*.054)+4*sin(.13*y-.05*x))
N=390
v=[]
for j in range(N):
 for i in range(N):
  x=(i-N/2)*1.33;y=(j-N/2)*1.33+54;v.append((x,y,zf(x,y)))
o=mesh('Dune field',v,[(a,a+1,a+N+1,a+N) for a in range(N*(N-1)) if (a+1)%N],(0,0,0),sand)
for p in o.data.polygons:p.use_smooth=True
# Two irregular continuous ranges with folded spurs and talus
for i in range(105):
 for j in range(4):R.random()
for layer in range(2):
 v=[];f=[];steps=760;bands=66
 for i in range(steps):
  a=2*pi*i/steps
  u=cos(a);w=sin(a)
  arc=V((u*6,w*6,layer*4.4))
  crown=164+layer*72+noise.noise(arc)*21+8*sin(11*a)
  peak=35+layer*24+25*noise.fractal(arc*1.36,1,2,4)+12*sin(9*a+layer)
  for j in range(bands):
   t=(j-34)/32
   rho=crown+t*55
   x=u*rho*1.14;y=w*rho+54
   q=V((x*.046,y*.046,layer*3.5))
   ridge=noise.ridged_multi_fractal(q,1,2.18,6,1,2)
   k=abs(t+.115*noise.noise(q*.75))
   envelope=max(0,1-k)**1.34
   height=(peak+ridge*18+noise.fractal(q*2.4,1,2,4)*6)*envelope-3
   if layer==0:
    # Broad weathered benches with breaks at the washes
    edge=k+.09*noise.noise(q*1.2)+.028*ridge
    shelf= .45*max(0,1-edge)**1.8+.55*max(0,min(1,(.44-edge)*6))
    elevation=22+6*sin(6*a)+6*noise.noise(arc*.6)
    wash=min(1,max(.03,1.5+1.85*sin(5*a+.8)+.25*sin(a*12)))
    height=(elevation*wash+ridge*3.1+noise.fractal(q*2,1,2,4)*1.9)*shelf-1
   v.append((x,y,height))
   if j:
    a0=i*bands+j-1;b0=((i+1)%steps)*bands+j-1
    f.append((a0,a0+1,b0+1,b0))
 o=mesh('Folded range',v,f,(0,0,0),rock if not layer else grey)
 for p in o.data.polygons:p.use_smooth=True
for i in range(900):
 x=rand(-118,118);y=rand(-25,136);r=rand(.08,.75)**2
 cyl((x,y,zf(x,y)),r,r*.74,rock,5,(rand(-.5,.5),rand(-.5,.5),x),r*.56)
group('02   |   Processing works')
def wall(x,y,w,h,a,mark):
 def q(u,d,z):return (x+u*cos(a)+d*sin(a),y+u*sin(a)-d*cos(a),z)
 def piece(u,z,l,k,ma,d=.08,depth=.15):box(q(u,d,z),(l,depth,k),ma,a)
 piece(0,1.1,w,3.7,grey)
 piece(0,h*.65,w,h*.24,teal)
 piece(0,h*.83,w,h*.08,ink)
 piece(0,h-.32,w+.5,.68,steel,.16,.42)
 piece(0,h-1,w,.34,red)
 cnt=int(w/3.7)
 for j in range(cnt):
  l=w/cnt;u=-w/2+l*(j+.5)
  piece(u,h*.83,l-.18,h*.066,glass,.17)
  piece(u,h*.65,l-.05,h*.23,teal,.165)
  piece(u-l/2,h*.51,.24,h*.96,iv,.26,.54)
  piece(u,h*.23,l-.07,h*.44,iv,.12)
  for k in range(3):piece(u+l*(k-1)*.16,h*.655,.052,h*.21,steel,.25)
  if j%3==0:piece(u,2.45,l-.18,.42,red,.21)
 if mark:
  piece(0,h*.305,w*.35,h*.61,steel,.47,.4)
  piece(0,h*.258,w*.30,h*.52,ink,.7)
  for j in range(7):piece(0,h*.25+j*h*.036,w*.296,.45,grey,.81)
  piece(0,h*.54,w*.361,.26,lit,.81)
  piece(0,h*.585,w*.395,.38,red,1,2.1)
  piece(0,h*.672,w*.218,h*.147,teal,.64,.21)
  label(mark,q(0,.77,h*.672),h*.115,iv,a)
def plant(x,y,w,d,h,n):
 box((x,y,h/2-.45),(w,d,h+.9),iv,bev=.12)
 for i in range(4):
  a=i*pi/2;r=(w if i%2 else d)/2
  wall(x+sin(a)*r,y-cos(a)*r,d if i%2 else w,h,a,n if (w if i%2==0 else d)>17 else '')
 box((x,y,h),(w+.7,d+.7,.28),grey)
 for i in range(5):
  u=x-w*.4+i*w*.19;box((u,y-d*.33,h+.63),(2.65,2.5,1.1),steel)
  cyl((u,y-d*.33,h+1.25),1,.19,ink)
  for k in range(6):box((u,y-d*.33-1.26,h+.28+k*.14),(2.4,.09,.052),grey)
plant(-4.6,50.3,45.1,19.4,20.15,'H / 07')
plant(-15.95,69,22.4,18,20.15,'07')
plant(4.65,-2.8,21.3,13.6,10.3,'01')
plant(-.3,106.8,38.2,20.3,13,'03')
for x in [-25,-23,-21]:
 pipe((x,39.5,0),(x,39.5,21.5),.44,steel)
 pipe((x,39.5,21.5),(x,49,21.5),.44,steel)
 for z in range(2,22,4):cyl((x,39.5,z),.51,.2,red)
def tank(x,y,r,z,h,i):
 top=z+h
 cyl((x,y,z+h*.5),r,h,iv,80)
 for f,w,ma in [(0,.55,steel),(.105,.052,grey),(.32,.054,grey),(.55,.06,grey),(.78,h*.175,red if i%3 else teal),(.891,.25,steel),(.95,.07,steel),(1,.51,steel)]:
  cyl((x,y,z+h*f),r+.045,w,ma,80)
 cyl((x,y,top+.48),r,.62,grey,64,r2=r*.72)
 cyl((x,y,top+.84),r*.28,.35,steel)
 for k in range(18):
  a=k*pi/9;u=x+r*.96*cos(a);v=y+r*.96*sin(a)
  pipe((u,v,top),(u,v,top+1.35),.048)
  for j in [1.34,.9]:pipe((u,v,top+j),(x+r*.96*cos(a+pi/9),y+r*.96*sin(a+pi/9),top+j),.04,gold)
 for a in [0,-pi/2,pi/2,pi]:
  label('%02d'%i,(x+(r+.071)*sin(a),y-(r+.071)*cos(a),z+h*.78),min(2.2,r*.5),iv,a)
tank(-18.15,62.4,6,20.18,21,7);tank(6.98,50.54,6,20.18,27.6,8)
for i,(x,y) in enumerate([(-40,7),(-42,82),(-26,30),(43,13),(49,71),(49,80),(44,105),(85,66),(-87,15)]):
 z=4 if i in [4,5,7] else 7.7;r=3.5 if i in [4,5] else 2.5
 box((x,y,z/2-.6),(r*2+2,r*2+2,z+1.2),grey,.48 if i==2 else 0,.24)
 for k in range(4):
  a=k*pi/2+(.48 if i==2 else 0)
  for height,hh,ma in [(z-.7,1.15,teal),(.97,.31,red),(z-1.5,.09,steel)]:
   box((x+(r+1)*sin(a),y-(r+1)*cos(a),height),(2*r+1.75,.1,hh),ma,a)
 tank(x,y,r,z,13,i+10)
group('03   |   Freight and launch lanes')
for x,y,a in [(-1.7,18,0),(15.8,74.7,-.568)]:
 def cargo(u,v,z,d,ma):box((x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z),d,ma,a)
 cargo(0,0,.66,(26,6.8,.22),steel)
 cargo(0,0,7.22,(26,6.8,.24),teal)
 for j in range(13):cargo(j*2-12,0,.78,(.045,6.6,.02),grey)
 for s in [-1,1]:
  cargo(0,3.33*s,4,(26,.16,6.5),teal)
  for i in range(44):cargo(-12.9+i*.6,3.4*s,4,(.29,.25,6.65),teal)
  for j in [.68,7.22]:cargo(0,3.4*s,j,(26.5,.4,.35),steel)
  cargo(13*s,0,7.15,(.38,7,.4),red)
  cargo(12.86*s,0,6.92,(.29,5,.07),lit)
  for k in [-1,1]:
   cargo(13*s,3.36*k,3.94,(.38,.38,6.62),red)
   cargo(0,3.21*k,1.1,(26,.075,.12),gold)
   cargo(0,3.21*k,6.8,(26,.06,.06),lit)
   # Zero is parallel to the passage. A closed leaf points inward at -90 degrees.
   half_open = s == 1 and k == (-1 if x < 0 else 1)
   angle=m.radians(-45 if half_open else (24 if k*s>0 else 37))
   def door(t,d,z,l,w,h,ma):
    u=s*(13+t*cos(angle)-d*sin(angle));v=k*(3.34+t*sin(angle)+d*cos(angle))
    box((x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z),(l,w,h),ma,a+s*k*angle,.026,'Hinged door')
   door(1.64,0,3.96,3.28,.19,6.38,red)
   for j in [.97,3.98,6.93]:door(1.64,-.111,j,3.26,.11,.17,steel)
   for j in [.43,2.76]:
    door(j,-.2,3.96,.085,.12,6.23,iv)
    door(j,-.31,3.32,.56,.1,.12,steel)
   for j in range(6):door(1.61,-.11,1.55+j*.95,2,.12,.51,red)
   for j in [1.26,3.92,6.54]:cargo(13*s,k*3.31,j,(.49,.45,.45),steel)
for x,y,a in [(-65,45,-.93),(63,42,2.21)]:
 box((x+13*cos(a),y+13*sin(a),3.5),(29,8,.65),steel,(0,-.27,a))
 for i in range(14):
  t=i*2
  box((x+t*cos(a),y+t*sin(a),t*.14-1),(2.1,7.6,1.38+t*.28),teal,a)
  for k in [-3.8,3.8]:box((x+t*cos(a)-k*sin(a),y+t*sin(a)+k*cos(a),t*.28+.27),(2.08,.4,.14),gold,(0,-.27,a))
group('04   |   Motor graveyard')
def wreck(x,y,a,s,bury,tilt):
 rot=Euler((tilt,rand(-.23,.23),a));M=rot.to_matrix();col=R.choice([rust,iv,teal,red])
 def p(u,v,z):return V((x,y,zf(x,y)-bury))+M@V((s*u,s*v,s*z))
 def part(u,v,z,l,w,h,ma):box(p(u,v,z),(l*s,w*s,h*s),ma,rot,.042*s,'Wreckage')
 part(0,0,.79,5.5,2.24,.59,rust)
 part(1.7,0,1.28,2.04,2.3,.47,col)
 part(-2,0,1.28,1.36,2.3,.46,rust)
 part(-.3,0,2.28,2.34,2.06,.14,col)
 part(2.77,0,1.1,.13,1.65,.47,ink)
 for j in range(5):part(2.86,0,.92+j*.082,.1,1.56,.026,rust)
 for k in [-1,1]:
  part(-.24,k,1.26,2.49,.2,.6,col)
  for u in [-1.4,-.31,.84]:
   pipe(p(u,k,2.23),p(u*1.23,k,1.42),.072*s,rust)
  for u in [-1.77,1.77]:
   if R.random()<.18:continue
   for v,r in [(1.128,.582),(1.34,.33),(1.39,.165)]:pipe(p(u,k*(v-.21),.58),p(u,k*(v+.125),.58),r*s,ink if r>.4 else rust)
  part(2.82,k*.95,1.32,.12,.34,.29,grey)
  part(.3,k*1.16,.92,1.48,.08,.11,rust)
 for j in range(11):
  u=rand(-6,6);v=rand(-5,5)
  box((x+u,y+v,zf(x+u,y+v)+.06),(rand(.14,1.02),.32,.2),rust,(u,.15,v))
for x,y in [(-94,-4),(93,30),(71,78),(-50,98),(-57,97),(-90,113),(35,1),(-87,-5),(-20,-3),(92,24),(-55,17),(25,115),(36,51),(-59,70),(-30,11),(30,93),(-49,21),(-37,38)]:
 wreck(x,y,rand(0,6),rand(1.38,2.06),rand(.31,1.84),rand(-.37,.41))
wreck(-61,13,-.6,1.85,.6,-.18)
wreck(-64,24,.41,1.6,1.12,.31)
for i in range(1400):
 x=rand(-81,-34);y=rand(3,46);r=rand(.05,.44)**2
 cyl((x,y,zf(x,y)),r,.8*r,rock,5,(rand(-.52,.52),0,x),r*.56)
group('05   |   Atmosphere')
world=b.data.worlds.new('High desert');sc.world=world;world.use_nodes=True
t=world.node_tree;bg=t.nodes.get('Background');bg.inputs[0].default_value=(.48,.68,.94,1);bg.inputs[1].default_value=.58
sun=b.data.lights.new('Sun','SUN');sun.energy=7;sun.color=(1,.79,.57);sun.angle=.065
obj('Sun',sun,(0,0,110),None,V((.72,-.36,-.73)).to_track_quat('-Z','Y').to_euler())
fog=b.data.materials.new('Windblown dust');fog.use_nodes=True;t=fog.node_tree;t.nodes.remove(t.nodes.get('Principled BSDF'));p=t.nodes.new('ShaderNodeVolumeScatter');p.inputs['Color'].default_value=(.93,.72,.56,1);p.inputs['Density'].default_value=.00145;p.inputs['Anisotropy'].default_value=.35;t.links.new(p.outputs[0],t.nodes.get('Material Output').inputs['Volume'])
box((0,50,50),(690,690,130),fog).display_type='WIRE'
def camera(n,loc,tar,l):
 cam=obj(n,b.data.cameras.new(n),loc,None);cam.data.lens=l;cam.data.clip_end=900;cam.rotation_euler=(V(tar)-V(loc)).to_track_quat('-Z','Y').to_euler();return cam
hero=camera('01 | Approach',(-80,1,10),(-8,46,11),22)
wide=camera('02 | Airborne',(24,199,171),(0,53,5),29)
lane=camera('03 | Through line',(-27,17.65,3.3),(3,18.2,3.58),25)
sc.camera=hero;sc.render.engine='CYCLES';sc.cycles.samples=8;sc.cycles.use_denoising=True;sc.cycles.max_bounces=3
sc.render.resolution_x=1600;sc.render.resolution_y=900;sc.render.resolution_percentage=100
sc.view_settings.look='AgX - Medium High Contrast'
for a in b.context.screen.areas:
 if a.type=='VIEW_3D':
  sp=a.spaces.active;sp.clip_end=1200;sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL';sp.region_3d.view_perspective='CAMERA'
sc.render.filepath='//Approach.png';b.ops.wm.save_as_mainfile(filepath=out+'/Homage.blend')
for cam,n in [(lane,'Through'),(hero,'Approach'),(wide,'Airborne')]:
 sc.camera=cam;sc.render.filepath='//'+n+'.png';b.ops.render.render(write_still=True)
