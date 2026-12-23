import bpy as b, math as m, os
from mathutils import Vector as V, Matrix
from math import pi,cos,sin
out=os.path.dirname(os.path.abspath(__file__))
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene
def collection(n):
 c=b.data.collections.new(n);sc.collection.children.link(c);return c
def mat(name,col,metal=.1,rough=.32,emit=0):
 a=b.data.materials.new(name);a.use_nodes=True
 p=a.node_tree.nodes.get('Principled BSDF')
 a.diffuse_color=(*col,1)
 for k,v in [('Base Color',(*col,1)),('Metallic',metal),('Roughness',rough),('Emission Color',(*col,1)),('Emission Strength',emit)]:p.inputs[k].default_value=v
 return a
W=mat('01 • Glacier ceramic',(.76,.84,.87),.24,.26)
D=mat('02 • Carbon elastomer',(.014,.022,.032),.17,.42)
G=mat('03 • Titanium',(.105,.153,.19),.73,.3)
B=mat('04 • Smoked sapphire',(.005,.014,.024),.47,.14)
A=mat('05 • Signal vermilion',(.98,.079,.014),.28,.26)
L=mat('06 • Arc cyan',(.025,.73,1),.15,.2,3)
H=mat('07 • Alloy',(.36,.44,.5),.8,.24)
# Millimetre-scale finish and broad, uneven exposure on the shell.
for ma,base in [(W,(.63,.71,.73)),(G,(.1,.15,.19)),(A,(.86,.073,.016)),(D,(.017,.026,.035)),(H,(.38,.43,.47))]:
 t=ma.node_tree
 def node(k):return t.nodes.new('ShaderNode'+k)
 link=t.links.new
 bs=t.nodes.get('Principled BSDF')
 co=node('TexCoord').outputs['Object']
 def noise(scale):
  n=node('TexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=5
  link(co,n.inputs[0]);return n.outputs[0]
 grain=noise(640);wear=noise(93)
 ramp=node('ValToRGB');link(wear,ramp.inputs[0])
 for el,pos,f in zip(ramp.color_ramp.elements,[.27,.62],[.79,1.04]):
  el.position=pos;el.color=(*(x*f for x in base),1)
 ramp.color_ramp.elements.new(.255).color=(.075,.061,.05,1)
 link(ramp.outputs[0],bs.inputs['Base Color'])
 rough=node('MapRange');link(grain,rough.inputs[0]);rough.inputs[3].default_value=.16;rough.inputs[4].default_value=.64
 link(rough.outputs[0],bs.inputs['Roughness'])
 bump=node('Bump');bump.inputs['Strength'].default_value=.32;bump.inputs['Distance'].default_value=.00026
 link(grain,bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
def obj(n,data,pos,parent):
 o=b.data.objects.new(n,data);C.objects.link(o);o.location=pos
 if parent:
  o.parent=parent;o.matrix_parent_inverse=Matrix.Translation(-parent.location)
 return o
def joint(n,pos,parent=None):
 global J
 J=obj(n,None,pos,parent);J.empty_display_type='SPHERE';J.empty_display_size=.018;J.show_in_front=False
 return J
def finish(o,ma,r):
 o.data.materials.append(ma)
 for p in o.data.polygons:p.use_smooth=True
 if r:
  q=o.modifiers.new('Milled edges','BEVEL');q.width=r;q.segments=3;q.limit_method='ANGLE';q.angle_limit=.38
  q=o.modifiers.new('Surface normals','WEIGHTED_NORMAL');q.keep_sharp=True
 return o
def mesh(n,v,f,ma,r=0):
 cen=sum(map(V,v),V())/len(v)
 d=b.data.meshes.new(n);d.from_pydata([V(x)-cen for x in v],[],f);d.update()
 return finish(obj(n,d,cen,J),ma,r)
def loft(n,ma,rows,r=.004,p=.67,N=32):
 v=[];f=[]
 def e(a):return m.copysign(abs(a)**p,a)
 for row in rows:
  z,x,y,w,h,*tilt=row
  for i in range(N):
   a=2*pi*i/N;u=e(cos(a));t=e(sin(a))
   v.append((x+w*u,y+h*t,z+(tilt[0]*t if tilt else 0)+(tilt[1]*u if len(tilt)>1 else 0)))
 for j in range(len(rows)-1):
  for i in range(N):
   a=j*N+i;c=j*N+(i+1)%N;f.append((a,c,c+N,a+N))
 f.extend([list(reversed(range(N))),list(range(len(v)-N,len(v)))])
 return mesh(n,v,f,ma,r)
def rod(n,a,bp,r,ma,r2=None,edge=.002,N=24):
 a=V(a);bp=V(bp);q=(bp-a).to_track_quat('Z','Y');v=[]
 for c,d in [(a,r),(bp,r2 or r)]:
  for i in range(N):v.append(c+q@V((d*cos(2*pi*i/N),d*sin(2*pi*i/N),0)))
 return mesh(n,v,[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]+[list(reversed(range(N))),list(range(N,2*N))],ma,edge)
def ball(n,c,r,ma):
 return loft(n,ma,[(c[2]+r[2]*sin(i*pi/16),c[0],c[1],r[0]*cos(i*pi/16),r[1]*cos(i*pi/16)) for i in range(-7,8)],.0006,1)
def plate(n,ma,pts,delta,r=.003):
 v=[V(x) for x in pts];d=V(delta);k=len(v)
 if (v[1]-v[0]).cross(v[2]-v[1]).dot(d)<0:v.reverse()
 return mesh(n,v+[x+d for x in v],[list(reversed(range(k))),list(range(k,k*2))]+[(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)],ma,r)
def axle(c,w,r,s):
 x,y,z=c
 for i,(d,t,u,ma) in enumerate([(0,w,r,D),(w,w+.008,r*.8,G),(w+.008,w+.011,r*.55,B),(w+.011,w+.013,r*.33,H)]):
  rod('Pivot • '+str(i),(x+s*d,y,z),(x+s*t,y,z),u,ma,edge=.001)
def hose(name,points,r=.005,ma=D):
 # Continuous jacket with crimped end fittings aligned to the port axes.
 points=list(map(V,points))
 curve=b.data.curves.new(name,'CURVE');curve.dimensions='3D';curve.bevel_depth=r;curve.bevel_resolution=3;curve.use_fill_caps=True
 sp=curve.splines.new('BEZIER');sp.bezier_points.add(len(points)-1)
 for q,v in zip(sp.bezier_points,points):
  q.co=v;q.handle_left_type=q.handle_right_type='AUTO'
 for a,c in [(points[0],points[1]),(points[-1],points[-2])]:
  axis=(c-a).normalized()
  rod(name+' socket',a-axis*r,a+axis*r*2,r*1.85,G,N=8,edge=.0007)
  rod(name+' ferrule',a+axis*r*2,a+axis*r*3,r*1.36,H,edge=.0005)
 for j in [0,-1]:
  q=sp.bezier_points[j];q.handle_left_type=q.handle_right_type='VECTOR'
 curve.materials.append(ma);obj(name,curve,(0,0,0),J)
def actuator(name,a,c,r,ma=G):
 a=V(a);c=V(c);d=c-a
 for pt in (a,c):ball(name+' spherical seat',pt,(r*1.23,)*3,G)
 rod(name+' shaft',a,c,r*.53,H)
 rod(name+' sleeve',a+d*.39,c-d*.08,r,ma)
 for u in [.36,.44,.83]:
  rod(name+' gland',a+d*u,a+d*(u+.036),r*1.1,D if u==.44 else H,edge=.0008)
def mark(text,point,size,ma):
 data=b.data.curves.new(text,'FONT');data.body=text;data.size=size;data.align_x='CENTER';data.align_y='CENTER';data.extrude=.0003
 o=obj(text,data,point,J);o.rotation_euler.x=pi/2
C=collection('01 | Chassis')
root=joint('ROOT • Kestrel 07',(0,0,1))
loft('Pelvic yoke',D,[(.916,0,0,.071,.063),(.98,0,0,.145,.096),(1.04,0,.01,.137,.085),(1.07,0,.012,.098,.071)])
loft('Hip shield',G,[(.939,0,-.048,.038,.038),(1.003,0,-.065,.093,.049),(1.04,0,-.06,.087,.042)])
loft('Waist rotation bearing',H,[(1.043,0,0,.107,.083),(1.057,0,0,.107,.083)],.002)
torso=joint('Spine',(0,0,1.045),root)
loft('Flexible core',D,[(1.02,0,0,.093,.074),(1.12,0,.014,.082,.068),(1.29,0,0,.127,.09)])
for i in range(4):
 z=1.052+i*.046;w=.076+abs(i-1)*.011
 loft('Floating abdominal lamella',G,[(z,0,-.042,w*.77,.044,.016),(z+.032,0,-.043,w,.052,.015),(z+.041,0,-.04,w,.049,.015)],.003)
loft('Rib cage',D,[(1.202,0,.006,.099,.088),(1.345,0,0,.175,.115),(1.434,0,.005,.19,.092),(1.47,0,.012,.116,.08)])
loft('Sternum • continuous ceramic',W,[(1.245,0,-.038,.066,.077,.028),(1.32,0,-.024,.139,.115,.022),(1.404,0,-.012,.178,.126,.012),(1.452,0,.005,.167,.101,.012),(1.484,0,.012,.099,.078)],.009,.78)
loft('Collar',G,[(1.457,0,.012,.093,.079),(1.497,0,.008,.073,.067)],.004)
rod('Neck',(0,0,1.47),(0,-.019,1.595),.055,D)
loft('Dorsal power spine',G,[(1.17,0,.072,.043,.032),(1.39,0,.11,.074,.052),(1.49,0,.081,.05,.048)])
for s in [-1,1]:
 def P(x,y,z):return (s*x,y,z)
 actuator('Rib stabilizer',P(.094,.005,1.063),P(.129,.012,1.307),.017)
 # Parallel coolant supply and return from the dorsal block into the side radiators.
 for k in range(2):
  z=1.267+.033*k
  hose('Coolant '+('return' if k else 'feed'),[P(.047,.125,z),P(.066,.151,z),P(.113,.153,z+.012),P(.143,.128,z+.044),P(.133,.119,z+.074)],.0055,A if k==0 else D)
 rod('Shoulder drive shaft',P(.138,0,1.401),P(.214,0,1.401),.043,G)
 for i in range(6):
  z=1.345+i*.012
  plate('Radiator channel',D,[P(.08,.141,z-.005),P(.141,.141,z-.005),P(.141,.141,z+.005),P(.08,.141,z+.005)],(0,-.028,0),.001)
  rod('Radiator fin',P(.083,.143,z),P(.139,.143,z),.004,G)
 loft('Hip cowl',W,[(.967,s*.137,.021,.024,.056,.031),(1.016,s*.134,0,.041,.081,.014),(1.063,s*.108,.01,.024,.062,.022)],.006)
 loft('Scapula',W,[(1.255,s*.072,.076,.032,.037),(1.41,s*.115,.083,.059,.061),(1.46,s*.103,.053,.054,.055)],.007)
 plate('Chest chevron',B,[P(.003,-.15,1.328),P(.089,-.145,1.379),P(.085,-.145,1.354),P(.003,-.15,1.305)],(0,.026,0))
 rod('Clavicle light',P(.008,-.151,1.321),P(.041,-.15,1.34),.0027,L)
 plate('Battery latch',A,[P(.03,.173,1.367),P(.043,.173,1.367),P(.043,.169,1.398),P(.03,.169,1.398)],(0,-.026,0),.001)
loft('Backplane service cover',D,[(1.205,0,.102,.034,.018),(1.34,0,.148,.051,.024),(1.419,0,.137,.049,.025)],.005)
for i in range(7):
 z=1.245+i*.013;y=.12+(z-1.205)*.34
 plate('Exhaust louver',G,[(-.032,y,z),(.032,y,z),(.032,y+.006,z+.006),(-.032,y+.006,z+.006)],(0,-.012,.003),.001)
for i in range(3):rod('Charge indicator',(-.019,.172,1.344+.011*i),(.019,.172,1.344+.011*i),.002,L)
loft('Chest ID inset',G,[(1.377,0,-.137,.041,.005),(1.407,0,-.135,.056,.009)],.002)
mark('K  /  0 7',(0,-.145,1.393),.018,W)
for s in [-1,1]:
 plate('Collar reinforcement',G,[P(.045,-.101,1.464),P(.12,-.086,1.448),P(.15,-.086,1.412),P(.103,-.125,1.431)],(0,.035,0))
 for i in range(3):
  x=.107+i*.009
  plate('Intake slot',D,[P(x,-.124+i*.007,1.428),P(x+.004,-.121+i*.007,1.428),P(x+.01,-.111+i*.007,1.439),P(x+.006,-.114+i*.007,1.439)],(0,.02,0),.0005)
for i in range(4):rod('Neck bellows',(0,-.012,1.494+i*.012),(0,-.012,1.502+i*.012),.061,G)
C=collection('02 | Sensor helmet')
head=joint('Head',(0,-.02,1.54),torso)
loft('Helmet • occipital shell',W,[(1.546,0,0,.062,.068),(1.605,0,.008,.091,.102),(1.7,0,-.008,.105,.119),(1.761,0,-.002,.088,.095),(1.79,0,.005,.057,.06),(1.796,0,.007,.029,.033)],.008,.85)
loft('Visor • panoramic',B,[(1.536,0,-.081,.037,.05),(1.573,0,-.077,.07,.078),(1.651,0,-.067,.101,.101),(1.702,0,-.047,.102,.107,.014),(1.731,0,-.036,.088,.085,.016)],.006,.81)
loft('Crown • swept brow',W,[(1.707,0,-.038,.108,.129,.023),(1.747,0,-.023,.101,.117,.014),(1.784,0,-.012,.071,.08),(1.801,0,.002,.04,.045)],.006,.83)
for s in [-1,1]:
 axle(P(.086,-.007,1.639),.023,.058,s)
 for i in range(6):
  y=-.007+.031*cos(i*pi/3);z=1.639+.031*sin(i*pi/3)
  rod('Headset fastener',P(.116,y,z),P(.12,y,z),.003,H,N=6,edge=.0004)
 rod('Audio ring',P(.119,-.007,1.639),P(.122,-.007,1.639),.024,A)
 rod('Receiver',P(.121,-.007,1.639),P(.124,-.007,1.639),.017,B)
 rod('Telemetry',P(.124,-.007,1.639),P(.125,-.007,1.639),.006,L)
 plate('Jaw fairing',W,[P(.082,-.085,1.555),P(.107,-.066,1.653),P(.109,-.024,1.602),P(.074,-.028,1.548)],P(-.018,0,0),.005)
 for i in range(3):
  rod('Jaw filter',P(.091,-.067+i*.01,1.578),P(.102,-.062+i*.01,1.604),.0026,D)
 rod('Optical slit',P(0,-.169,1.645),P(.052,-.16,1.651),.0035,L)
 rod('Optical return',P(.052,-.16,1.651),P(.077,-.146,1.656),.003,L)
loft('Visor brow seal',D,[(1.68,0,-.048,.104,.12,.013),(1.712,0,-.04,.107,.128,.023)],.003,.83)
loft('Chin guard',G,[(1.531,0,-.086,.032,.045),(1.558,0,-.086,.056,.068)],.004)
for s in [-1,1]:
 side='R' if s<0 else 'L'
 C=collection('03 | Arm.'+side)
 arm=joint('Shoulder.'+side,P(.21,0,1.401),torso)
 ball('Deltoid bearing',P(.211,0,1.393),(.07,.073,.077),D)
 loft('Shoulder cap',W,[(1.37,s*.239,.008,.064,.088,.021,-s*.022),(1.442,s*.227,.007,.075,.1,.011,-s*.013),(1.49,s*.212,.004,.052,.063)],.009)
 loft('Arm frame',G,[(1.099,s*.287,.024,.041,.043),(1.27,s*.25,.014,.054,.059),(1.377,s*.229,0,.053,.065)])
 loft('Bicep plate',W,[(1.163,s*.278,-.008,.034,.04,.019),(1.293,s*.254,-.016,.053,.059),(1.342,s*.243,-.008,.046,.051)],.005)
 rod('Elbow clevis',P(.287,.024,1.117),P(.287,.055,1.117),.027,G)
 actuator('Elbow drive',P(.287,.053,1.117),P(.242,.055,1.331),.019,D)
 axle(P(.257,.007,1.408),.046,.034,s)
 rod('Shoulder hub',P(.315,.007,1.408),P(.318,.007,1.408),.008,A)
 loft('Shoulder stripe',A,[(1.423,s*.23,.007,.074,.099,.014,-s*.015),(1.432,s*.229,.007,.075,.1,.013,-s*.014)],.001)
 for j in range(3):
  rod('Shoulder grille',P(.218+j*.014,-.091+j*.001,1.396),P(.226+j*.014,-.091+j*.001,1.413),.003,G)

 fore=joint('Elbow.'+side,P(.287,.024,1.098),arm)
 axle(P(.287,.024,1.098),.052,.052,s)
 rod('Ulna',P(.303,-.089,.842),P(.287,.024,1.098),.034,D,.045)
 loft('Gauntlet',W,[(.867,s*.303,-.082,.041,.046,-.014),(.997,s*.308,-.025,.057,.065,-.017),(1.056,s*.297,.005,.052,.056,-.008)],.006)
 loft('Cuff',G,[(.833,s*.303,-.096,.038,.038),(.864,s*.303,-.084,.044,.047,-.014)])
 rod('Gauntlet inlay',P(.348,-.079,.894),P(.366,-.024,1.008),.008,A if s<0 else B)
 if s<0:
  for a,y,z in [(.357,-.09,.925),(.368,-.044,1.005)]:
   rod('Launcher mount',P(.306,y,z),P(a,y,z),.027,G)
  # Transverse spool, rear fairlead and forward launch tube.
  for x,w,r,ma in [(.337,.028,.039,G),(.365,.005,.044,H),(.37,.025,.033,D),(.395,.005,.044,G),(.4,.004,.026,A),(.404,.005,.014,B)]:
   rod('Winch',P(x,-.032,1.003),P(x+w,-.032,1.003),r,ma)
  for i in range(6):
   x=.37+i*.004
   rod('Wound tether',P(x,-.032,1.003),P(x+.003, -.032,1.003),.035,H,edge=.0006)
  a=V(P(.382,-.147,.876));c=V(P(.382,-.083,.977));axis=(c-a).normalized()
  rod('Winch fairlead support',P(.335,-.067,1.011),P(.382,-.096,1.011),.009,G)
  rod('Barrel cradle',P(.343,-.09,.925),P(.382,-.115,.925),.021,D)
  rod('Launch tube',a,c,.021,G)
  for u,ma in [(0,D),(.014,A),(.083,D),(.108,H)]:
   rod('Guide collar',a+axis*u,a+axis*(u+.012),.024,ma)
  rod('Line outlet',a-axis*.002,a,.014,B,edge=.0004)
  hose('Grapple line',[P(.382,-.032,1.036),P(.382,-.082,1.036),P(.382,-.096,1.011),c+axis*.019,c],.0035,H)
 for i in range(3):
  rod('Wrist seal',P(.303,-.096+i*.003,.831+i*.01),P(.303,-.094+i*.003,.837+i*.01),.041,D)
 hand=joint('Wrist.'+side,P(.303,-.094,.831),fore)
 loft('Palm',D,[(.735,s*.299,-.128,.031,.043),(.793,s*.306,-.113,.034,.053),(.838,s*.304,-.095,.029,.035)])
 loft('Metacarpal shield',W,[(.75,s*.323,-.122,.014,.041),(.803,s*.329,-.107,.014,.043),(.826,s*.321,-.1,.009,.025)],.003)
 for i in range(4):
  y=-.164+i*.024;z=.746+.006*abs(i-1)
  for a,c,ma in [(P(.304,y,z),P(.3,y-.009,z-.043),G),(P(.3,y-.009,z-.046),P(.276,y-.011,z-.069),D),(P(.274,y-.011,z-.07),P(.255,y-.013,z-.069),G)]:rod('Digit '+str(i+1),a,c,.011,ma,.01)
 rod('Thumb',P(.288,-.146,.798),P(.266,-.18,.752),.016,G)
 rod('Thumb tip',P(.266,-.18,.752),P(.26,-.169,.717),.013,D)
 C=collection('04 | Leg.'+side)
 leg=joint('Hip.'+side,P(.098,0,.965),root)
 ball('Femoral swivel',P(.098,0,.943),(.071,.078,.079),D)
 loft('Femur',G,[(.54,s*.153,-.048,.051,.06),(.766,s*.127,-.017,.076,.081),(.945,s*.099,.001,.064,.067)])
 loft('Quadriceps shell',W,[(.61,s*.153,-.069,.041,.05,-.018),(.709,s*.15,-.044,.073,.076,-.019),(.873,s*.117,-.026,.084,.088,.015),(.928,s*.107,-.012,.062,.069,.009)],.009,.78)
 actuator('Hamstring',P(.149,.009,.559),P(.108,.067,.889),.028,D)
 hose('Femoral drive harness',[P(.114,.047,.885),P(.157,.078,.84),P(.175,.066,.725),P(.173,.029,.624),P(.159,-.012,.552)],.007)
 loft('Thigh underplate',D,[(.584,s*.153,-.067,.043,.046,-.018),(.627,s*.153,-.066,.047,.048,-.018)],.004)
 loft('Thigh band',A,[(.6,s*.153,-.069,.044,.05,-.018),(.612,s*.153,-.069,.045,.052,-.018)],.002)
 plate('Thigh split',G,[P(.202,-.034,.843),P(.223,-.042,.722),P(.196,-.04,.631),P(.196,.002,.724)],P(-.019,0,0))
 rod('Thigh datum',P(.206,-.035,.845),P(.216,-.041,.786),.006,A)
 shin=joint('Knee.'+side,P(.153,-.048,.544),leg)
 axle(P(.153,-.048,.544),.057,.061,s)
 loft('Patella',W,[(.487,s*.159,-.096,.033,.033),(.544,s*.153,-.11,.054,.045),(.597,s*.151,-.09,.04,.038)],.008)
 rod('Tibia',P(.194,.001,.126),P(.153,-.048,.54),.033,D,.047)
 loft('Calf engine',G,[(.242,s*.185,.012,.039,.048),(.405,s*.168,.012,.066,.086),(.487,s*.159,-.014,.052,.06)],.007)
 loft('Shin blade',W,[(.167,s*.194,-.032,.021,.029),(.282,s*.187,-.035,.046,.044),(.442,s*.164,-.058,.066,.067,-.024),(.482,s*.159,-.065,.043,.041,-.012)],.006)
 actuator('Achilles',P(.194,.03,.123),P(.168,.077,.396),.023,A)
 for k in range(4):
  z=.161+.013*k
  rod('Ankle gaiter',P(.19,0,z),P(.19,0,z+.008),.038,G)
 for k in range(4):
  z=.33+.016*k
  y=-.1-.0045*k
  plate('Shin cooling slots',G,[P(.159,y,z),P(.194,y,z),P(.194,y-.002,z+.006),P(.159,y-.002,z+.006)],(0,.022,0),.001)
 rod('Knee drive cap',P(.222,-.048,.544),P(.226,-.048,.544),.016,A)
 rod('Knee lock',P(.226,-.048,.544),P(.229,-.048,.544),.009,D,N=6)
 rod('Calf track',P(.228,-.032,.323),P(.231,-.051,.433),.007,D)
 foot=joint('Ankle.'+side,P(.194,0,.123),shin)
 axle(P(.194,0,.123),.046,.046,s)
 loft('Instep',G,[(.039,s*.194,-.053,.058,.115),(.08,s*.194,-.046,.056,.1),(.126,s*.194,-.038,.042,.062)],.006)
 loft('Heel brake',D,[(.009,s*.194,.046,.047,.047),(.042,s*.194,.049,.053,.057),(.105,s*.194,.035,.042,.035)],.006)
 for k in [-1,1]:
  x=s*.194+k*.034
  loft('Split sole',D,[(.008,x,-.142,.031,.068),(.031,x,-.15,.033,.082),(.049,x,-.143,.032,.079)],.005)
  for i in range(4):
   y=-.20+i*.038
   rod('Sole tread',(x-.032,y,.023),(x+.032,y,.023),.007,G)
  loft('Toe cap',W,[(.042,x,-.15,.032,.079),(.061,x,-.154,.032,.07),(.094,x,-.107,.026,.04)],.005)
 loft('Heel spring',A,[(.037,s*.194,.086,.044,.022),(.066,s*.194,.088,.047,.025),(.14,s*.194,.056,.026,.013)],.005)
 foot.rotation_euler.z=s*.13
 arm.rotation_euler.x=s*.095
 fore.rotation_euler.x=-.09
head.rotation_euler.z=.13
C=collection('05 | Studio • hide for inspection')
J=None
floor=mat('Studio slate',(.096,.125,.162),.02,.54)
loft('Stage',floor,[(-.04,0,0,30,30),(.006,0,0,30,30)],0,1)
world=b.data.worlds.new('Softbox');sc.world=world;world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.29,.36,.45,1)
def aim(o,at):o.rotation_euler=(V(at)-o.location).to_track_quat('-Z','Y').to_euler()
for i,(pos,power,size,col) in enumerate([((-2,-3,3.6),230,2.4,(1,.9,.8)),((2,-1,2),95,2,(.65,.82,1)),((1,2,3),335,1.4,(.72,.89,1))]):
 d=b.data.lights.new('Softbox','AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=col
 o=obj('Softbox',d,pos,None);aim(o,(0,0,1))
cam=obj('Portrait',b.data.cameras.new('Portrait'),(2.6,-5,2),None);sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=2.09;aim(cam,(0,0,.91))
sc.render.engine='CYCLES';sc.cycles.samples=10;sc.cycles.use_denoising=True
sc.render.resolution_x=1200;sc.render.resolution_y=1680;sc.render.resolution_percentage=100
sc.view_settings.look='AgX - Medium High Contrast'
for o in C.objects:o.hide_set(True)
for a in b.context.screen.areas:
 if a.type=='VIEW_3D':
  sp=a.spaces.active;sp.shading.color_type='MATERIAL';sp.overlay.show_overlays=False;sp.region_3d.view_location=(0,0,.91);sp.region_3d.view_distance=2.9;sp.region_3d.view_rotation=cam.rotation_euler.to_quaternion();sp.region_3d.view_perspective='ORTHO'
sc.render.filepath='//Kestrel.png'
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=out+'/Kestrel.blend')
for name,pos,target,width in [ ('Hero',(-1.8,-3,1.8),(0,-.02,1.3),1.31),('Kestrel',(-2.8,-5,2),(0,0,.91),2.04),('Rear',(2.9,5,2),(0,0,.91),2.04),('Sensor',(.95,-1.6,1.89),(0,-.025,1.5),.79),('Winch',(-2,-1,1.43),(-.334,-.08,.97),.44),('Coolant',(-1,2,1.97),(0,.08,1.32),.8)]:
 cam.location=pos;aim(cam,target);cam.data.ortho_scale=width
 sc.render.filepath='//'+name+'.png'
 sc.render.resolution_y=1200 if width<2 else 1680
 b.ops.render.render(write_still=True)
