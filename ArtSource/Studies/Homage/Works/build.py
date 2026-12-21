import bpy as b, math as m, random as R, os
from mathutils import Vector as V, Euler, noise
from math import sin,cos,pi
from mathutils.geometry import delaunay_2d_cdt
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
sand=mat('Hematite dunes',(.366,.064,.022),(.625,.132,.043),.031)
rock=mat('Ironstone',(.22,.068,.029),metal=0)
iv=mat('Limestone whitewash',(.51,.46,.37),(.82,.78,.66),1.28)
grey=mat('Aggregate',(.108,.099,.081),(.31,.29,.25),.63)
teal=mat('Petrol enamel',(.013,.065,.079),(.058,.22,.24),.42,.32)
red=mat('Oxide orange',(.32,.024,.004),(.96,.15,.012),.84)
rust=mat('Burnt metal',(.035,.018,.014),(.29,.084,.026),2,.48)
steel=mat('Gunmetal',(.046,.061,.078),(.13,.15,.16),.7,.5)
ink=mat('Void',(.009,.014,.018))
glass=mat('Glazing',(.016,.067,.092),metal=.48)
gold=mat('Safety',(.93,.32,.017))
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
signs=[]
def label(text,p,size,ma,angle=0,board=None):
 d=b.data.curves.new('Stencil','FONT');d.body=text;d.align_x='CENTER';d.align_y='CENTER';d.size=size;d.extrude=.012
 o=obj(text,d,p,ma,(pi/2,0,angle))
 if board:signs.append((o,board))
 return o

# World-space surface wear at three scales. Coordinates common to adjoining panels.
def node(t,kind):
 return t.nodes.new('ShaderNode'+kind)
def link(t,out,inp):t.links.new(out,inp)
def tex(t,scale,freq,detail=5):
 pos=node(t,'NewGeometry').outputs['Position']
 v=node(t,'VectorMath');v.operation='MULTIPLY';v.inputs[1].default_value=scale;link(t,pos,v.inputs[0])
 q=node(t,'TexNoise');q.inputs['Scale'].default_value=freq;q.inputs['Detail'].default_value=detail;q.inputs['Roughness'].default_value=.68
 link(t,v.outputs[0],q.inputs[0]);return q.outputs[0]
def ramp(t,q,low,high,c,d):
 r=node(t,'ValToRGB')
 for u,i,k in zip(r.color_ramp.elements,[low,high],[c,d]):u.position=i;u.color=(*k,1)
 link(t,q,r.inputs[0]);return r.outputs[0]
def mix(t,u,c,d,mode='MIX'):
 a=node(t,'MixRGB');a.blend_type=mode
 for inp,k in zip(a.inputs,[u,c,d]):
  if isinstance(k,tuple):inp.default_value=(*k,1)
  elif isinstance(k,(int,float)):inp.default_value=k
  else:link(t,k,inp)
 return a.outputs[0]
def ironstone(material):
 # World-scale grain stays consistent on the batched gravel and isolated stones.
 t=material.node_tree
 p=t.nodes.get('Principled BSDF')
 chips=tex(t,(1,1,1.65),17,4)
 grit=tex(t,(1,1,1),126,2)
 island=node(t,'NewGeometry').outputs['Random Per Island']
 tone=ramp(t,island,.07,.93,(.228,.073,.039),(.407,.145,.072))
 mottling=ramp(t,chips,.34,.68,(.64,.58,.53),(1.31,1.35,1.4))
 color=mix(t,1,tone,mottling,'MULTIPLY')
 grains=ramp(t,grit,.35,.66,(.56,.49,.46),(1.52,1.61,1.74))
 color=mix(t,.64,color,grains,'MULTIPLY')
 flecks=ramp(t,grit,.68,.746,(0,0,0),(.61,.61,.61))
 link(t,mix(t,flecks,color,(.68,.39,.21)),p.inputs['Base Color'])
 p.inputs['Roughness'].default_value=.86
 bump=node(t,'Bump')
 bump.inputs['Distance'].default_value=.004
 bump.inputs['Strength'].default_value=.47
 link(t,mix(t,.38,chips,grit),bump.inputs['Height'])
 link(t,bump.outputs['Normal'],p.inputs['Normal'])
ironstone(rock)
def attr(t,key):
 a=node(t,'Attribute');a.attribute_name=key;return a.outputs['Fac']
def windblown(t,p,base):
 # A warped, stretched noise field gives ripples branching ends and uneven gaps.
 def remap(source,lo,hi,a=0,b=1):
  f=node(t,'MapRange');f.interpolation_type='SMOOTHSTEP'
  for inp,val in zip(list(f.inputs)[1:5],(lo,hi,a,b)):inp.default_value=val
  link(t,source,f.inputs[0]);return f.outputs[0]
 def bump(height,depth,normal=None):
  n=node(t,'Bump');n.inputs['Distance'].default_value=depth
  n.inputs['Strength'].default_value=.73
  link(t,height,n.inputs['Height'])
  if normal:link(t,normal,n.inputs['Normal'])
  return n.outputs[0]
 pos=node(t,'NewGeometry').outputs['Position']
 wind=node(t,'TexNoise');wind.inputs['Scale'].default_value=.43;wind.inputs['Detail'].default_value=2
 link(t,pos,wind.inputs[0])
 warp=node(t,'VectorMath');warp.operation='MULTIPLY_ADD'
 link(t,wind.outputs['Color'],warp.inputs[0]);warp.inputs[1].default_value=(.84,.46,.22);link(t,pos,warp.inputs[2])
 stretch=node(t,'VectorMath');stretch.operation='MULTIPLY'
 link(t,warp.outputs[0],stretch.inputs[0]);stretch.inputs[1].default_value=(4.2,.43,.38)
 ridges=node(t,'TexNoise');ridges.inputs['Scale'].default_value=1; ridges.inputs['Detail'].default_value=.65
 link(t,stretch.outputs[0],ridges.inputs[0])
 road=attr(t,'Haul road')
 drift=tex(t,(1,.48,1),.53,4)
 patch=remap(drift,.37,.57,.085,1)
 relief=mix(t,road,mix(t,patch,(.48,)*3,remap(ridges.outputs[0],.28,.75)),(.48,)*3)
 # Dust collects in streaks, leaving coarse lag in the scoured patches.
 tint=ramp(t,drift,.29,.7,(.243,.048,.021),(.76,.256,.093))
 base=mix(t,.58,base,tint)
 base=mix(t,.38,base,ramp(t,relief,.06,.91,(.69,.6,.47),(1.26,1.28,1.3)),'MULTIPLY')
 soil=tex(t,(1,1,1),2.1)
 base=mix(t,road,base,ramp(t,soil,.26,.74,(.041,.032,.027),(.36,.224,.149)))
 base=mix(t,attr(t,'Compaction'),base,(.096,.042,.019))
 base=mix(t,attr(t,'Chalk'),base,(.95,.68,.32))
 grain=tex(t,(1,1,1),145,2)
 grit=tex(t,(1,1,1),28,3)
 base=mix(t,.63,base,ramp(t,grain,.31,.69,(.36,.28,.22),(1.6,1.52,1.39)),'MULTIPLY')
 base=mix(t,.55,base,ramp(t,grit,.29,.71,(.57,.43,.31),(1.35,1.32,1.25)),'MULTIPLY')
 chips=node(t,'TexVoronoi');chips.inputs['Scale'].default_value=14
 link(t,pos,chips.inputs[0])
 radius=mix(t,remap(drift,.32,.6),remap(chips.outputs['Distance'],.018,.19,1,0),(0,)*3)
 mineral=ramp(t,chips.outputs['Color'],.38,.68,(.074,.021,.009),(.59,.28,.125))
 link(t,mix(t,radius,base,mineral),p.inputs['Base Color'])
 normal=bump(relief,.049)
 normal=bump(radius,.009,normal)
 normal=bump(grit,.003,normal)
 link(t,bump(grain,.00088,normal),p.inputs['Normal'])
 link(t,remap(grit,.25,.72,.71,.94),p.inputs['Roughness'])
def surface(ma):
 t=ma.node_tree;p=t.nodes.get('Principled BSDF');base=p.inputs[0].links[0].from_socket
 if ma==sand:return windblown(t,p,base)
 fine=tex(t,(1,1,1),19,4)
 grain=ramp(t,fine,.31,.68,(.23,.19,.15),(1.28,1.25,1.2))
 streak=tex(t,(2.3,2.3,.115),1.4)
 patina=tex(t,(1,1,1),1.9)
 fleck=mix(t,.34,patina,fine)
 damage=ramp(t,fleck,.59 if ma!=rust else .47,.637 if ma!=rust else .57,(0,0,0),(1,1,1))
 base=mix(t,damage,base,(.098,.036,.014) if ma!=grey else (.12,.095,.075))
 leaks=ramp(t,streak,.43,.68,(1,1,1),(.23,.122,.072))
 base=mix(t,.55,base,leaks,'MULTIPLY')
 z=node(t,'SeparateXYZ');link(t,node(t,'NewGeometry').outputs['Position'],z.inputs[0])
 dust=node(t,'MapRange');dust.inputs[1].default_value=.2;dust.inputs[2].default_value=3;dust.inputs[3].default_value=.63;dust.inputs[4].default_value=0
 link(t,z.outputs[2],dust.inputs[0]);base=mix(t,dust.outputs[0],base,(.56,.184,.063))
 fine=mix(t,.4,fine,damage)
 link(t,mix(t,.56,base,grain,'MULTIPLY'),p.inputs[0])
 bump=node(t,'Bump');bump.inputs['Distance'].default_value=.032;bump.inputs['Strength'].default_value=.51
 link(t,fine,bump.inputs['Height']);link(t,bump.outputs[0],p.inputs['Normal'])
 link(t,ramp(t,fine,.32,.65,(.54,.54,.54),(.94,.94,.94)),p.inputs['Roughness'])
for ma in [iv,steel,teal,red,rust,grey,sand]:surface(ma)
group('01   |   Red basin')
# Sample lane distances on the terrain itself to keep the ruts under drifting sand.
import numpy as np
grid=np.r_[np.arange(-510,-260,5),np.arange(-260,-110,1.5),np.arange(-110,110,.29),np.arange(110,261,1.5),np.arange(263,510,5)]
gy=np.r_[np.arange(-457,-207,5),np.arange(-207,-14,1.5),np.arange(-14,125,.29),np.arange(125,316,1.5),np.arange(318,568,5)]
N=len(grid)
X,Y=np.meshgrid(grid,gy);X=X.ravel();Y=Y.ravel()
D=np.full_like(X,100.)
routes=[ [(-115,43),(-79,48),(-50,44),(-42,29),(-31,18),(-20,26),(3,30),(23,31),(33,37),(32,53),(29,66),(34,82),(52,92),(97,92)],
 [(-109,45),(-75,48),(-47,59),(-36,73),(-30,86),(-7,88),(17,89),(34,82)],
 [(-53,56),(-44,50.3),(-34,50.3),(-27,50.3)], [(-40,68),(-34,69),(-27,69)], [(-4.6,30),(-4.6,41)],[(32,50.3),(17,50.3)],[(0,88),(0,100)],[(6.6,60),(6.6,66),(4,72),(-3,82),(-6,88)],
 [(30,36),(24,19),(22,8),(8,8),(5,4)],[(-34,23),(-30,21),(-20,10),(6,8)]]
segments=[]
for run in routes:
 for _ in range(2):
  run=[run[0]]+[(x*(1-a)+u*a,y*(1-a)+w*a) for (x,y),(u,w) in zip(run,run[1:]) for a in (.25,.75)]+[run[-1]]
 for (x,y),(u,w) in zip(run,run[1:]):
  segments.append((x,y,u,w));dx=u-x;dy=w-y
  k=(abs(X-x)<abs(dx)+9)&(abs(Y-y)<abs(dy)+9)
  a=X[k]-x;c=Y[k]-y
  t=np.clip((a*dx+c*dy)/(dx*dx+dy*dy),0,1)
  D[k]=np.minimum(D[k],np.hypot(a-t*dx,c-t*dy))
# Stretched wind ridges with varying crest curvature and long windward slopes.
def smoothstep(t):
 t=np.clip(t,0,1)
 return t*t*(3-2*t)
def field(x,y,size,seed):
 table=np.random.default_rng(seed).uniform(-1,1,(257,257))
 x=x/size;y=y/size
 i=np.floor(x).astype(int);j=np.floor(y).astype(int)
 a=smoothstep(x-i);c=smoothstep(y-j)
 i=i%256;j=j%256
 return (1-c)*((1-a)*table[j,i]+a*table[j,i+1])+c*((1-a)*table[j+1,i]+a*table[j+1,i+1])
def relief(x,y):
 u=.89*x+.456*(y-54);v=.89*(y-54)-.456*x
 outside=np.maximum(np.abs(x)-96,np.abs(y-54)-61)
 fade=smoothstep((outside+4)/43)
 base=.42*field(u,v,13,31)+.12*field(x,y,4,9)+.035*field(x,y,1.2,16)
 base+=fade*(1.7*field(x,y,82,7)+.48*field(x,y,22,89))
 du=u+11*field(u,v,90,94)+2*field(u,v,41,65)
 dunes=np.zeros_like(x)
 for center,cross,length,height,bow in [
    (-123,-27,76,4.6,19),(13,90,63,4.4,-14),(106,26,61,5.3,17),(-288,24,184,12,-31),(-214,-65,165,9,28),(-163,65,140,8,-24),
    (-117,-105,93,7,-28),(-93,145,84,10,24),(-48,-142,120,8,20),
    (-5,145,107,7,-27),(16,-183,138,12,31),(62,174,144,9,-34),
    (76,-116,76,6,18),(123,-56,128,7,29),(166,97,161,10,-31),
    (216,-88,184,13,42),(289,19,168,10,-38)]:
  mask=(abs(v-cross)<length)&(abs(du-center)<height*7+abs(bow))&(fade>0)
  t=(v[mask]-cross)/length
  delta=du[mask]-center-bow*t*t
  # A broad stoss face and a short leeward slip face meet at the crest.
  profile=np.maximum(0,1-abs(delta)/np.where(delta<0,6*height,2.55*height))
  crest=height*profile**1.53*(1-t*t)**1.65
  dunes[mask]=np.maximum(dunes[mask],crest)
 return base+fade*dunes
Z=relief(X,Y)

rng=np.random.default_rng(45)
gusts=np.sin(X*.28+Y*.19)+.65*np.cos(X*.11-Y*.34)+.28*np.cos(X*1.23+Y*.7)+rng.normal(0,.16,len(X))
wear=np.clip(1.02-.75*gusts,0,1)
roadmask=np.clip(5.1-D-.72*gusts,0,1)*wear
tracks=roadmask*np.clip(1.48-abs(D-1.59-.17*np.sin(.36*X+.19*Y))*2.8,0,1)
lines=roadmask*np.clip(1.42-abs(D-3.5)*6,0,1)*np.clip(.45+.78*np.sin(X*.64+Y*.52)+rng.normal(0,.38,len(X)),0,1)
Z=Z*(1-.74*roadmask)-.067*tracks
v=list(zip(X,Y,Z))
o=mesh('Windblown service roads',v,[(a,a+1,a+N+1,a+N) for a in range(len(v)-N) if (a+1)%N],(0,0,0),sand)
for name,data in [('Haul road',roadmask),('Compaction',tracks*.72),('Chalk',lines*.7)]:
 att=o.data.attributes.new(name,'FLOAT','POINT');att.data.foreach_set('value',np.asarray(data,dtype='f'))
for p in o.data.polygons:p.use_smooth=True
# Solid mode cannot run the shader. Quantize the same masks to a small
# viewport palette, keeping the complete procedural surface in every slot.
def face_mean(arr):
 q=arr.reshape((-1,N))
 return ((q[1:,1:]+q[:-1,1:]+q[1:,:-1]+q[:-1,:-1])*.25).ravel()
ids=np.rint(5*face_mean(roadmask)).astype('i')
ids[face_mean(tracks)>.38]=6
ids[face_mean(lines)>.32]=7
for k,c in enumerate([(.42,.066,.022),(.365,.086,.032),(.327,.114,.05),(.289,.136,.074),(.248,.142,.092),(.209,.133,.089),(.106,.059,.036),(.576,.397,.18)]):
 ma=sand if k==0 else sand.copy()
 if k:
  ma.name='Service road | %d'%k;o.data.materials.append(ma)
 ma.diffuse_color=(*c,1)
o.data.polygons.foreach_set('material_index',ids)
o.data.update()
assert len(np.unique(ids))==8
# Layered scarps, unevenly spaced across the basin, with detached talus.
# Keep the other random streams stable while changing geology.
for i in range(420):R.random()
beds=[]
for i,(c,d) in enumerate([
 ((.18,.052,.029),(.29,.097,.055)),((.295,.095,.046),(.46,.17,.079)),
 ((.33,.135,.071),(.52,.24,.113)),((.195,.072,.043),(.32,.122,.076)),
 ]):
 ma=mat('Sandstone bed '+str(i),c,d,.043)
 t=ma.node_tree;p=t.nodes.get('Principled BSDF')
 strata=tex(t,(.037,.044,1.4),.76,4)
 bands=ramp(t,strata,.38,.63,(.48,.39,.32),(1.12,1.05,.98))
 # Rain stains cross the beds while fine chips break up the exposed ledges.
 runoff=tex(t,(1,1,.21),.19,5)
 chips=tex(t,(1,1,1.65),1.25,5)
 stains=ramp(t,runoff,.31,.65,(.39,.30,.27),(1.23,1.17,1.08))
 grit=ramp(t,chips,.34,.66,(.53,.43,.36),(1.46,1.42,1.31))
 color=mix(t,.63,p.inputs[0].links[0].from_socket,bands,'MULTIPLY')
 color=mix(t,.69,color,stains,'MULTIPLY')
 link(t,mix(t,.58,color,grit,'MULTIPLY'),p.inputs[0])
 bump=node(t,'Bump');bump.inputs['Distance'].default_value=.19;bump.inputs['Strength'].default_value=.62
 link(t,mix(t,.52,chips,runoff),bump.inputs['Height'])
 link(t,bump.outputs[0],p.inputs['Normal'])
 beds.append(ma)
geo=R.Random(810)
def bluff(x,y,rx,ry,h,theta,seed):
 # Nested rims share erosion channels. Slanted strata expose thinner edges.
 n=max(80,int(rx*3.2))
 profile=[(-.25,1.42,1),(.19,1.12,1),(.33,.91,3),(.36,.93,2),
          (.43,.91,1),(.49,.80,0),(.54,.77,1),(.57,.79,2),
          (.7,.72,1),(.78,.67,3),(.8,.69,2),(.86,.67,1),(.9,.58,0),
          (.94,.61,2),(.99,.60,2),(1,.54,1),(1.02,.31,1),(1.03,.12,2)]
 style=int(seed*17.83)%4
 if style==1:
  profile=[(-.3,1.45,1),(.28,1.04,1),(.34,1.02,3),(.4,1.05,2),
   (.46,.91,1),(.85,.8,1),(.91,.84,3),(.96,.85,2),(.99,.82,2),(1,.18,1)]
 elif style==2:
  profile=[(-.3,1.5,1),(.24,1.14,1),(.29,1.17,3),(.48,.84,1),
   (.53,.85,2),(.74,.44,1),(.79,.48,2),(.95,.34,3),(1,.22,2)]
 elif style==3:
  profile=[(-.3,1.38,1),(.19,1.22,1),(.5,.91,3),(.6,.92,2),
   (.66,.67,1),(.69,.7,3),(.92,.62,1),(.96,.67,2),(1,.61,2),(1.03,.23,2)]
 # Stop at the break of slope. No inner rings or central fan on the plateau.
 profile=[row for row in profile if row[1]>.32]
 layers=len(profile)
 def bedding(px,py,weight=0):
  # A continuous height field shared by the lip and the table.
  dx=px-x;dy=py-y
  along=(cos(theta)*dx+sin(theta)*dy)/rx
  across=(-sin(theta)*dx+cos(theta)*dy)/ry
  return h*((.10-.054*style)*along+.048*across+
            weight*.032*noise.noise(V((px*.042,py*.042,seed)))+
            weight*.006*noise.noise(V((px*.137,py*.137,seed+17))))
 v=[];f=[];ids=[]
 for j in range(n):
  a=j*2*pi/n;u=cos(a);w=sin(a);p=V((2.05*u,2.05*w,seed))
  fracture=noise.fractal(p,1.28,2,3)
  r=(1+.165*fracture)/(abs(u)**4+abs(w)**4)**.25
  for k,(z,s,shade) in enumerate(profile):
   # Sample outcrop weathering in space so grooves do not converge on the summit.
   weather=noise.noise(V((u*r*s*4.7,w*r*s*4.7,seed+1.7*z)))
   d=s*(r+.057*weather)
   xx=rx*(u*d+.16*z);yy=ry*w*d
   px=x+xx*cos(theta)-yy*sin(theta);py=y+xx*sin(theta)+yy*cos(theta)
   zz=h*z+bedding(px,py)
   v.append((px,py,zz))
   if k:
    t=j*layers+k;b0=((j+1)%n)*layers+k
    f.append((t-1,b0-1,b0,t));ids.append(shade)
 # Fill the irregular outline with a jittered Cartesian grid. Constrained
 # triangulation reuses the perimeter vertices, including concave inlets.
 rim=[(j+1)*layers-1 for j in range(n)]
 pts=[V(v[j][:2]) for j in rim]
 pitch=max(1.1,rx/35)
 jitter=R.Random(seed+412)
 ring=np.array([v[j][:2] for j in rim])
 low=ring.min(axis=0);high=ring.max(axis=0)
 for px in np.arange(low[0],high[0],pitch):
  for py in np.arange(low[1],high[1],pitch):
   pts.append(V((px+jitter.uniform(-.21,.21)*pitch,py+jitter.uniform(-.21,.21)*pitch)))
 points,_,tris,source,_,_=delaunay_2d_cdt(pts,[],[list(range(n))],1,1e-6)
 remap={}
 def index(t):
  if t not in remap:
   edge=[i for i in source[t] if i<n]
   if edge:remap[t]=rim[edge[0]]
   else:
    px,py=points[t];remap[t]=len(v)
    gap=float(np.min(np.sum((ring-[px,py])**2,axis=1)))**.5
    weight=min(1,max(0,(gap-1.6*pitch)/max(pitch*2,h*.12)))
    v.append((px,py,h*profile[-1][0]+bedding(px,py,weight)))
  return remap[t]
 side_count=len(f)
 for tri in tris:
  f.append(tuple(index(t) for t in tri));ids.append(2)
 assert len(tris)==2*(len(v)-n*layers)+n-2,seed
 o=mesh('Sandstone escarpment',v,f,(0,0,0),beds[0])
 for ma in beds[1:4]:o.data.materials.append(ma)
 for p,i in zip(o.data.polygons,ids):
  p.material_index=i;p.use_smooth=True
  if p.index>=side_count:assert p.normal.z>.85,(seed,p.normal.z)
 # Smooth along each ledge but retain sharp changes between strata.
 for e in o.data.edges:
  a,b0=e.vertices
  if max(a,b0)<n*layers and a%layers==b0%layers:e.use_edge_sharp=True
for i,(x,y,rx,ry,h,a) in enumerate([
 (-215,76,68,33,42,1.14),(-163,120,49,29,25,.84),
 (-73,229,82,36,40,.13),(12,231,42,25,24,-.28),
 (149,187,77,35,33,-.78),(236,80,74,36,43,1.19),
 (181,-33,55,26,21,.85),(49,-136,97,42,49,-.24),
 (-54,-124,47,25,23,.44),(-173,-104,65,33,38,.84)]):
 bluff(x,y,rx,ry,h,a,7.66*i)
 for j in range(3):
  dist=geo.uniform(-.8,.8)*rx
  t=geo.uniform(.72,.97)
  bluff(x*t+dist*cos(a),54+(y-54)*t+dist*sin(a),geo.uniform(14,31),geo.uniform(7,18),geo.uniform(.17,.46)*h,a+geo.uniform(-.45,.45),32+i*4+j)
# Broken iron-rich bedrock exposed on steep faces, paler scree on low slopes.
def range_surface():
 ma=mat('Divide | Ironstone and scree',(.24,.105,.067))
 t=ma.node_tree;p=t.nodes.get('Principled BSDF')
 g=node(t,'NewGeometry')
 normal=node(t,'SeparateXYZ');link(t,g.outputs['Normal'],normal.inputs[0])
 rock=tex(t,(1,1,.48),.14,6)
 weather=tex(t,(1,1,1),.034,4)
 gravel=tex(t,(1,1,1),2.4,4)
 slope=mix(t,.32,normal.outputs[2],rock)
 dust=ramp(t,slope,.651,.819,(0,0,0),(1,1,1))
 cliff=ramp(t,weather,.29,.68,(.063,.028,.025),(.275,.108,.06))
 debris=ramp(t,weather,.26,.74,(.187,.076,.053),(.47,.227,.118))
 base=mix(t,dust,cliff,debris)
 # Irregular seams break across the rock face and fade into softer slopes.
 warp=node(t,'VectorMath');warp.operation='MULTIPLY_ADD'
 link(t,rock,warp.inputs[0]);warp.inputs[1].default_value=(1.18,.81,1.24);link(t,g.outputs['Position'],warp.inputs[2])
 grain=node(t,'VectorMath');grain.operation='MULTIPLY'
 link(t,warp.outputs[0],grain.inputs[0]);grain.inputs[1].default_value=(1.26,1.38,.49)
 seam=node(t,'TexNoise');seam.inputs['Scale'].default_value=.57;seam.inputs['Detail'].default_value=5
 link(t,grain.outputs[0],seam.inputs[0])
 joints=ramp(t,seam.outputs[0],.34,.55,(.24,.21,.19),(1,1,1))
 detail=mix(t,.46,rock,gravel)
 tone=ramp(t,detail,.39,.61,(.33,.28,.24),(1.57,1.53,1.46))
 base=mix(t,.85,base,tone,'MULTIPLY')
 link(t,mix(t,mix(t,dust,(.75,)*3,(.09,)*3),base,joints,'MULTIPLY'),p.inputs[0])
 bump=node(t,'Bump');bump.inputs['Distance'].default_value=.48;bump.inputs['Strength'].default_value=.77
 link(t,mix(t,.46,detail,joints,'MULTIPLY'),bump.inputs['Height'])
 link(t,bump.outputs[0],p.inputs['Normal']);p.inputs['Roughness'].default_value=.88
 return ma
divide=range_surface()
# Muted violet rock behind the warm foothills, with some light in the shadows.
distant=divide.copy();distant.name='High country | Dust haze'
t=distant.node_tree;p=t.nodes.get('Principled BSDF')
link(t,mix(t,.48,p.inputs[0].links[0].from_socket,(.174,.161,.235)),p.inputs[0])
p.inputs['Emission Color'].default_value=(.065,.067,.116,1)
# Keep the low passes. Carve branching gullies down both flanks of each ridge.
for i,(x,y,a,L,W,H) in enumerate([(-331,7,1.34,415,108,62),(54,361,.19,480,92,76),
 (341,96,1.86,423,117,67),(7,-274,-.16,447,98,58),
 (-526,38,1.44,672,201,140),(63,549,.11,771,182,122),
 (538,88,1.74,695,196,144),(12,-474,-.12,723,184,136)]):
 far=i>=4
 rows,cols=(405,89) if far else (605,125)
 u,w=np.meshgrid(np.linspace(-1,1,rows),np.linspace(-1,1,cols),indexing='ij')
 along=u*L;across=w*W
 z=np.empty_like(u)
 for j,k in np.ndindex(z.shape):
  p=V((u[j,k]*3.6,w[j,k]*.78,i*5.11))
  crest=.51+.42*noise.fractal(p,1,2,5)+.145*noise.ridged_multi_fractal(p*2.7,1,2,5,1,2)
  offset=w[j,k]+.35*noise.noise(p*.91)
  z[j,k]=H*max(0,1-abs(offset))**1.4*crest*min(1,5*(1-abs(u[j,k])))
 if far:
  # Broad saddles between distant summits preserve gaps in the skyline.
  z*=1+.17*np.sin(11*u+i)+.095*np.sin(21*u-2*i)
 bend=along+10*field(along,across,28,340+i)+2.1*field(along,across,8,350+i)
 cuts=abs(field(bend,across*.33,12,360+i))
 spurs=abs(field(bend,across*.46,5,370+i))
 z+=smoothstep(z/16)*(9*(cuts-.34)+4.2*(spurs-.34)+1.25*field(along,across,2.8,380+i))
 z-=4
 # Smooth the crest transitions without losing the smaller tributaries.
 z[1:-1,1:-1]=.6*z[1:-1,1:-1]+.1*(z[2:,1:-1]+z[:-2,1:-1]+z[1:-1,2:]+z[1:-1,:-2])
 verts=np.stack((x+along*cos(a)-across*sin(a),y+along*sin(a)+across*cos(a),z),axis=-1)
 faces=[(r,r+cols,r+cols+1,r+1) for r in range((rows-1)*cols) if (r+1)%cols]
 o=mesh('High country' if far else 'Distant divide',verts.reshape(-1,3).tolist(),faces,(0,0,0),distant if far else divide)
 o.data.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
 assert o.data.polygons[0].normal.z>0
 if i==2:
  summit=verts[rows//3:2*rows//3]
  peak=V(summit.reshape(-1,3)[summit[:,:,2].argmax()])
def ground(x,y):
 i=gy.searchsorted(y)-1;j=grid.searchsorted(x)-1
 u=(x-grid[j])/(grid[j+1]-grid[j]);v=(y-gy[i])/(gy[i+1]-gy[i]);k=i*N+j
 return (Z[k]*(1-u)+Z[k+1]*u)*(1-v)+(Z[k+N]*(1-u)+Z[k+N+1]*u)*v
for i in range(900):
 x=rand(-118,118);y=rand(-25,136);r=rand(.08,.75)**2
 cyl((x,y,ground(x,y)),r,r*.74,rock,5,(rand(-.5,.5),rand(-.5,.5),x),r*.56)
group('02   |   Processing works')
aprons=[]
def brand(x,y,z,a,w,h,txt='DIH INDUSTRIES'):
 # Orange three-stripe mark on a recessed petrol enamel field.
 def loc(u,v,t):return x+u*cos(a)+v*sin(a),y+u*sin(a)-v*cos(a),z+t
 box((x,y,z),(w,.108,h),teal,a,.025,'DIH | Enamel panel')
 for j in range(3):
  box(loc(w*(-.447+.046*j),.077,0),(.026*w,.042,h*.59),gold,(0,.23,a))
 label(txt,loc(.072*w,.055,0),h*.73,iv,a,(w*.835,h*.92))
# Opaque back-painted glass. The highlight falls across the upper sash.
def glazing(name,lo,hi):
 g=mat(name,hi,metal=.32)
 t=g.node_tree;p=t.nodes.get('Principled BSDF')
 p.inputs['Roughness'].default_value=.21
 v=node(t,'SeparateXYZ');link(t,node(t,'TexCoord').outputs['Generated'],v.inputs[0])
 # Opaque sky reflection with vertical wash marks and dust along the lower seal.
 c=ramp(t,v.outputs[2],.10,.94,lo,hi)
 streak=tex(t,(19,19,1.15),1,4)
 haze=tex(t,(3,3,4),1,5)
 film=mix(t,.38,streak,haze)
 dust=ramp(t,film,.44,.68,(0,0,0),(.15,.15,.15))
 lip=ramp(t,v.outputs[2],.01,.155,(.24,.24,.24),(0,0,0))
 mask=mix(t,1,dust,lip,'ADD')
 c=mix(t,mask,c,(.23,.175,.125))
 link(t,mix(t,mask,(.19,.19,.19),(.75,.75,.75)),p.inputs['Roughness'])
 link(t,c,p.inputs[0]);link(t,c,p.inputs['Emission Color'])
 p.inputs['Emission Strength'].default_value=.25
 return g
panes=[glazing('Smoked sky',(.008,.023,.029),(.135,.285,.31)),
       glazing('Dust veil',(.023,.039,.045),(.245,.34,.34)),
       glazing('Amber shade',(.052,.033,.018),(.53,.32,.14))]
sash_parts={}
def wall(x,y,w,h,a,mark,turn=False):
 def q(u,d,z):return (x+u*cos(a)+d*sin(a),y+u*sin(a)-d*cos(a),z)
 def piece(u,z,l,k,ma,d=.08,depth=.15):box(q(u,d,z),(l,depth,k),ma,a)
 cnt=round(w/3.72) if turn else int(w/3.7)
 door=None
 if x==-4.75:door=-3.6
 elif y==40.6:door=3.5*w/cnt
 elif abs(y-4)<.01 and w>20:door=2*w/cnt
 elif abs(y-96.65)<.01 and w>30:door=13.37
 def cladding(u,z,length,height,ma,d=.08):
  # Leave a pocket through the finish layers, retaining the solid shell.
  left,right=u-length/2,u+length/2
  if door is None or left>=door+.81 or right<=door-.81:
   piece(u,z,length,height,ma,d)
   return
  lo,hi=max(left,door-.81),min(right,door+.81)
  if lo>left:piece((left+lo)/2,z,lo-left,height,ma,d)
  if hi<right:piece((hi+right)/2,z,right-hi,height,ma,d)
  ceiling=z+height/2
  if ceiling>3.33:piece((lo+hi)/2,(3.33+ceiling)/2,hi-lo,ceiling-3.33,ma,d)
 cladding(0,1.1,w,3.7,grey)
 piece(0,h*.65,w,h*.24,teal)
 piece(0,h*.83,w,h*.08,ink)
 if not turn:
  piece(0,h-.32,w+.5,.68,steel,.16,.42)
  piece(0,h-1,w,.34,red)
 def sash(u,z,width,height,index,high=False):
  # Local -Y faces outside. Reuse frame parts across identical bays.
  root=obj('Clerestory' if high else 'Workshop window',None,q(u,.145 if high else .24,z),None,(0,0,a))
  def trim(name,x,z,w,h,d,t,ma):
   key=(name,round(w,5),round(h,5),t,ma.name)
   pos=(x,-d,z)
   if key in sash_parts:part=obj(name,sash_parts[key],pos,None)
   else:
    part=box(pos,(w,t,h),ma,n=name)
    sash_parts[key]=part.data
   part.parent=root
  half=height/2
  count=2 if high or width<2.6 else 3
  step=(width-.08)/count
  trim('Rubber liner',0,0,width,height,.01,.17,ink)
  for k in range(count):
   mid=(k-(count-1)/2)*step
   glass=panes[int((index+k*3)%7 in (1,4))]
   trim('Glazing',mid,0,step-.098,height-.19,.116,.04,glass)
  for k in range(count+1):
   trim('Glazing bar',(k-count/2)*step,0,.074,height-.12,.138,.113,steel)
  for side in (-1,1):
   trim('Frame rail',0,side*(half-.034),width,.068,.13,.14,steel)
  if high:
   trim('Flashing',0,half+.014,width+.035,.045,.142,.31,teal)
   trim('Drip sill',0,-half,width+.035,.062,.147,.342,steel)
   if height>1:
    trim('Transom',0,height*.22,width-.08,.058,.177,.072,steel)
  else:
   trim('Transom',0,height*.21,width,.083,.174,.09,steel)
   trim('Cast sill',0,-half-.015,width+.17,.12,.23,.56,iv)
   trim('Hood',0,half+.012,width+.19,.1,.27,.71,teal)
   trim('Folded edge',0,half-.048,width+.19,.045,.604,.044,steel)
   # Slats sit between the side rails and above the crossbar.
   for k in range(3):
    trim('Sun blade',0,height*(.286+.067*k),width-.14,.03,.204,.079,grey)
   for side in (-1,1):
    trim('Hood return',side*(width/2+.06),half-.079,.04,.09,.325,.51,teal)
    trim('Weep slot',side*width*.35,-half+.037,.11,.022,.204,.014,ink)
 for j in range(cnt):
  l=w/cnt;u=-w/2+l*(j+.5)
  sash(u,h*.83,l-.29,h*.066,j+round(x+y),True)
  piece(u,h*.65,l-.05,h*.23,teal,.165)
  piece(u-l/2,h*.51,.24,h*.96,iv,.26,.54)
  cladding(u,h*.23,l-.07,h*.44,iv,.12)
  for k in range(3):piece(u+l*(k-1)*.16,h*.655,.052,h*.21,steel,.25)
  if j%3==0:cladding(u,2.45,l-.18,.42,red,.21)
 # Staff entry, inspection glazing and louvered mechanical bays.
 def entry(u,code):
  # Include the canopy, braces and reader in the clear span.
  gap=min(abs(u-(-w/2+j*w/cnt)) for j in range(cnt+1))-.12-1.365
  assert gap>.1,(code,gap)
  print('Entry clearance',code,round(gap,3))
  foot=.69
  for i in range(4):
   level=foot-i*.18
   # Seat the landing in the shell, including below the recessed doorway.
   # Butt successive risers together without overlapping their side faces.
   front=1.62+i*.36
   back=front-.36 if i else -.05
   piece(u,(level-.84)/2,2.36,level+.84,grey,(front+back)/2,front-back)
   piece(u,level,2.31,.038,steel,(front+back)/2,front-back-.01)
   piece(u,level+.021,2.27,.025,gold,1.53+i*.36,.13)
  # Leaf face at 82 mm, set 113 mm behind the concrete face.
  piece(u,foot+1.29,1.63,2.62,ink,.026,.044)
  for side in (-1,1):piece(u+side*.782,foot+1.25,.126,2.54,steel,.146,.224)
  piece(u,foot+2.59,1.69,.14,steel,.146,.224)
  piece(u,foot+1.26,1.41,2.48,teal,.062,.04)
  piece(u,foot+.22,1.34,.33,steel,.096,.032)
  # One pressed vision panel with a rolled lip, sloping reveal and rubber seal.
  profile=[(.47,.395,.077,.079),(.466,.391,.073,.091),
           (.456,.381,.063,.102),(.438,.363,.052,.102),
           (.418,.343,.039,.091),(.405,.33,.032,.091),(.402,.327,.029,.085)]
  verts=[]
  for w0,h0,r,d in profile:
   for k in range(4):
    for step in range(7):
     theta=(k+step/6)*pi/2
     verts.append(((w0-r)*(1 if k in (0,3) else -1)+r*cos(theta),
                   -d,(h0-r)*(1 if k<2 else -1)+r*sin(theta)))
  n=28
  faces=[(i+t,i+(t+1)%n,i+n+(t+1)%n,i+n+t)
         for i in range(0,len(verts)-n,n) for t in range(n)]
  faces.append(tuple(range(len(verts)-n,len(verts))))
  port=mesh('Entry | Recessed vision panel',verts,faces,q(u,0,foot+1.89),steel,(0,0,a))
  port.data.materials.append(ink)
  port.data.materials.append(panes[1])
  for face in port.data.polygons:
   face.material_index=2 if face.index==len(faces)-1 else int(face.index>=4*n)
  piece(u+.49,foot+1.06,.112,.47,steel,.117,.076)
  piece(u+.4,foot+1.08,.31,.056,gold,.182,.068)
  for k in [.35,1.2,2.16]:piece(u-.713,foot+k,.06,.145,iv,.109,.066)
  piece(u,foot+2.98,2.73,.16,red,1.05,1.72)
  piece(u,foot+2.86,1.36,.085,lit,1.38,.18)
  light=b.data.lights.new('Entry light','AREA')
  light.shape='RECTANGLE';light.size=1.35;light.size_y=.19
  light.energy=28;light.color=(.65,.91,1)
  obj('Entry light',light,q(u,1.38,foot+2.795),None,(0,0,a))
  for t in [-1,1]:
   piece(u+1.15*t,foot+2.32,.16,.28,steel,.206,.094)
   pipe(q(u+1.15*t,.226,foot+2.32),q(u+1.15*t,1.65,foot+2.93),.044,steel)
  piece(u,foot+3.6,2.51,.61,steel,.345,.42)
  brand(*q(u,.616,foot+3.6),a,2.4,.53,code)
  reader=obj(code+' | Card reader',None,q(u+1.11,.19,foot+1.21),None,(0,0,a))
  def plate(name,d,z,w,t,h,ma,r):
   box((0,-d,z),(w,t,h),ma,0,r,name).parent=reader
  plate('Mount',.029,0,.224,.084,.36,steel,.014)
  plate('Bezel',.084,0,.202,.052,.336,teal,.016)
  plate('Tap surface',.109,-.006,.169,.012,.275,ink,.005)
  plate('Status',.117,.096,.111,.006,.017,lit,.002)
  plate('Card',.117,-.026,.094,.006,.061,iv,.002)
  plate('Stripe',.121,-.013,.096,.003,.012,ink,.001)
 def window(u,z,width,height,j):
  sash(u,z,width,height,j+round(x+y))
 def grille(u,z,width):
  # Closed recessed casing. Shared corner vertices keep jambs and rails flush.
  outer=width/2
  opening=outer-.13
  verts=[]
  for half,high,depth in [(outer,.86,.135),(outer,.86,.74),
                          (opening,.74,.74),(opening,.74,.45)]:
   verts.extend((sx*half,-depth,sz*high) for sx,sz in [(-1,-1),(1,-1),(1,1),(-1,1)])
  faces=[(3,2,1,0)]
  for start in (0,4,8):
   for t in range(4):
    p=start+t;r=start+(t+1)%4
    faces.append((p,r,r+4,p+4))
  faces.append((12,13,14,15))
  casing=mesh('Vent | Folded housing',verts,faces,q(u,0,z),steel,(0,0,a))
  casing.data.materials.append(ink)
  casing.data.polygons[-1].material_index=1
  for k in range(9):
   box(q(u,.58,z+(k-4)*.157),(2*opening+.012,.231,.054),grey,(.46,0,a))
  # Flush side edges, with drip lips projecting forward only.
  piece(u,z+.8,width,.12,steel,.795,.11)
  piece(u,z,.074,1.49,steel,.702,.092)
  piece(u,z-.8,width,.12,teal,.77,.06)
  piece(u,z+.8,width-.12,.046,red,.866,.036)
  for side in (-1,1):
   edge=u+side*(outer-.065)
   for t in (-.64,0,.64):pipe(q(edge,.73,z+t),q(edge,.78,z+t),.036,iv)
 if x==-4.75:
  entry(door,'OPS  07')
  for j in range(5):
   u=(j-2)*3.6
   # Reserve the first 1.4 m of each return for the rainwater stack.
   if j==0:grille(-6.67,7.74,1.68)
   elif j==4:grille(u,7.74,2.55)
   else:window(u,7.74,3.23,2.02,j)
   if j in (2,3):window(u,2.93,3.12,1.57,j)
 elif y==60 and x>0:
  for u in (-9.45,-5.67,5.67):window(u,7.74,3.34,2.02,int(abs(u)))
  window(8.86,7.74,1.84,2.02,9)
  grille(-9.45,3.31,2.84)
 elif y==40.6:
  entry(door,'STAFF  07')
  grille(20.65,6.63,2.52)
  window(-14.8,7.74,2.87,2.02,1)
 elif abs(y-4)<.01 and w>20:
  entry(door,'STAFF  01')
  grille(-door,3.35,2.95)
 elif abs(y-96.65)<.01 and w>30:
  entry(door,'STAFF  03')
  for u in [-13.37,-9.55]:window(u,4.25,3.36,1.9,1)
  grille(9.55,3.28,2.65)
 elif x==-27.15:
  grille(-w*.36,5.75,2.41)
 elif w>13:
  for j in [0,cnt-1]:
   u=-w/2+(j+.5)*w/cnt
   if j==0:grille(u,h*.31,min(2.66,w/cnt-.61))
   else:window(u,h*.31,w/cnt-.47,1.7,j)
 if mark:
  # Size narrow loading bays for vehicles independently of wall height.
  span=w*.30
  top=h*.522
  if top>span*.86:
   span=6.7 if y==60 else max(span,8.4)
   top=min(top,span*.79)
  frame=span+max(.94,w*.05)
  aprons.append((x,y,a,frame/2+.85))
  piece(0,(top+.74)/2,frame,top+.74,steel,.47,.4)
  piece(0,(top-1)/2,span,top+1,ink,.70)
  rows=m.ceil((top+1)/.45)
  pitch=(top+1)/rows
  for j in range(rows):
   z=top-(j+.5)*pitch
   piece(0,z,span,pitch-.013,grey,.81)
   piece(0,z+.14,span-.08,.043,steel,.895,.04)
   if j==rows//3:
    for k in (-1,0,1):
     piece(k*span*.28,z,span*.218,.33,steel,.92,.09)
     piece(k*span*.28,z,span*.196,.24,panes[0],.97,.03)
  for side in (-1,1):
   edge=side*span/2
   piece(edge,top/2,.2,top+.36,steel,.87,.37)
   for k in range(5):piece(edge,.5+k*.44,.17,.22,gold,1.07,.04)
   piece(edge*.91,top/2,.08,top,steel,.92,.08)
  piece(0,.18,span,.26,steel,.92,.13)
  piece(0,.32,span,.05,red,.92,.12)
  piece(span/2+.26,1.54,.31,.59,teal,.79,.31)
  for k,ma in enumerate((red,gold,lit)):piece(span/2+.26,1.39+.15*k,.12,.075,ma,.97,.075)
  piece(0,top+.33,frame+.12,.26,lit,.81)
  piece(0,top+.78,frame+.56,.38,red,1,2.1)
  piece(0,h*.672,w*.253,h*.147,teal,.64,.21)
  label(mark,q(0,.746,h*.655),h*.086,iv,a,(w*.253,h*.096))
  brand(*q(0,.806,h*.717),a,min(w*.247,h*.43),h*.046)
def outline(d):
 return [(-27.15-d,40.6-d),(17.95+d,40.6-d),(17.95+d,60+d),
         (-4.75+d,60+d),(-4.75+d,78+d),(-27.15-d,78+d)]
def footprint(n,offset,bottom,top,ma):
 v=[(x,y,z) for z in (bottom,top) for x,y in outline(offset)]
 f=[tuple(reversed(range(6))),tuple(range(6,12))]+[(i,(i+1)%6,6+(i+1)%6,6+i) for i in range(6)]
 mesh(n,v,f,(0,0,0),ma)
def trim(n,inner,outer,z,h,ma):
 v=[(x,y,k) for offset,k in [(inner,z),(outer,z),(outer,z+h),(inner,z+h)] for x,y in outline(offset)]
 f=[]
 for a in range(4):
  for i in range(6):
   j=(i+1)%6;k=(a+1)%4
   f.append((6*a+i,6*k+i,6*k+j,6*a+j))
 mesh(n,v,f,(0,0,0),ma)
def plant(x,y,w,d,h,n):
 if x==-4.6:
  footprint('07 | Main works',0,-.9,h,iv)
  footprint('07 | Continuous deck',.35,h-.14,h+.14,grey)
  trim('07 | Coping',-.08,.26,h+.13,.31,steel)
  trim('07 | Eaves',.01,.405,h-.66,.7,steel)
  trim('07 | Oxide ribbon',.02,.18,h-1.17,.34,red)
  # Single exposed perimeter. Keep both west bays, with only one in the courtyard.
  wall(x,40.6,w,h,0,n,True)
  wall(17.95,y,d,h,pi/2,n,True)
  wall(6.6,60,22.7,h,pi,n,True)
  wall(-4.75,69,18,h,pi/2,'',True)
  wall(-15.95,78,22.4,h,pi,'07',True)
  wall(-27.15,69,18,h,-pi/2,'07',True)
  wall(-27.15,y,d,h,-pi/2,n,True)
  # Inside pier and downpipe from the scupper to the drain.
  box((-4.46,60.29,9.82),(.73,.73,19.74),iv,bev=.04)
  box((-3.91,60.84,19.57),(.74,.74,.72),steel,bev=.06)
  cyl((-3.91,60.84,9.72),.185,19.53,steel,24)
  for k in range(7):
   cyl((-3.91,60.84,1+3*k),.224,.12,red)
   pipe((-4.21,60.54,1+3*k),(-3.91,60.84,1+3*k),.052,steel)
  box((-3.91,60.84,.07),(.73,.73,1.18),grey,bev=.07)
  # The roof joints follow one grid across both arms.
  for u in np.arange(-26.65,17.95,3.2):
   length=37.4 if u<-4.75 else 19.4
   box((u,40.6+length/2,h+.152),(.038,length,.025),steel)
  for v in np.arange(41.1,78,4):
   length=45.1 if v<60 else 22.4
   box((-27.15+length/2,v,h+.15),(length,.04,.022),steel)
 elif x!=-15.95:
  box((x,y,h/2-.45),(w,d,h+.9),iv,bev=.12)
  for i in range(4):
   a=i*pi/2;r=(w if i%2 else d)/2
   wall(x+sin(a)*r,y-cos(a)*r,d if i%2 else w,h,a,n if (w if i%2==0 else d)>17 else '')
  box((x,y,h),(w+.7,d+.7,.28),grey)
plant(-4.6,50.3,45.1,19.4,20.15,'H / 07')
plant(-15.95,69,22.4,18,20.15,'07')
plant(4.65,-2.8,21.3,13.6,10.3,'01')
plant(-.3,106.8,38.2,20.3,13,'03')

# Ground pump bank to three tank nozzles. Sweep tangent quarter bends.
def runpipe(points,r,ma):
 pts=[V(v) for v in points];path=[pts[0]]
 for prev,p,nxt in zip(pts,pts[1:],pts[2:]):
  u=(p-prev).normalized();w=(nxt-p).normalized();rr=min(1.05,(p-prev).length*.44,(nxt-p).length*.44)
  for i in range(10):
   a=i*pi/18;path.append(p-rr*u*(1-sin(a))+rr*w*(1-cos(a)))
 path.append(pts[-1])
 d=b.data.curves.new('Schedule 40','CURVE');d.dimensions='3D';d.bevel_depth=r;d.bevel_resolution=4;d.use_fill_caps=True
 sp=d.splines.new('POLY');sp.points.add(len(path)-1)
 for p,q in zip(sp.points,path):p.co=(*q,1)
 obj('Transfer line',d,(0,0,0),ma)
fastener=mat('Pipework | Aged zinc',(.135,.112,.084),(.46,.424,.335),12,.62)
surface(fastener)
def flange(x,y,z):
 for q in [-.115,.115]:pipe((x,y+q-.086,z),(x,y+q+.086,z),.61,steel)
 pipe((x,y-.035,z),(x,y+.035,z),.52,red)
 for j in range(8):
  u=x+.534*cos(j*pi/4);w=z+.534*sin(j*pi/4)
  cyl((u,y,w),.034,.41,steel,12,(pi/2,0,0))
  for side in (-1,1):
   cyl((u,y+side*.207,w),.065,.014,steel,20,(pi/2,0,0))
   cyl((u,y+side*.235,w),.054,.046,fastener,6,(pi/2,0,0))
def handwheel(x,y,z,r):
 # A closed tube with shared vertices across both seams.
 n,m=64,12
 verts=[];faces=[]
 for i in range(n):
  a=2*pi*i/n
  for k in range(m):
   t=2*pi*k/m
   rho=r+.043*cos(t)
   verts.append((rho*cos(a),rho*sin(a),.043*sin(t)))
   u=i*m;v=((i+1)%n)*m;w=(k+1)%m
   faces.append((u+k,v+k,v+w,u+w))
 rim=mesh('Valve | Continuous rim',verts,faces,(x,y,z),red)
 for face in rim.data.polygons:face.use_smooth=True
 for i in range(4):
  a=i*pi/2
  pipe((x+.08*cos(a),y+.08*sin(a),z-.026),(x+r*cos(a),y+r*sin(a),z),.033,red)
 cyl((x,y,z-.036),.114,.127,red)
 cyl((x,y,z+.035),.083,.019,steel)
 cyl((x,y,z+.066),.058,.052,fastener,6)
 cyl((x,y,z-.492),.145,.074,steel)
 cyl((x,y,z-.435),.105,.055,fastener,8)
 cyl((x,y,z-.60),.256,.075,steel)
 for i in range(4):
  a=(i+.5)*pi/2
  cyl((x+.208*cos(a),y+.208*sin(a),z-.545),.029,.041,fastener,6)
# Tank 12 feeds the common suction header. The last takeoff is an elbow.
pump_z=2.33
feed_y=35.68
pump_y=37.47
assert feed_y-.53 > 30+3.5*(sin(.48)+cos(.48))
box((-23.38,37.55,.32),(8.85,5.6,1.2),grey,bev=.15)
runpipe([(-26.68,31.95,9.62),(-26.68,feed_y,9.62),(-26.68,feed_y,pump_z),
         (-21,feed_y,pump_z),(-21,pump_y-.59,pump_z)],.46,steel)
flange(-26.68,32.77,9.62)
for h in [3.85,6.7,8.1]:
 cyl((-26.68,feed_y,h),.53,.19,red)
 box((-26.68,33.93,h),(.28,3.51,.16),steel)
for x in [-25,-23]:
 pipe((x,feed_y,pump_z),(x,pump_y-.59,pump_z),.46,steel)
 pipe((x-.55,feed_y,pump_z),(x+.55,feed_y,pump_z),.51,teal)
for x in [-24,-22.25]:
 box((x,feed_y,1.42),(.32,.6,1.03),steel)
 box((x,feed_y,.99),(.72,.91,.15),rust)
 box((x,feed_y,1.84),(.58,1,.16),teal)
for j,x in enumerate([-25,-23,-21]):
 u=x+5;z=22.25
 runpipe([(x,pump_y+.58,pump_z),(x,39.35,pump_z),(x,39.35,z),(x,47.3-j*1.56,z),(u,47.3-j*1.56,z),(u,58.5,z)],.41,steel)
 for y in [50.45,54.8,62.4-m.sqrt(36-(u+18.15)**2)-.24]:flange(u,y,z)
 for h in range(4,22,4):
  cyl((x,39.35,h),.475,.24,red)
  box((x,40.06,h),(.4,.99,.21),steel)
 for y in [41,43]:cyl((x,y,z),.46,.22,red,32,(pi/2,0,0))
 for y in [48.8,53.5]:
  box((u,y,21.06),(.28,.33,1.58),steel)
  box((u,y,20.42),(1,.64,.2),red)
  box((u,y,21.78),(1,.38,.2),steel)
 cyl((u,52,z+.65),.22,.67,red)
 cyl((u,52,z+1.16),.071,.73,steel)
 handwheel(u,52,z+1.5,.56)
 # Inline pump with vertical drive. The skid carries both casing feet.
 box((x,pump_y,1.21),(1.64,2.4,.59),steel,bev=.09)
 for y in [pump_y-.41,pump_y+.41]:
  box((x,y,1.68),(1.24,.27,.38),teal,bev=.04)
  for side in [-.69,.69]:cyl((x+side,y,1.55),.066,.11,fastener,6)
 pipe((x,pump_y-.73,pump_z),(x,pump_y+.73,pump_z),.69,teal)
 for y in [pump_y-1.02,pump_y+1.02]:flange(x,y,pump_z)
 for y in [pump_y-.64,pump_y+.64]:pipe((x,y-.052,pump_z),(x,y+.052,pump_z),.737,steel)
 cyl((x,pump_y,pump_z+.63),.45,.54,steel)
 cyl((x,pump_y,pump_z+.92),.67,.15,red)
 cyl((x,pump_y,pump_z+1.62),.52,1.31,teal)
 for k in range(18):
  a=k*pi/9
  box((x+.55*cos(a),pump_y+.55*sin(a),pump_z+1.63),(.12,.046,1.09),steel,a)
 cyl((x,pump_y,pump_z+2.32),.62,.18,steel)
 box((x,pump_y-.59,pump_z+1.63),(.86,.27,.51),teal,bev=.04)
 brand(x,pump_y-.76,pump_z+1.63,0,.76,.33,'DIH')
# Down-facing service light under the plant fascia.
for x in [-24,-22]:
 box((x,39.88,6.05),(.98,.93,.22),steel,bev=.04)
 box((x,39.82,5.92),(.88,.54,.06),lit)
worklight=b.data.lights.new('Pump maintenance','AREA')
worklight.shape='RECTANGLE';worklight.size=5.6;worklight.size_y=.55
worklight.energy=320;worklight.color=(.72,.9,1)
obj('Pump maintenance',worklight,(-23,39.76,5.86),None,(-.52,0,0))
for y in [41.2,43.36]:
 box((-23,y,21.74),(5.9,.3,.22),steel)
 for x in [-25.55,-20.45]:box((x,y,20.98),(.28,.28,1.46),steel)
# Roof decks and fan banks. Reserve the full flashing footprint plus service access.
tanks=[(-18.15,62.4,6),(6.98,50.54,6)]
# Each fan has a centre, quarter-turns toward its service aisle and casing scale.
roofs=[
 (-4.6,50.3,45.1,19.4,20.15,[(-5.5,44.3,0,1)]),
 (-15.95,69,22.4,18,20.15,[(-14,72,0,1),(-10,72,0,1)]),
 # 01 | Twin extractors at the west end and a small independent exhaust.
 (4.65,-2.8,21.3,13.6,10.3,[(.6,-5.4,1,1),(.6,-1,1,1),(10.5,.2,0,.68)]),
 # 03 | Main bank behind the bays, auxiliary pair and a remote east exhaust.
 (-.3,106.8,38.2,20.3,13,[(-13,111,0,1),(-8.6,111,0,1),
                          (4,101.1,1,.77),(4,104.7,1,.77),(13.2,109.6,1,1)])]
for x,y,w,d,h,units in roofs:
 if h!=20.15:
  for t in np.arange(-w/2+.5,w/2,3.2):
   box((x+t,y,h+.152),(.038,d,.025),steel)
  for t in np.arange(-d/2+.5,d/2,4):
   box((x,y+t,h+.15),(w,.04,.022),steel)
  for s in [-1,1]:
   box((x+s*w*.5,y,h+.25),(.29,d+.4,.43),steel)
   box((x,y+s*d*.5,h+.25),(w+.4,.29,.43),steel)
group('02A | Rooftop ventilation')
def fan_unit():
 # Raised roof penetration, flashing and isolation joint.
 box((0,0,.03),(2.94,2.94,.09),steel,bev=.025,n='Roof flashing')
 box((0,0,.17),(2.32,2.32,.22),grey,bev=.035,n='Return air curb')
 box((0,0,.285),(2.45,2.45,.08),ink,bev=.015)
 box((0,0,.35),(2.66,2.66,.09),steel,bev=.022)
 for x in (-1.34,1.34):
  for y in (-1.34,1.34):cyl((x,y,.09),.05,.04,grey,6)
 # Square casing folds into a circular throat. Keep the annular deck open.
 def profile(name,levels,ma):
  verts=[];faces=[];n=64
  for k,(r,z) in enumerate(levels):
   for i in range(n):
    a=i*2*pi/n;c=cos(a);t=sin(a)
    d=r if r>0 else -r/max(abs(c),abs(t))
    verts.append((d*c,d*t,z))
    p=k*n+i;q=k*n+(i+1)%n
    if k:faces.append((p-n,q-n,q,p))
  return mesh(name,verts,faces,(0,0,0),ma)
 profile('Folded cabinet',[(-1.28,.38),(-1.28,1.13),(-1.31,1.13),(-1.31,1.18),(-1.29,1.2),(1,1.2),(1,.49)],grey)
 profile('Fan seat',[(1.1,1.19),(1.1,1.23),(1.08,1.25),(.965,1.25),(.95,1.23),(.95,.48)],steel)
 cyl((0,0,.51),1.02,.06,ink,64)
 cyl((0,0,.755),.21,.43,steel)
 cyl((0,0,.98),.175,.055,grey)
 for i in range(7):
  a=2*pi*i/7
  box((.53*cos(a),.53*sin(a),.88),(.73,.31,.048),grey,(.44,0,a+.15),.02,'Pitched impeller')
 for i in range(8):
  a=i*pi/4;c=cos(a);t=sin(a)
  pipe((.095*c,.095*t,1.244),(1.02*c,1.02*t,1.244),.021,steel)
  cyl((1.045*c,1.045*t,1.262),.038,.035,grey,6)
 cyl((0,0,1.243),.115,.052,steel)
 for i in range(1,9):
  r=i*.112
  profile('Welded guard',[(r+.014*cos(j*pi/4),1.275+.014*sin(j*pi/4)) for j in range(9)],grey)
 for side in (-1,1):
  box((0,side*1.284,.757),(2.29,.038,.63),steel,bev=.018)
  box((-.39,side*1.304,.757),(1.43,.018,.55),ink)
  for j in range(5):
   box((-.39,side*1.34,.56+j*.1),(1.41,.115,.025),grey,(-side*.46,0,0),.006)
  box((.745,side*1.312,.757),(.74,.04,.55),teal,bev=.015)
  box((.48,side*1.345,.76),(.044,.04,.17),steel)
  for j in range(3):box((.8+j*.066,side*1.335,.88),(.04,.012,.13),gold,(0,.25,0))
  for u in (-.94,.94):box((side*1.29,u,.75),(.04,.062,.74),steel)
fan_unit()
parts=list(C.objects)
placed=[]
for x,y,w,d,h,units in roofs:
 for u,v,turns,size in units:
  half=1.47*size
  assert abs(u-x)+half+1<w/2 and abs(v-y)+half+1<d/2
  assert all(max(abs(u-a),abs(v-b))>=half+other+1 for a,b,other in placed)
  for a,b0,r in tanks:
   assert m.hypot(max(abs(u-a)-half,0),max(abs(v-b0)-half,0))>=r+1
  root=obj('DIH | Roof fan',None,(u,v,h+.14),None)
  root.rotation_euler.z=turns*pi/2
  root.scale=(size,)*3
  for part in parts:
   o=part
   if placed:
    o=part.copy();C.objects.link(o)
   o.parent=root
  placed.append((u,v,half))
group('02B | Tank farm')
# A single connected shell, with painted and welded bands on its own faces.
def shell(x,y,z,r,h,i,bands):
 n=96
 rings=[0]
 materials=[]
 for lo,hi,ma in sorted(bands):
  assert rings[-1]<=lo<hi<=h
  if lo>rings[-1]:
   rings.append(lo);materials.append(iv)
  rings.append(hi);materials.append(ma)
 if rings[-1]<h:rings.append(h);materials.append(iv)
 verts=[(r*cos(j*2*pi/n),r*sin(j*2*pi/n),level) for level in rings for j in range(n)]
 faces=[(a+j,a+(j+1)%n,a+(j+1)%n+n,a+j+n) for a in range(0,len(verts)-n,n) for j in range(n)]
 faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
 o=mesh('Tank %02d | painted shell'%i,verts,faces,(x,y,z),iv)
 palette=[iv,grey,steel,red,teal]
 for ma in palette[1:]:o.data.materials.append(ma)
 for p in o.data.polygons:
  if p.index<len(faces)-2:
   p.material_index=palette.index(materials[p.index//n]);p.use_smooth=True
  else:p.material_index=2
# Fit the imported separator head to each radius, independently of shell height.
head={}
# Stencil outlines in the same 1.06 x 2.04 cell as the 07 source.
def octagon(x,y,w,h,c):
 return [(x+c,y),(x+w-c,y),(x+w,y+c),(x+w,y+h-c),(x+w-c,y+h),(x+c,y+h),(x,y+h-c),(x,y+c)]
digits={
 '0':[octagon(0,0,1.06,2.04,.19),octagon(.295,.29,.47,1.46,.09)],
 '1':[[(.12,1.48),(.12,1.82),(.46,2.04),(.71,2.04),(.71,.29),(.99,.29),(.99,0),(.09,0),(.09,.29),(.39,.29),(.39,1.66)]],
 '2':[[(0,0),(0,.99),(.18,1.17),(.76,1.17),(.76,1.74),(.3,1.74),(.3,1.48),(0,1.48),(0,1.85),(.19,2.04),(.87,2.04),(1.06,1.85),(1.06,1.05),(.88,.87),(.3,.87),(.3,.3),(1.06,.3),(1.06,0)]],
 '3':[[(0,0),(0,.3),(.76,.3),(.76,.87),(.26,.87),(.26,1.17),(.76,1.17),(.76,1.74),(0,1.74),(0,2.04),(.87,2.04),(1.06,1.85),(1.06,1.15),(.93,1.02),(1.06,.89),(1.06,.19),(.87,0)]],
 '4':[[(.61,0),(.61,.48),(0,.48),(0,.8),(.4,2.04),(.71,2.04),(.32,.78),(.61,.78),(.61,1.29),(.91,1.29),(.91,.78),(1.06,.78),(1.06,.48),(.91,.48),(.91,0)]],
 '5':[[(0,0),(0,.3),(.76,.3),(.76,.87),(0,.87),(0,2.04),(1.06,2.04),(1.06,1.74),(.3,1.74),(.3,1.17),(.87,1.17),(1.06,.98),(1.06,.19),(.87,0)]],
 '6':[[ (0,.19),(0,1.85),(.19,2.04),(.98,2.04),(.98,1.74),(.3,1.74),(.3,1.17),(.87,1.17),(1.06,.98),(1.06,.19),(.87,0),(.19,0)],octagon(.3,.3,.46,.57,.05)],
 '7':[[(.02,2.04),(1.06,2.04),(1.06,1.76),(.54,0),(.19,0),(.72,1.72),(.02,1.72)]],
 '8':[octagon(0,0,1.06,2.04,.19),octagon(.3,.3,.46,.57,.07),octagon(.3,1.17,.46,.57,.07)]}
def stencil(i):
 d=b.data.curves.new('Tank %02d | Stencil'%i,'CURVE')
 d.dimensions='2D';d.fill_mode='BOTH';d.extrude=.02
 for offset,key in zip((-.65,.65),'%02d'%i):
  for loop in digits[key]:
   line=d.splines.new('POLY');line.points.add(len(loop)-1);line.use_cyclic_u=True
   for p,(x,y) in zip(line.points,loop):p.co=(x-.53+offset,y-1.02,0,1)
 d.materials.append(iv)
 return d
def tank(x,y,r,z,h,i):
 scale=r/6
 top=z+h
 color=teal if i%3==0 else red
 bands=[(0,.56*scale,steel)]
 for lo,hi,ma in stripes[1:]:
  if color==teal:ma=red if ma==teal else teal if ma==red else ma
  bands.append((h+(lo-21)*scale,h+(hi-21)*scale,ma))
 for k in range(1,5):
  level=k*(h-5.96*scale)/5
  bands.append((level-.016,level+.016,grey))
 shell(x,y,z,r,h,i,bands)
 root=obj('Tank %02d | Head'%i,None,(x,y,top-21*scale),None)
 root.scale=(scale,)*3
 for name,source in head.items():
  part=source.copy()
  part.name='Tank %02d | %s'%(i,name)
  C.objects.link(part)
  part.location-=V((*tanks[0][:2],20.28))
  part.parent=root
  if name=='plate':
   part.material_slots[0].link='OBJECT'
   part.material_slots[0].material=color
 number=stencil(i)
 for a in (0,-pi/2,pi/2,pi):
  obj('Tank %02d | ID'%i,number,(6.056*sin(a),-6.056*cos(a),17),None,(pi/2,0,a)).parent=root
stripes=[(0,.56,steel),(15.04,18.56,red),(18.74,18.90,red),(19.07,19.71,teal),(20.58,21,steel)]
shell(*tanks[0][:2],20.28,tanks[0][2],21,7,stripes+[(f-.016,f+.016,grey) for f in [2.3,5.4,8.5,11.6,14.7,19.9]])
before=set(sc.objects)
b.ops.import_scene.gltf(filepath=os.path.join(out,'..','Bob','Tank07.glb'))
for o in set(sc.objects)-before:
 if o.type!='MESH' or o.name in {'shell_body','welds','base','band','paint','pinstripe','rim'}:b.data.objects.remove(o,do_unlink=True);continue
 o.location+=V((*tanks[0][:2],20.28))
 ma={'plate':red,'zero':iv,'seven':iv,'hatch':steel,'walk':grey,'roof':grey,'safety':gold}.get(o.name)
 if ma:o.data.materials.clear();o.data.materials.append(ma)
 if o.name not in {'zero','seven'}:
  if o.name=='ticks':
   for v in o.data.vertices:
    # Seat each marker into the shell using the imported object's local axes.
    p=o.matrix_basis.to_3x3()@v.co
    p.x*=.997;p.y*=.997
    v.co=o.matrix_basis.to_3x3().inverted()@p
  head[o.name]=o
assert {'plate','bolts','vent','hood','walk','ticks'}<=head.keys(),list(head)
tank(*tanks[1],20.18,27.6,8)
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
 for st in [-11.9,-5,5,11.9]:
  cargo(st,0,-.27,(1.7,6.74,1.68),grey)
  cargo(st,0,.535,(1.47,6.85,.14),rust)
 cargo(0,0,.66,(26,6.8,.22),steel)
 cargo(0,0,7.22,(26,6.8,.24),teal)
 for j in range(13):cargo(j*2-12,0,.78,(.045,6.6,.02),grey)
 for s in [-1,1]:
  face=a if s<0 else a+pi
  brand(x-3.59*s*sin(a),y+3.59*s*cos(a),4.2,face,16.8,2.95)
  serial='DIH  /  CX-172' if x<0 else 'DIH  /  CX-218'
  cargo(-10.55*s,3.61*s,5.88,(3.72,.15,1.12),iv)
  label(serial,(x-10.55*s*cos(a)-3.686*s*sin(a),y-10.55*s*sin(a)+3.686*s*cos(a),5.88),.48,ink,face,(3.72,1.12))
  cargo(0,3.33*s,4,(26,.16,6.5),teal)
  for i in range(44):cargo(-12.9+i*.6,3.4*s,4,(.29,.25,6.65),teal)
  for j in [.68,7.22]:cargo(0,3.4*s,j,(26.5,.4,.35),steel)
  cargo(13*s,0,7.15,(.38,7,.4),red)
  cargo(12.86*s,0,6.92,(.29,5,.07),lit)
  for k in [-1,1]:
   cargo(13*s,3.36*k,3.94,(.38,.38,6.62),red)
   if s==1:cargo(0,3.21*k,1.1,(26,.075,.12),gold)
   if s==1:cargo(0,3.21*k,6.8,(26,.06,.06),lit)
   angle=m.radians(-45 if k*s>0 else 24)
   def door(t,d,z,l,w,h,ma):
    u=s*(13+t*cos(angle)-d*sin(angle));v=k*(3.34+t*sin(angle)+d*cos(angle))
    box((x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z),(l,w,h),ma,a+s*k*angle,.026,'Hinged door')
   door(1.64,0,3.96,3.28,.19,6.38,red)
   u=s*(13+1.64*cos(angle)-.158*sin(angle));v=k*(3.34+1.64*sin(angle)+.158*cos(angle))
   brand(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),5.52,a+s*k*angle+(pi if k>0 else 0),2.41,1.24,'DIH')
   for j in [1.03,3.94,6.91]:door(1.64,.133,j,3.22,.098,.15,steel)
   for j in [.25,3.03]:door(j,.14,3.95,.13,.1,6.32,red)
   for j in [.97,3.98,6.93]:door(1.64,-.111,j,3.26,.11,.17,steel)
   for j in [.43,2.76]:
    door(j,-.2,3.96,.085,.12,6.23,iv)
    door(j,-.31,3.32,.56,.1,.12,steel)
   for j in range(6):door(1.61,-.11,1.55+j*.95,2,.12,.51,red)
   for j in [1.26,3.92,6.54]:cargo(13*s,k*3.31,j,(.49,.45,.45),steel)
# Ramp-local X follows the long descent, then turns toward -Y.
with b.data.libraries.load(os.path.join(out,'..','Baseline','LaunchDecks.blend'),link=False) as (src,dst):
 dst.meshes=['DIH | MegaPad']
def launch(name,x,y,a,height,elbow,run,pad=False):
 root=obj(name,None,(x,y,0),None,(0,0,a))
 half=4
 def deck(x0,x1,y0,y1,h0,h1,cross=False):
  corners=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
  heights=[h0,h0,h1,h1] if cross else [h0,h1,h1,h0]
  for upper,lower,ma in [(heights,[z-.24 for z in heights],steel),([z-.24 for z in heights],[-3]*4,teal)]:
   verts=[(u,v,z) for layer in (lower,upper) for (u,v),z in zip(corners,layer)]
   faces=[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
   mesh('Launch | Structure',verts,faces,(0,0,0),ma).parent=root
 # One ribbon per edge. Share vertices at grade breaks and miter the elbow.
 for side in (-1,1):
  def edge(inset):
   offset=side*(half-inset)
   return [(-half,offset,height),(half,offset,height),(run-half,offset,elbow),
           (run+offset,offset,elbow),(run+offset,-half,elbow),(run+offset,-21,-1.6)]
  outer,inner=edge(.05),edge(.31)
  verts=[(u,v,z+.006) for pair in zip(outer,inner) for u,v,z in pair]
  faces=[(k,k+2,k+3,k+1) for k in range(0,len(verts)-2,2)]
  if side>0:faces=[f[::-1] for f in faces]
  stripe=mesh('Launch | Edge paint',verts,faces,(0,0,0),gold)
  stripe.parent=root
  assert all(p.normal.z>0 for p in stripe.data.polygons)
 deck(-half,half,-half,half,height,height)
 deck(half,run-half,-half,half,height,elbow)
 deck(run-half,run+half,-half,half,elbow,elbow)
 deck(run-half,run+half,-21,-half,-1.6,elbow,True)
 if pad:
  data=dst.meshes[0]
  assert max(max(abs(v.co.x),abs(v.co.y)) for v in data.vertices)<half-.4
  obj('07 | Mega pad',data,(0,0,height+.085),None,(0,0,pi/2)).parent=root
launch('R1 | East',33.365,28.113,.619,6.29,2.36,27.65,True)
launch('R2 | West',-44.39,40.27,.619+pi,12.10,5.98,24.48)
group('04   |   Motor graveyard')
# Revolved tyre, recessed steel wheel and fasteners share one mesh per size.
wheels={}
def wheel(x,y,z,side,heavy=False):
 if heavy not in wheels:
  verts=[];faces=[];ids=[]
  def spin(profile,dx=0,dz=0,n=36):
   start=len(verts)
   for k,(depth,r,material) in enumerate(profile):
    verts.extend((dx+r*cos(j*2*pi/n),depth,dz+r*sin(j*2*pi/n)) for j in range(n))
    if k:
     for j in range(n):
      u=start+(k-1)*n+j;v=start+(k-1)*n+(j+1)%n
      faces.append((u,u+n,v+n,v));ids.append(material)
  spin([(-.21,.001,0),(-.21,.5,0),(-.15,.58,0),(-.06,.58,0),(-.055,.562,0),
        (-.045,.58,0),(.045,.58,0),(.055,.562,0),(.06,.58,0),(.15,.58,0),
        (.2,.54,0),(.22,.47,0),(.21,.39,0),(.18,.355,0),(.198,.35,1),
        (.198,.326,1),(.128,.304,2),(.109,.252,2),(.141,.178,1),(.141,.099,1),
        (.176,.082,2),(.176,.001,2)])
  for k in range(8 if heavy else 6):
   a=2*pi*k/(8 if heavy else 6)
   spin([(.13,.025,2),(.164,.025,2),(.164,.001,3)],.143*cos(a),.143*sin(a),6)
   spin([(.10,.043,0),(.126,.043,0),(.126,.001,0)],.244*cos(a),.244*sin(a),10)
  data=b.data.meshes.new('Hauler wheel' if heavy else 'Salvage wheel')
  data.from_pydata(verts,[],faces);data.update()
  for ma in (ink,steel,rust,grey):data.materials.append(ma)
  for f,idx in zip(data.polygons,ids):f.material_index=idx
  wheels[heavy]=data
 o=obj('Road wheel',wheels[heavy],(x,y,z),None,(0,0,0 if side>0 else pi))
 if heavy:o.scale=(1.23,1.27,1.23)
C_vehicles=C
def wreck(x,y,a,s,bury,tilt):
 rot=Euler((tilt,rand(-.23,.23),a));col=R.choice([rust,iv,teal,red])
 root=obj('Salvage | Car',None,(x,y,ground(x,y)-bury),None,rot)
 root.scale=(s,s,s)
 before=set(C.objects)
 def part(u,v,z,l,w,h,ma):
  box((u,v,z),(l,w,h),ma,0,min(.042,min(l,w,h)*.24),'Wreckage')
 part(0,0,.79,5.5,2.24,.59,rust)
 part(1.7,0,1.28,2.04,2.3,.47,col)
 part(-2,0,1.28,1.36,2.3,.46,rust)
 part(-.3,0,2.28,2.34,2.06,.14,col)
 part(2.77,0,1.1,.13,1.65,.47,ink)
 for j in range(5):part(2.84,0,.92+j*.082,.058,1.56,.026,rust)
 part(2.81,0,.69,.22,2.31,.18,steel)
 part(-2.78,0,.7,.18,2.28,.16,steel)
 part(2.934,0,.7,.034,.54,.15,grey)
 part(.57,0,1.53,.26,1.8,.19,steel)
 part(-.48,0,1.47,.23,1.81,.54,rust)
 for k in [-1,1]:
  part(-.24,k,1.26,2.49,.2,.6,col)
  for u in [-1.4,-.31,.84]:
   pipe((u,k,2.26),(u*1.23,k,1.42),.065,rust)
  for u in [-1.77,1.77]:
   # Curved pressed lip above each wheel, including empty arches.
   lip=[(u+r*cos(j*pi/20),k*d,.58+r*sin(j*pi/20)) for j in range(21)
        for r,d in ((.604,1.09),(.604,1.17),(.666,1.17),(.666,1.09))]
   faces=[(j,j+1,j+5,j+4) for j in range(80) if j%4!=3]
   if k>0:faces=[f[::-1] for f in faces]
   mesh('Arch trim',lip,faces,(0,0,0),steel)
   if R.random()<.18:continue
   wheel(u,k*1.075,.58,k)
  part(2.76,k*.95,1.32,.16,.38,.3,steel)
  part(2.849,k*.95,1.33,.04,.31,.19,grey)
  part(2.85,k*.95,1.20,.041,.28,.047,red)
  part(-2.751,k*.92,1.22,.16,.34,.18,rust)
  part(-2.837,k*.92,1.22,.038,.29,.11,red)
  part(0,k*1.129,.68,2.25,.095,.11,steel)
  part(-.16,k*1.105,1.365,.24,.054,.045,steel)
  part(-.37,k*1.115,1.28,.023,.042,.54,ink)
  part(.23,k*1.109,1.54,1.55,.062,.05,steel)
  part(1.71,k*.84,1.517,1.72,.043,.032,rust)
  part(-.51,k*.5,1.68,.54,.47,.28,steel)
  pipe((.78,k*1.04,1.53),(.78,k*1.29,1.64),.029,rust)
  part(.78,k*1.3,1.65,.1,.21,.146,steel)
 for item in set(C.objects)-before:item.parent=root
 if x==-61:
  global wheel_eye,wheel_target
  hub=max((o for o in root.children if o.name.startswith('Road wheel') and o.location.y>0),key=lambda o:o.location.x)
  wheel_target=root.location+rot.to_matrix()@(hub.location*s)
  wheel_eye=wheel_target+rot.to_matrix()@V((1.25,2.5,.87))
 for j in range(11):
  u=rand(-6,6);v=rand(-5,5)
  box((x+u,y+v,ground(x+u,y+v)+.015),(rand(.14,1.02),.32,.2),rust,(u,.15,v))
for x,y in [(-94,-4),(93,36),(71,78),(-50,98),(-62,97),(-90,113),(35,1),(-84,-5),(-20,-3),(92,24),(-51,4),(25,115),(36,51),(-59,70),(-30,11),(30,93),(-49,21),(-35,39)]:
 wreck(x,y,rand(0,6),rand(1.02,1.16),rand(.21,1.16),rand(-.37,.41))
wreck(-61,13,-.6,1.14,.37,-.18)
wreck(-74,17,.41,1.06,.74,.31)
for i in range(1400):
 x=rand(-81,-34);y=rand(3,46);r=rand(.05,.44)**2
 cyl((x,y,ground(x,y)),r,.8*r,rock,5,(rand(-.52,.52),0,x),r*.56)

def semi(name,x,y,a,roll,pitch,sink):
 root=obj(name,None,(x,y,ground(x,y)-sink),None,(roll,pitch,a))
 root.scale=(1.28,)*3
 before=set(C.objects)
 box((0,0,1),(16,3.16,.45),rust)
 box((-1.9,0,3.23),(12.6,3.84,3.84),iv,0,.07)
 box((-1.9,0,5.18),(12.72,3.94,.11),grey)
 box((5.79,0,2.32),(2.68,3.92,2.64),red,0,.13)
 box((5.85,0,3.87),(2.85,4.08,.19),rust,(0,.065,0))
 box((7.88,0,1.64),(1.94,3.50,1.34),red,(0,.16,0),.12)
 box((7.12,0,3.12),(.11,3.63,1.03),ink)
 box((7.2,0,3.12),(.13,.11,1.12),rust)
 box((8.87,0,.87),(.31,4.00,.42),steel,(.1,0,.06))
 for j in range(15):box((8.86,.16*(j-7),1.59),(.12,.093,1),steel)
 for side in (-1,1):
  for z in (1.4,5.04):box((-1.9,side*1.94,z),(12.6,.09,.15),rust)
  for j in range(15):box((-8.1+j*.88,side*1.94,3.24),(.044,.04,3.47),grey)
  box((-1.95,side*1.96,3.27),(5.1,.067,3.14),iv,bev=.018)
  label('DIH',(-1.95,side*1.995,3.56),2.21,red,pi if side>0 else 0)
  label('I N D U S T R I E S',(-1.95,side*1.995,2.3),.42,steel,pi if side>0 else 0)
  box((5.91,side*1.97,3.11),(1.94,.08,1.04),ink)
  box((6.03,side*2.03,2.09),(.38,.1,.12),steel)
  box((5.68,side*1.96,1.16),(2.05,.48,.19),steel)
  pipe((4.77,side*2.06,1.28),(4.77,side*2.06,4.29),.122,rust)
  for u in (-7.17,-5.68,2.16,3.61,7.71):
   wheel(u,side*1.82,.77,side,True)
  box((8.86,side*1.454,1.58),(.19,.48,.34),steel,bev=.05)
  box((8.96,side*1.454,1.6),(.038,.38,.215),grey)
  box((8.96,side*1.454,1.435),(.045,.34,.064),gold)
  for z in (2.88,3.34):pipe((6.66,side*1.96,z),(6.66,side*2.39,z),.037,steel)
  box((6.66,side*2.39,3.11),(.14,.26,.64),rust,bev=.045)
  box((6.58,side*2.39,3.11),(.04,.21,.54),steel)
  box((5.88,side*2.028,2.52),(2.05,.052,.08),iv)
  for k in range(6):box((7.4+.14*k,side*1.753,1.69),(.06,.066,.47),steel)
  for k in range(10):box((-7.81+k*1.26,side*1.996,1.41),(.48,.04,.084),red if k%2 else iv)
  box((-8.23,side*.94,3.24),(.1,1.84,3.64),grey,bev=.034)
  pipe((-8.31,side*.50,1.49),(-8.31,side*.50,4.98),.05,steel)
  for z in (1.71,3.24,4.76):box((-8.32,side*1.70,z),(.12,.39,.11),rust)
 for part in set(C.objects)-before:part.parent=root
semi('DIH | Hauler 01',69,12,-.32,.18,.084,.42)
semi('DIH | Hauler 02',-82,85,2.91,-.38,-.12,.76)
group('05 | Distribution and maintenance')
# Three-phase feeder. Use a single continuous curve per conductor per span.
poles=[]
def arm(x,y,z,a=0,new=True):
 if new:
  poles.append((x,y))
  base=ground(x,y)
  assert z-base>7,(x,y,base)
  cyl((x,y,(base+z-.66)/2),.225,z-base+.34,rust,12,r2=.135)
  cyl((x,y,base+.38),.32,1.25,grey)
  for h in (1.55,1.94):cyl((x,y,base+h),.232,.16,gold)
 def at(u,h):return (x-sin(a)*u,y+cos(a)*u,z+h)
 box(at(0,-.65),(.46,5,.19),steel,a)
 for side in [-1,1]:pipe(at(0,-2.35),at(2*side,-.71),.07,steel)
 pins=(-2,0,2) if new else (-2,-.65,2)
 for u in pins:
  cyl(at(u,-.27),.136,.63,teal)
  for k in range(3):cyl(at(u,-.45+k*.15),.217,.067,iv)
 return [at(u,0) for u in pins]
def feed(start,end):
 for p,q in zip(start,end):
  sag=min(1.85,.052*m.dist(p[:2],q[:2]))
  d=b.data.curves.new('Overhead conductor','CURVE');d.dimensions='3D';d.bevel_depth=.048;d.bevel_resolution=1
  sp=d.splines.new('POLY');sp.points.add(23)
  for i,pt in enumerate(sp.points):
   t=i/23
   pos=V(p).lerp(V(q),t);pos.z-=4*sag*t*(1-t)
   assert pos.z-ground(pos.x,pos.y)>6
   for u,v,half in placed:
    if abs(pos.x-u)<half and abs(pos.y-v)<half:
     raise ValueError(('Feeder over roof fan',u,v))
   pt.co=(*pos,1)
  obj('DIH | Feeder',d,(0,0,0),ink)
# Buried west utility feed -> service vault -> switchgear -> overhead distribution.
west=arm(-120,52,15.75)
base=max(ground(x,y) for x in (-124.9,-122.6,-120.65) for y in (50.55,52,53.45))+.22
station=obj('DIH | West grid intake',None,(-123,52,base),None)
existing=set(C.objects)
box((-122.81,52,base-1),(4.4,2.96,2),grey,bev=.075)
box((-123,52,base+.13),(2.96,1.68,.28),steel,bev=.04)
box((-123,52,base+1.29),(2.82,1.55,2.12),teal,bev=.054)
box((-123,52,base+2.39),(3,1.72,.12),steel,bev=.03)
box((-123,51.14,base+2.32),(2.93,.047,.075),red)
for side in (-1,1):
 u=-123+side*.686
 box((u,51.202,base+1.27),(1.33,.088,1.95),steel,bev=.029)
 box((u,51.15,base+1.27),(1.26,.046,1.88),teal,bev=.018)
 box((u-side*.47,51.092,base+1.24),(.068,.094,.36),ink,bev=.014)
 for k in range(5):box((u,51.103,base+.48+k*.072),(.86,.062,.038),steel)
 for z in (.62,1.92):cyl((u+side*.647,51.145,base+z),.031,.18,grey,10)
brand(-123.69,51.06,base+1.82,0,1.19,.29,'DIH  /  W01')
label('GRID IN',(-123.69,51.126,base+1.43),.19,iv,0,(.93,.23))
box((-122.31,51.098,base+1.67),(.75,.071,.44),gold,bev=.016)
label('DANGER',(-122.31,51.061,base+1.76),.16,ink,0,(.75,.2))
label('HIGH VOLTAGE',(-122.31,51.061,base+1.57),.092,ink,0,(.75,.16))
# Vault cover and protected stub from the off-site duct bank.
box((-125.84,52,base-.72),(1.74,1.8,1.31),grey,bev=.05)
box((-125.84,52,base-.05),(1.48,1.55,.09),steel,bev=.025)
for k in range(9):box((-126.44+k*.15,52,base+.004),(.043,1.39,.025),rust)
for x in (-128,-143,-162):
 z=ground(x,52)
 cyl((x,52,z+.53),.093,1.32,gold,12)
 cyl((x,52,z+1.06),.098,.15,ink,12)
for x,y,_ in west:
 v=52+(y-52)*.15
 runpipe([(x,y,15.75),(x-.83,y,15.75),(x-.83,v,14),(x-.83,v,base+1.24),(x-1.69,v,base+1.24)],.086,steel)
 pipe((-121.67,v,base+1.24),(-121.48,v,base+1.24),.134,rust)
 pipe((-124.32,v,base+.65),(-124.63,v,base+.65),.13,steel)
 runpipe([(-124.6,v,base+.65),(-125.3,v,base+.65),(-125.3,v,base-.24)],.094,steel)
for z in (base+2.48,7,12.4):box((-120.45,52,z),(1.04,.98,.13),steel)
for part in set(C.objects)-existing:
 part.parent=station
 part.location-=station.location
for x,y in [(-93,53),(-79,56),(-46,54),(-31,42)]:
 nxt=arm(x,y,15.75);feed(west,nxt);west=nxt
 if x==-79:tap=nxt
# West wall service head, clear of the loading canopy and corner pier.
service=obj('07 | Incoming switchgear',None,(-27.65,44.22,13.36),None,(0,0,-pi/2))
def cabinet(name,u,z,d,w,h,t,ma,r=.01):
 box((u,-d,z),(w,t,h),ma,0,r,name).parent=service
cabinet('Enclosure',0,0,0,2.38,1.96,1.27,steel,.045)
cabinet('Weather cap',0,1,.035,2.52,.105,1.41,grey,.022)
cabinet('Drip edge',0,.95,.751,2.5,.067,.046,red)
for side in (-1,1):
 u=side*.58
 cabinet('Access door',u,0,.661,1.115,1.79,.082,teal,.025)
 cabinet('Latch',side*.145,-.08,.742,.065,.33,.095,ink)
 for z in (-.58,.58):cabinet('Hinge',side*1.13,z,.706,.077,.23,.083,grey)
 for k in range(4):cabinet('Louvre',u,-.69+.085*k,.725,.73,.042,.075,steel)
brand(-28.42,44.8,13.9,-pi/2,1,.27,'DIH  /  07')
cabinet('Warning plate',.58,.44,.724,.73,.39,.055,gold)
label('DANGER',(-28.403,43.64,13.87),.145,ink,-pi/2,(.73,.19))
label('HIGH VOLTAGE',(-28.403,43.64,13.7),.093,ink,-pi/2,(.73,.17))
terminals=[]
for j in (-1,0,1):
 v=44.22+j*.68
 terminals.append((-27.8,v,14.98))
 cyl((-27.8,v,14.64),.097,.7,teal)
 for k in range(3):cyl((-27.8,v,14.5+k*.16),.168,.078,iv)
 cyl((-27.9,v,12.34),.153,.2,steel)
 runpipe([(-27.9,v,12.35),(-27.9,v,8),(-27,v,8)],.1,rust)
 for z in (9,11.5):cyl((-27.9,v,z),.128,.098,steel)
feed(west,terminals)
# Lower crossarm feeds both perimeter routes. Keep jumpers clear of the shaft.
branch=arm(-79,56,12.55,pi/2,False)
for i,(p,q) in enumerate(zip(tap,branch)):
 off=.62 if i==1 else 0
 runpipe([p,(p[0]+off,p[1]+.43,15.95),(q[0],q[1]+.43,13.3),q],.055,ink)
def transformer(x,y,z):
 for a,c,w,d,h,units in roofs:
  if abs(h+.14-z)<.01:
   assert abs(x-a)+1.64<w/2 and abs(y-c)+1.78<d/2
   for u,v,_,size in units:
    assert max(abs(x-u)-1.64,abs(y-v)-1.78)>1.47*size+1
 box((x,y,z+.12),(2.18,3.55,.28),steel,bev=.04)
 box((x,y,z+1.06),(1.47,3,1.68),teal,bev=.08)
 for side in (-1,1):
  for j in range(12):
   box((x+side*.84,y-1.21+.22*j,z+1.06),(.34,.085,1.28),grey,bev=.02)
 box((x,y,z+1.92),(1.87,3.26,.16),steel,bev=.035)
 for i in (-1,0,1):
  v=y+i*.99
  cyl((x,v,z+2.36),.115,.78,steel)
  for k in range(4):cyl((x,v,z+2.1+k*.15),.21-.017*k,.08,iv)
  runpipe([(x+.45,v,z+1.88),(x+.45,v,z+2.22),(x+1.48,v,z+2.22),(x+1.48,v,z+.13)],.065,rust)
  cyl((x+1.48,v,z+.11),.16,.26,steel)
 return [(x,y+i*.99,z+2.74) for i in (-1,0,1)]
for start,route,landing in [
 (branch,[(-68,83,14.7,87),(-61,108,16,51),(-39,103,16,0)],(-16.6,102,13.14)),
 (branch[::-1],[(-89,33,14.8,-85),(-73,8,15,-70),(-58,-7,15,-24),(-32,-8,14,0)],(-3.7,.75,10.44))]:
 for x,y,z,angle in route:
  nxt=arm(x,y,z,m.radians(angle));feed(start,nxt);start=nxt
 feed(start,transformer(*landing))
# Bollards, pallet loads, loose barrels and faded hazard paint.
# Test the full footprint of each yard dressing against each exposed shutter.
def clear_apron(px,py,sx,sy):
 for bx,by,ang,radius in aprons:
  c,s=round(cos(ang)),round(sin(ang))
  lateral=abs((px-bx)*c+(py-by)*s)
  depth=(px-bx)*s-(py-by)*c
  half=abs(s)*sx+abs(c)*sy
  assert lateral>=radius+abs(c)*sx+abs(s)*sy or depth+half<0 or depth-half>10,(px,py,bx,by)
# Loose drums. Settle on the displaced haul-road mesh, with varying burial.
dr=R.Random(707)
drums=[(-15.93,38.17,None),(-14.9,38.82,None),(-17.72,37.21,2.23),
 (5.31,38.83,None),(6.15,37.68,None),(13.77,36.03,None),(14.4,37.55,-.43),
 (23.2,57.61,1.13),(-8.7,5.71,None),(-7.36,6.69,-.91),
 (16.16,92.29,None),(14.85,92.93,None),(15.99,93.94,None),(18.44,91.22,.67),
 (-28.69,61.1,None),(-29.91,61.56,None),(-31.47,59.48,2.73),(-29.03,59.83,None)]
for j,(x,y,a) in enumerate(drums):
 x+=dr.uniform(-.09,.09);y+=dr.uniform(-.09,.09)
 z=ground(x,y);roll=dr.uniform(-pi,pi)
 if a is None:
  clear_apron(x,y,.62,.62)
  rot=Euler((dr.uniform(-.1,.1),dr.uniform(-.09,.09),roll))
  z+=dr.uniform(.62,.83)
 else:
  clear_apron(x,y,1.08,1.08)
  u=.8*cos(a);v=.8*sin(a)
  l=ground(x-u,y-v);h=ground(x+u,y+v)
  rot=Euler((0,pi/2-m.atan2(h-l,1.6),a))
  z=max(z,(l+h)/2)+dr.uniform(.33,.44)
 def drum(t,r,w,ma,d=0):
  cyl(V((x,y,z))+rot.to_matrix()@V((d*cos(roll),d*sin(roll),t)),r,w,ma,24,rot)
 drum(0,.476,1.76,[teal,red,rust,red,iv,teal][j%6])
 for t in (-.87,-.31,.31,.87):drum(t,.492,.057,steel)
 drum(.917,.071,.067,steel,.29)
enamel=mat('Bollard | Faded amber',(.58,.17,.014),(.97,.39,.035),9,.22)
for node_ in enamel.node_tree.nodes:
 if node_.type=='BUMP':node_.inputs['Distance'].default_value=.001
def bollard(x,y):
 # Single profile, including the rolled cap and flush black bands.
 rings=[(-.78,.19), (1.061,.19),(1.239,.19),(1.481,.19),(1.659,.19),
        (1.798,.19),(1.804,.187),(1.814,.187),(1.818,.192),
        (1.845,.192),(1.865,.184),(1.878,.165),(1.884,.144)]
 n=32
 points=[(r*cos(i*2*pi/n),r*sin(i*2*pi/n),h) for h,r in rings for i in range(n)]
 sides=[(k+i,k+(i+1)%n,k+n+(i+1)%n,k+n+i) for k in range(0,len(points)-n,n) for i in range(n)]
 body=mesh('DIH | Bollard',points,sides+[tuple(reversed(range(n))),tuple(range(len(points)-n,len(points)))],(x,y,0),enamel)
 body.data.materials.append(ink)
 body.data.materials.append(steel)
 for face in body.data.polygons:
  row=face.index//n
  face.material_index=1 if row in (1,3) else 2 if row==6 else 0
  face.use_smooth=row<len(rings)-1
for x,y in [(-14,37),(4.9,37),(-27.3,34.05),(-19.4,34.05),(-10,6),(15,6),(20,44),(20,56.5),(-30,44.35),(-30,56.25),(-30,63.1),(-30,74.9)]:
 clear_apron(x,y,.19,.19)
 bollard(x,y)
for x,y,a,caption in [
 (-16,35,0,'PUMP  07'),(15.6,34.5,-.18,'DEPOT  >'),(25,60,1.57,'DEPOT  >'),
 (-43,31,-.9,'PUMP  07'),(-11,93,0,'LOADING BAY 03'),(23,8,.9,'DEPOT  >')]:

 clear_apron(x,y,1.8*abs(cos(a))+.2,1.8*abs(sin(a))+.2)
 for i in [-1,1]:cyl((x+i*1.46*cos(a),y+i*1.46*sin(a),1.35),.073,4.6,rust)
 box((x,y,3.27),(3.6,.16,1.6),steel,a,.055)
 box((x+.1*sin(a),y-.1*cos(a),3.27),(3.43,.08,1.47),teal,a)
 for i in [-1,1]:box((x+.14*sin(a),y-.14*cos(a),3.27+i*.66),(3.36,.035,.063),iv,a)
 label(caption,(x+.141*sin(a),y-.141*cos(a),3.07),.55,iv,a,(3.43,.75))
 brand(x+.193*sin(a),y-.193*cos(a),3.63,a,2.99,.44)
for x,y in [(-17,39.98),(6.45,39.98),(12.8,39.98)]:
 clear_apron(x,y,.64,.32)
 for j in [-1,1]:
  pipe((x+.55*j,y-.25,.24),(x+.55*j,y-.25,21.34),.06,gold)
  for k in range(7):pipe((x+.55*j,y-.25,1+3*k),(x+.55*j,y+.71,1+3*k),.058,steel)
 for k in range(48):pipe((x-.55,y-.25,.53+k*.434),(x+.55,y-.25,.53+k*.434),.041,steel)
# Roadside spoil. Place against the displaced road elevations.
v=[];f=[]
# Wind-scoured pockets span both sand and track. Traffic reduces the
# odds of a stone surviving in the centre without drawing a shoulder line.
pockets=field(X+.42*Y,Y*.74,6.8,932)+.68*field(X,Y,1.64,933)
weight=.045+smoothstep((pockets+.07)/.89)**2
weight*=.25+.75*smoothstep(D/6)
weight*=smoothstep((110-abs(X))/13)*smoothstep((67-abs(Y-54))/12)
for idx in rng.choice(len(X),6900,replace=False,p=weight/weight.sum()):
 x,y,z=X[idx],Y[idx],Z[idx]
 r=rand(.06,.49)**2*(.61+.39*min(D[idx]/6,1));n=len(v)
 # Keep the original scatter sequence, vary the silhouette independently.
 height=r*rand(.28,.79)
 aspect=rng.uniform(.54,.97)
 shift=rng.uniform(-.25,.25)
 for k in range(5):
  a=k*2*pi/5+x+rng.uniform(-.21,.21)
  radius=r*rng.uniform(.79,1.17)
  dx,dy=radius*cos(a),radius*sin(a)
  crown=rng.uniform(.31,.78)
  for u,w,t in [(dx,dy,-.3*r),(dx*crown+shift*r,dy*crown,height*rng.uniform(.5,1))]:
   v.append((x+u*cos(y)-w*aspect*sin(y),y+u*sin(y)+w*aspect*cos(y),z+t))
 for k in range(5):
  p=n+2*k;q=n+2*((k+1)%5)
  f.extend([(p,q,q+1),(p,q+1,p+1)])
 f.extend([(n+1,n+3,n+5),(n+1,n+5,n+7),(n+1,n+7,n+9)])
mesh('Road aggregate',v,f,(0,0,0),rock)
sample=max(range(0,len(v),10),key=lambda i:m.dist(v[i],v[i+4])/(1+.18*m.hypot(v[i][0]+68,v[i][1]-48)))
gravel_target=V(v[sample+1])
group('06 | Perimeter warnings')
# Sparse visual cues around the outer lanes. No gameplay boundary geometry.
warnings=[(-96,38.5),(94,86),(-34,114.5),(29,-6)]
for x,y in warnings:
 a=m.atan2(-x,y-53.94)
 assert -x*sin(a)+(y-53.94)*cos(a)>0
 base=ground(x,y)
 def at(u,d,z):return (x+u*cos(a)+d*sin(a),y+u*sin(a)-d*cos(a),base+z)
 def panel(u,d,z,w,t,h,ma):
  box(at(u,d,z),(w,t,h),ma,a,.014)
 for u in [-1.38,1.38]:
  panel(u,-.15,1.51,.14,.18,4.89,rust)
  for j in range(3):panel(u,-.145,1.19+j*.31,.15,.20,.133,gold)
 panel(0,0,3.08,3.93,.18,2.17,steel)
 panel(0,.113,3.08,3.79,.069,2.03,iv)
 panel(0,.158,3.53,3.69,.049,.98,red)
 label('DANGER',at(0,.184,3.54),.84,iv,a,(3.63,.97))
 label('TURN BACK',at(.49,.149,2.69),.49,ink,a,(2.67,.66))
 label('DIH INDUSTRIES',at(.49,.149,2.265),.19,ink,a,(2.6,.29))
 # Stencilled skull
 def disc(u,d,z,r,c):pipe(at(u,d,z),at(u,d+.028,z),r,c)
 # One continuous stencil with open tooth slots and two eye cutouts.
 from mathutils.geometry import tessellate_polygon
 outline=[(.35*cos(j*pi/20),.35*sin(j*pi/20)) for j in range(21)]
 outline.extend([(-.337,-.128),(-.305,-.194),(-.24,-.24),(-.24,-.435)])
 for u in (-.09,.09):
  outline.append((u-.023,-.435))
  outline.extend((u+.023*cos(j*pi/8),-.324+.023*sin(j*pi/8)) for j in range(8,-1,-1))
  outline.append((u+.023,-.435))
 outline.extend([(.24,-.435),(.24,-.24),(.305,-.194),(.337,-.128)])
 loops=[outline]+[[(u+.096*cos(j*pi/12),-.02-.096*sin(j*pi/12)) for j in range(24)] for u in (-.14,.14)]
 triangles=tessellate_polygon([[V((u,h,0)) for u,h in loop] for loop in loops])
 coords=[pt for loop in loops for pt in loop]
 count=len(coords)
 verts=[at(-1.34+u,d,2.64+h) for d in (.151,.147) for u,h in coords]
 faces=[]
 for i,j,k in triangles:
  faces.extend([(i,j,k),(k+count,j+count,i+count)])
 start=0
 for loop in loops:
  for j in range(len(loop)):
   q=start+j;r=start+(j+1)%len(loop)
   faces.append((q,q+count,r+count,r))
  start+=len(loop)
 skull=mesh('Danger | Skull stencil',verts,faces,(0,0,0),ink)
 assert len(triangles)==count+2
 if (x,y)==warnings[0]:
  skull_view=at(-2.45,1.12,2.76),at(-1.28,.15,2.59)
 for u in [-1.78,1.78]:
  for z in [2.17,3.98]:disc(u,.21,z,.04,steel)
group('06   |   Atmosphere')
world=b.data.worlds.new('High desert');sc.world=world;world.use_nodes=True
t=world.node_tree;bg=t.nodes.get('Background')
sunward=V((-.72,-.37,.54)).normalized()
direction=node(t,'TexCoord').outputs['Generated']
xyz=node(t,'SeparateXYZ');link(t,direction,xyz.inputs[0])
alt=xyz.outputs['Z']
# Dust settles into the horizon. Keep the upper sky clear and cool.
sky=node(t,'ValToRGB');link(t,alt,sky.inputs[0])
stops=sky.color_ramp.elements
stops[0].color=(1.55,1.04,.66,1);stops[1].color=(.035,.14,.38,1)
for h,c in [(.095,(1.12,.88,.69)),(.21,(.24,.51,.89)),(.44,(.065,.29,.68))]:
 stops.new(h).color=(*c,1)
# Broken cirrus stretched along the prevailing wind.
stretch=node(t,'VectorMath');stretch.operation='MULTIPLY'
link(t,direction,stretch.inputs[0]);stretch.inputs[1].default_value=(2.8,5,19)
wisps=node(t,'TexNoise');link(t,stretch.outputs[0],wisps.inputs[0])
for key,value in [('Scale',1.65),('Detail',5),('Distortion',.38)]:wisps.inputs[key].default_value=value
cloud=ramp(t,wisps.outputs[0],.545,.72,(0,)*3,(.56,)*3)
fade=ramp(t,alt,.13,.32,(0,)*3,(1,)*3)
color=mix(t,mix(t,1,cloud,fade,'MULTIPLY'),sky.outputs[0],(1.42,1.39,1.33))
# Low, uneven dust bank towards the western pass.
dust_noise=node(t,'TexNoise');link(t,direction,dust_noise.inputs[0])
dust_noise.inputs['Scale'].default_value=4
bank=ramp(t,dust_noise.outputs[0],.37,.68,(0,)*3,(.48,)*3)
low=ramp(t,alt,.08,.24,(1,)*3,(0,)*3)
west=ramp(t,xyz.outputs['X'],0,.9,(1,)*3,(0,)*3)
bank=mix(t,1,bank,mix(t,1,west,low,'MULTIPLY'),'MULTIPLY')
color=mix(t,bank,color,(1.53,.79,.36))
dot=node(t,'VectorMath');dot.operation='DOT_PRODUCT'
link(t,direction,dot.inputs[0]);dot.inputs[1].default_value=sunward
glow=ramp(t,dot.outputs['Value'],.89,1,(0,)*3,(1,)*3)
color=mix(t,mix(t,1,glow,glow,'MULTIPLY'),color,(1.55,1.11,.65),'ADD')
disc_mask=ramp(t,dot.outputs['Value'],.99986,.99994,(0,)*3,(1,)*3)
color=mix(t,disc_mask,color,(15,12,8))
# Independent skylight fill keeps the dust tint out of shaded doorways.
path=node(t,'LightPath')
link(t,mix(t,path.outputs['Is Camera Ray'],(.19,.34,.62),color),bg.inputs[0])
sun=b.data.lights.new('Sun','SUN');sun.energy=6.4;sun.color=(1,.78,.56);sun.angle=.032
obj('Sun',sun,(0,0,110),None,(-sunward).to_track_quat('-Z','Y').to_euler())
fog=b.data.materials.new('Windblown dust');fog.use_nodes=True;t=fog.node_tree;t.nodes.remove(t.nodes.get('Principled BSDF'));p=t.nodes.new('ShaderNodeVolumeScatter');p.inputs['Color'].default_value=(.93,.72,.56,1);p.inputs['Density'].default_value=.00066;p.inputs['Anisotropy'].default_value=.35;t.links.new(p.outputs[0],t.nodes.get('Material Output').inputs['Volume'])
box((0,50,50),(1020,1020,180),fog).display_type='WIRE'
def camera(n,loc,tar,l):
 cam=obj(n,b.data.cameras.new(n),loc,None);cam.data.lens=l;cam.data.clip_start=.35;cam.data.clip_end=1400;cam.rotation_euler=(V(tar)-V(loc)).to_track_quat('-Z','Y').to_euler();return cam
roof=camera('04 | Pump bank',(-37,31,37),(-18,49,21),32)
front=camera('05 | Dispatch',(-14,25,3.1),(-18,41,6),21)
skullcam=camera('58 | Stencil',*skull_view,34)
loadingcam=camera('57 | Loading bay 03',(-5,79,3),(-6,95,4.6),35)
dustcam=camera('56 | West afternoon',(-69,46,3.6),(-99,39,9),23)
horizon=camera('55 | Tank skyline',(0,-98,41),(0,54,35),40)
hero=camera('01 | Approach',(-87,11,13),(-10,51,19),25)
wide=camera('02 | Airborne',(88,-72,124),(0,54,4),29)
lane=camera('03 | Through line',(-25.5,18.1,3.45),(3,18,3.58),25)
haul=camera('06 | Haul road',(31,25,2.7),(29,54,6),24)
# Fit against measured Blender glyph bounds, including local axes on rotated walls.
b.context.view_layer.update()
for o,(w,h) in signs:
 xs,ys,_=zip(*o.bound_box)
 f=min(1,.82*w/(max(xs)-min(xs)),.76*h/(max(ys)-min(ys)))
 o.scale=(f,f,1)
 o.location-=o.rotation_euler.to_matrix()@V(((min(xs)+max(xs))*f/2,(min(ys)+max(ys))*f/2,0))
 assert (max(xs)-min(xs))*f<=.821*w and (max(ys)-min(ys))*f<=.761*h
print('Fitted signs:',len(signs))
for x,y in poles:clear_apron(x,y,.25,.25)
print('Aprons checked:',len(aprons))
freight=camera('08 | DIH freight',(20,4.6,7.6),(-.5,17,3.6),23)
drumview=camera('09 | Drum storage',(-37,55.6,3.85),(-30.35,60.28,.89),32)
west=camera('07 | West bays',(-59,60,12),(-27,60,5),29)
bank=camera('10 | Transfer station',(-14.5,33.1,12.5),(-23.9,35.7,5.35),24)
sideview=camera('11 | Inline coupling',(-16.55,38.6,3.52),(-21,37.63,2.92),27)
corner=camera('12 | Courtyard',(22,90,28),(2.5,63,10.7),32)
staff=camera('13 | Operations entrance',(5.8,70.8,2.65),(-4.75,65.7,3.29),26)
limit=camera('14 | West limit',(-86,41.8,2.75),(-96,39,2.77),37)
basin=camera('15 | Windward',(-285,28,132),(8,54,4),30)
skyline=camera('16 | Salt flat',(-75,-8,9),(2,-87,14),31)
mesa=camera('17 | Tableland',(-364,88,143),(-209,76,43),43)
ventcam=camera('18 | Fan bank',(-6.7,77.7,26.7),(-11.8,72,20.91),33)
northcam=camera('19 | Roof 03',(39,134,45),(1.8,108.2,13),34)
southcam=camera('20 | Roof 01',(23,-21,29),(5.4,-3.5,10.4),34)
service_cam=camera('34 | West service head',(-35,47.7,14.12),(-27.85,45.15,13.15),38)
tankcam=camera('35 | Separator heads',(27,16,59),(-4,55,40),42)
platecam=camera('36 | Plate return',(14,43.15,43.1),(7,44.52,43.98),47)
farmcam=camera('37 | Storage',(63,57,26),(49,75,15),42)
intake=camera('32 | West intake',(-117,41,station.location.z+4.4),(-123,52,station.location.z+1.5),40)
supply=camera('33 | Utility route',(-147,23,21),(-116,54,7),31)
gridcam=camera('21 | West feeder',(-110,7,41),(-56,57,10),27)
sandcam=camera('22 | Wind scour',(-80,27,1.62),(-82.2,28.7,ground(-82.2,28.7)),39)
edgecam=camera('23 | Wheel tracks',(-82,40,2.66),(-84,45,ground(-84,45)),32)
ridgecam=camera('24 | Eastern divide',peak+V((-69,65,5)),peak+V((0,0,-13)),38)
rangecam=camera('25 | Eastern pass',(76,17,17),(340,40,28),49)
pad_cam=camera('49 | Uphill approach',(45.59,36.82,14.5),(33.365,28.113,6.37),43)
rampcam=camera('26 | East ramp',(65,1,36),(49,35,3),31)
rearcam=camera('54 | Trailer doors',(42,23,10),(59,15,4.35),39)
semicam=camera('27 | Hauler',(86,-11,9),(69,12,2.7),35)
baycam=camera('28 | Shutters',(5,23,7),(3,40,6),17)
westlaunch=camera('29 | West ramp',(-78,65,34),(-60,35,5),29)
stair_cam=camera('41 | Landing return',(-3.64,69.51,1.29),(-4.04,65.79,.67),44)
vision_cam=camera('42 | Door glazing',(-3.56,66.43,2.75),(-4.66,65.4,2.55),43)
rim_cam=camera('44 | Salvage rim',wheel_eye,wheel_target+V((0,0,.4)),42)
fleet_cam=camera('46 | Fleet scale',(-52,40,38),(-69,83,1),42)
grille_low=camera('47 | Vent underside',(18.4,37.1,5.75),(16.1,40,6.82),46)
grille_high=camera('48 | Vent jamb',(13.45,37.6,7.94),(16.05,40,6.64),45)
staff01=camera('50 | Staff 01',(-6.3,10.9,2.6),(-3.87,4.3,2.36),37)
valvecam=camera('52 | Handwheels',(-13.75,49.72,25.3),(-17.18,52,23.43),44)
collar_cam=camera('52 | Pipe clamps',(-27.6,39.6,24),(-24.8,42,22.25),53)
bolt_cam=camera('53 | Flange bolts',(-21.54,48.7,23.26),(-20,50.45,22.35),54)
junction=camera('53 | West junction',(-89,59,32),(-56,47,0),34)
stonecam=camera('51 | Road gravel',gravel_target+V((-.8,-1.12,.68)),gravel_target,53)
postcam=camera('49 | Yard edge',(2.3,33.8,2.1),(4.9,37,.88),41)
pair_cam=camera("45 | Wreck spacing",(-49,79,15),(-56,98,0),42)
car_cam=camera('43 | Salvage',(-53.6,16.1,3),(-61,13,.83),34)
entry_cam=camera('40 | Door reveal',(-1.75,67.88,2.42),(-4.75,65.53,2.01),26)
reader_cam=camera('30 | Badge access',(-2.52,67.44,2.14),(-4.75,66.17,1.96),55)
upper_cam=camera('38 | High windows',(23.4,54.4,17.9),(18,50.3,16.72),44)
lower_cam=camera('39 | Yard glazing',(5.1,66.7,8.65),(1,60.4,7.75),48)
return_cam=camera('31 | Courtyard stack',(2,66.25,9.55),(-3.31,61.5,7.72),42)
# Include mirrors, arches and trailers in the spacing check after transforms settle.
b.context.view_layer.update()
vehicle_bounds=[]
for vehicle in C_vehicles.objects:
 if not vehicle.name.startswith(('Salvage | Car','DIH | Hauler')):continue
 points=[part.matrix_world@V(p) for part in vehicle.children for p in part.bound_box]
 bounds=[(min(axis),max(axis)) for axis in zip(*points)]
 for other,previous in vehicle_bounds:
  gap=max(max(lo-b1,a1-hi) for (lo,hi),(a1,b1) in zip(bounds,previous))
  assert gap>=.5,(vehicle.name,other,gap)
 vehicle_bounds.append((vehicle.name,bounds))
print('Vehicle clearance checked:',len(vehicle_bounds))
sc.camera=basin;sc.render.engine='CYCLES';sc.cycles.samples=5;sc.cycles.use_denoising=True;sc.cycles.max_bounces=3
sc.render.resolution_x=1600;sc.render.resolution_y=900;sc.render.resolution_percentage=100
sc.view_settings.look='AgX - Medium High Contrast'
for a in b.context.screen.areas:
 if a.type=='VIEW_3D':
  sp=a.spaces.active;sp.clip_start=.35;sp.clip_end=1400;sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL';sp.region_3d.view_perspective='CAMERA'
  sp.shading.type='MATERIAL'
  sp.shading.use_scene_world=False;sp.shading.use_scene_lights=False
shots=[(skullcam,'Skull'),(loadingcam,'Loading03'),(dustcam,'Afternoon'),(hero,'Approach'),(limit,'Warning'),(horizon,'Skyline'),(junction,'Junction'),(valvecam,'Valves'),(collar_cam,'Clamps'),(bolt_cam,'Bolts'),(stonecam,'Gravel'),(staff01,'Staff01'),(postcam,'Bollard'),(pad_cam,'Pad'),(grille_low,'VentLow'),(grille_high,'VentHigh'),(fleet_cam,'Fleet'),(pair_cam,'Wrecks'),(rim_cam,'Rim'),(car_cam,'Car'),(vision_cam,'Vision'),(stair_cam,'Landing'),(entry_cam,'Entry'),(upper_cam,'Clerestory'),(lower_cam,'Windows'),(platecam,'Plate'),(tankcam,'Heads'),(farmcam,'Storage'),(service_cam,'Service'),(intake,'Intake'),(supply,'Supply'),(return_cam,'Stack'),(reader_cam,'Reader'),(westlaunch,'WestRamp'),(rampcam,'Ramps'),(rearcam,'Trailer'),(semicam,'Semi'),(baycam,'Shutters'),(ridgecam,'Divide'),(rangecam,'Pass'),(sandcam,'Sand'),(edgecam,'Tracks'),(gridcam,'Feeder'),(northcam,'Roof03'),(southcam,'Roof01'),(ventcam,'Vents'),(mesa,'Mesa'),(basin,'Basin'),(skyline,'SaltFlat'),(corner,'Courtyard'),(staff,'Staff'),(bank,'Transfer'),(sideview,'Coupling'),(drumview,'Drums'),(freight,'Freight'),(west,'West'),(lane,'Through'),(haul,'Haul'),(front,'Dispatch'),(roof,'Pumps'),(wide,'Airborne')]
preview=os.environ.get('HOP_HOMAGE_PREVIEW')=='1'
if preview:
 sc.render.resolution_percentage=50;sc.cycles.samples=4;shots=[(skullcam,'Skull'),(loadingcam,'Loading03'),(dustcam,'Afternoon'),(hero,'Approach'),(limit,'Warning'),(horizon,'Skyline'),(junction,'Junction'),(valvecam,'Valves'),(collar_cam,'Clamps'),(bolt_cam,'Bolts'),(stonecam,'Gravel'),(staff01,'Staff01'),(postcam,'Bollard'),(pad_cam,'Pad'),(grille_low,'VentLow'),(grille_high,'VentHigh'),(fleet_cam,'Fleet'),(pair_cam,'Wrecks'),(rim_cam,'Rim'),(car_cam,'Car'),(vision_cam,'Vision'),(stair_cam,'Landing'),(entry_cam,'Entry'),(upper_cam,'Clerestory'),(lower_cam,'Windows'),(platecam,'Plate'),(tankcam,'Heads'),(farmcam,'Storage'),(service_cam,'Service'),(intake,'Intake'),(supply,'Supply'),(return_cam,'Stack'),(reader_cam,'Reader'),(westlaunch,'WestRamp'),(rampcam,'Ramps'),(rearcam,'Trailer'),(semicam,'Semi'),(baycam,'Shutters'),(ridgecam,'Divide'),(rangecam,'Pass'),(sandcam,'Sand'),(edgecam,'Tracks'),(gridcam,'Feeder'),(northcam,'Roof03'),(southcam,'Roof01'),(ventcam,'Vents')]
else:
 sc.render.filepath='//Basin.png';b.ops.wm.save_as_mainfile(filepath=out+'/HomageWorks.blend')
selection=os.environ.get('HOP_VIEWS','').split()
for cam,n in shots:
 if selection and n not in selection:continue
 sc.view_settings.exposure=1.45 if n=='Rim' else .72 if n=='Car' else .77 if n in ('Courtyard','Staff','Vents','Vision','Landing','Entry','Clerestory','Windows') else 0
 sc.cycles.samples=14 if n in ('Divide','Pass','Afternoon','Approach','Skyline') and not preview else (4 if preview else 5)
 sc.camera=cam;sc.render.filepath=os.path.join(out,'check'+n+'.png') if preview else '//'+n+'.png';b.ops.render.render(write_still=True)
