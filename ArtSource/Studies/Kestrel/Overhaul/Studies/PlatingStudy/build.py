import bpy as b,bmesh,os,math as m
from mathutils import Matrix,Vector as V
from pathlib import Path
folder=Path(__file__).resolve().parent
source=folder.parents[1]/'Kestrel.blend'
names=['01_Peregrine','02_Bastion','03_Survey']
helmet='Helmet | Continuous shell'
visor='Visor • panoramic'
stern='Rib cage | Fitted sternum'
def start(index):
 global ob,sc,col,mats,dg,R,label,hosts,base
 b.ops.wm.open_mainfile(filepath=str(source))
 sc=b.context.scene;ob=b.data.objects;dg=b.context.evaluated_depsgraph_get()
 R=ob['Head'].matrix_world.to_3x3()
 label=names[index];mats=list(b.data.materials)
 col=b.data.collections.new('06 | '+label);sc.collection.children.link(col)
 hosts={}
 base={o.name:(o.matrix_world.copy(),len(o.data.vertices)) for o in sc.objects if o.type=='MESH'}
 nt=ob[visor].data.materials[0].node_tree
 em=nt.nodes.get('Principled BSDF').inputs['Emission Strength']
 nt.links.remove(em.links[0]);em.default_value=0
def mesh(name,vs,fs,mat,parent,edge=0):
 me=b.data.meshes.new(name)
 inv=parent.matrix_world.inverted()
 me.from_pydata([inv@(p*.001) for p in vs],[],fs)
 me.materials.append(mats[mat])
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 bm.to_mesh(me);bm.free();me.update()
 for p in me.polygons:p.use_smooth=True
 me.set_sharp_from_angle(angle=.65)
 o=ob.new(name,me);col.objects.link(o);o.parent=parent
 if edge:
  if label.startswith("01"):edge=min(edge,.24)
  if name=="Rear guard":edge=.23
  mod=o.modifiers.new('Edge roll','BEVEL');mod.width=edge*.001;mod.segments=3;mod.angle_limit=.65;mod.harden_normals=True
  wn=o.modifiers.new('Planar highlights','WEIGHTED_NORMAL');wn.keep_sharp=True;wn.weight=20
 return o
def project(host,x,y,top,side):
 if host not in hosts:
  a=ob[host];hosts[host]=(a,a.matrix_world.inverted(),a.evaluated_get(dg))
 a,inv,evalo=hosts[host]
 p=V((x,y,2000)) if top else V((x,-450,y))
 d=V((0,0,-1)) if top else V((0,1,0))
 if top=='lateral':p=V((side*460,x*side,y));d=V((-side,0,0))
 if a.parent==ob['Head']:p=R@p;d=R@d
 ok,v,n,i=evalo.ray_cast(inv@(p*.001),inv.to_3x3()@d)
 if not ok:raise ValueError((host,x,y))
 return (a.matrix_world@v)*1000,-d
def panel(host,name,rows,mat=0,side=1,top=False,lift=0,edge=.7,crown=0):
 # Cross sections give station, lower edge, upper edge and outer depth in mm.
 par=ob[host].parent or ob['UpperChest']
 cols=[];vs=[];fs=[]
 for a,c in zip(rows,rows[1:]):
  count=max(1,m.ceil(max(abs(a[j]-c[j]) for j in range(3))/4))
  cols.extend([tuple(u+(v-u)*k/count for u,v in zip(a,c)) for k in range(count)])
 cols.append(rows[-1]);nx=len(cols);ny=max(3,m.ceil(max(r[2]-r[1] for r in rows)/4)+1)
 for i,(x,lo,hi,h) in enumerate(cols):
  for j in range(ny):
   t=j/(ny-1);y=lo*(1-t)+hi*t
   p,d=project(host,x*side,y,top,side)
   ln=lift if not callable(lift) else lift(x,y)
   face=p+d*(ln+h+4*t*(1-t)*crown)
   if name.startswith('Brow') or name=='Intake':
    local=R.inverted()@face
    local.y=-188+.0039*x*x+(.00000015*x**4)+.42*(y-1700)+.006*(y-1700)**2
    if name=='Brow edge':local.y+=2
    if name=='Intake':
     p=R@local;local.y-=1.25
    face=R@local
   vs.extend([p+d*(ln-.85),face])
 for i in range(nx):
  for j in range(ny):
   k=2*(i*ny+j);u=k+ny*2
   if i<nx-1 and j<ny-1:
    fs.extend([(k,u,u+2,k+2),(k+1,u+1,u+3,k+3)])
   if i in (0,nx-1) and j<ny-1:fs.append((k,k+1,k+3,k+2))
   if j in (0,ny-1) and i<nx-1:fs.append((k,k+1,u+1,u))
 return mesh(name,vs,fs,mat,par,edge)
def disc(name,center,axis,profile,mat,n=48,edge=.35,parent='Head'):
 axis=V(axis).normalized();u=V((0,0,1)).cross(axis).normalized();v=axis.cross(u)
 vs=[R@(V(center)+z*axis+r*(u*m.cos(j*m.tau/n)+v*m.sin(j*m.tau/n))) for z,r in profile for j in range(n)]
 fs=[tuple(range(n)),tuple(range(len(vs)-n,len(vs)))]
 for i in range(len(profile)-1):
  for j in range(n):
   k=i*n+j;q=i*n+(j+1)%n;fs.append((k,q,q+n,k+n))
 return mesh(name,vs,fs,mat,ob[parent],edge)
def optic(center,axis,r):
 for name,z0,z1,r0,r1,mat in [('Bezel',-10,4,1,1,2),('Seat',4,6,.9,.84,6),('Aperture',6,7,.8,.8,13),('Lens',7,7.8,.62,.54,3),('Emitter',7.8,8.1,.36,.34,5)]:
  disc(name,center,axis,[(z0,r*r0),(z1,r*r1)],mat,edge=.15)
def visorbar(rows,s):
 panel(visor,'HUD',rows,5,s,edge=.12)
def crownrail(rows,s,mat=0,depth=1):
 panel(helmet,'Crown gasket',[(x,a,b,depth) for x,a,b,z in rows],1,s,True,edge=.35)
 panel(helmet,'Crown',rows,mat,s,True,lift=depth,edge=.95,crown=2)
def plates(s,style):
 shoulder='Shoulder cap'+('.001' if s==1 else '')
 thigh='Femur | Inlaid thigh armor'+('.001' if s==1 else '')
 def apply(host,rows,mat=0,c=1):
  panel(host,'Panel reveal',[(x,a,b,1.7) for x,a,b,z in rows],17,s,edge=.42)
  panel(host,'Armor facet',rows,mat,s,lift=1.7,edge=.94,crown=c)
 if style==0:
  apply(stern,[(10,1398,1407,3),(26,1398,1416,5),(75,1406,1448,6),(85,1414,1449,5),(91,1427,1446,2)])
  panel(shoulder,'Shoulder tip',[(199,1425,1428,1),(231,1434,1440,1),(253,1451,1453,1)],7,s,edge=.18)
  panel(stern,'Chest slash',[(12,1390,1393,1),(70,1397,1402,1),(86,1403,1405,1)],4,s,edge=.15)
  apply(shoulder,[(188,1435,1459,2),(201,1432,1470,5),(233,1444,1471,6),(262,1461,1466,3)])
  apply(thigh,[(114,678,705,2),(131,672,744,3),(170,737,823,5),(190,801,818,2)])
  panel(thigh,'Thigh slash',[(124,653,659,1),(152,684,694,1),(185,745,747,1)],4,s,edge=.2)
 elif style==1:
  for z in [1252,1283]:
   apply(stern,[(4,z+2,z+20,6),(13,z,z+23,8),(53,z+10,z+34,8),(107,z+25,z+47,4),(117,z+36,z+46,3)],8)
  apply(shoulder,[(188,1417,1451,4),(198,1407,1464,10),(242,1409,1463,10),(266,1421,1450,6)],8,0)
  for z in [655,713,771]:
   apply(thigh,[(90,z+13,z+38,4),(102,z,z+47,6),(167,z,z+47,7),(188,z+11,z+39,3)],8)
  for i in range(3):
   x=202+i*13
   panel(shoulder,'Shoulder rank',[(x,1421,1448,1),(x+6,1421,1448,1)],2,s,lift=11.7,edge=.2)
 else:
  apply(stern,[(28,1405,1441,3),(39,1397,1450,3),(80,1397,1450,3),(95,1407,1435,3)],7,0)
  for j in range(3):
   x=45+j*13
   panel(stern,'Status bars',[(x,1410,1437,1),(x+6,1410,1437,1)],4 if j==2 else 6,s,lift=4.7,edge=.2)
  apply(shoulder,[(193,1431,1450,3),(206,1424,1464,5),(244,1426,1464,5),(255,1435,1452,3)],7)
  apply(thigh,[(124,659,805,2),(136,645,822,4),(155,657,814,4),(163,695,789,2)],7,0)
  panel(thigh,'Track',[(138,678,802,1),(145,685,809,1)],4,s,lift=5.7,edge=.2)

def design(i):
 for s in [-1,1]:
  plates(s,i)
  if i==0:
   crownrail([(9,-140,52,2),(16,-138,89,6),(32,-120,74,14),(45,-80,42,6),(51,-66,28,2)],s)
   panel(helmet,'Crown blade',[(20,-120,76,1.3),(25,-114,70,1.3)],4,s,True,lambda x,y:7+(x-16)*.5+2*(1-((y+22)/102)**2),edge=.22)
   panel(helmet,'Brow wing',[(1.2,1687,1714,20),(12,1682,1726,21),(54,1696,1742,15),(80,1707,1745,10),(94,1718,1734,4)],0,s,crown=3,edge=1.3)
   panel(helmet,'Brow edge',[(1.2,1682,1688,18),(12,1679,1684,18),(54,1692,1698,13),(80,1703,1708,9),(92,1713,1719,3)],7,s,edge=.6)
   visorbar([(8,1646,1649,1),(21,1645,1656,1),(71,1658,1662,1),(84,1664,1665,1)],s)
   panel(visor,'Cheek blade',[(14,1575,1579,3),(38,1580,1604,7),(71,1602,1635,9),(81,1620,1638,3)],0,s,crown=2)
   panel(helmet,'Swept temple', [(-80,1712,1716,2),(-54,1706,1728,5),(16,1712,1738,8),(72,1741,1745,3)],7,s,'lateral',edge=.55)
   panel(helmet,'Sweep inset',[(-42,1713,1716,1),(14,1720,1727,1),(56,1736,1738,1)],4,s,'lateral',lambda x,y:5+(x+54)*3/70 if x<16 else 8-(x-16)*5/56,edge=.18)
   for j in range(3):
    x=57+j*8
    panel(helmet,'Temple slit',[(x,-104+j*8,-45+j*6,1.5),(x+4,-98+j*8,-40+j*6,1.5)],7,s,True,edge=.28)
  elif i==1:
   crownrail([(3,-111,66,9),(15,-120,75,12),(50,-103,70,12),(72,-66,46,6)],s,8)
   for j in range(3):
    x=49+13*j
    panel(visor,'Jaw flank',[(x,1596+j*6,1629,8),(x+9,1601+j*6,1634,7)],2,s,edge=1)
   visorbar([(3,1647,1657,1),(54,1647,1657,1),(72,1649,1655,1)],s)
   for j in range(2):
    x=76+j*9
    visorbar([(x,1648,1656,1),(x+5,1648,1656,1)],s)
   panel(helmet,'Rear guard',[(49,1641,1712,6),(55,1626,1723,9),(70,1621,1722,9),(78,1639,1713,5)],8,s,'lateral',edge=1.5)
   for z in (1651,1665,1679,1693):
    panel(helmet,'Exhaust',[(55,z,z+6,1),(70,z+3,z+9,1)],13,s,'lateral',lift=9,edge=.3)
   disc('Receiver shroud',(s*114,-7,1639),(s,0,0),[(-3,43),(5,43),(9,37)],8,8,1.5)
   disc('Hub',(s*114,-7,1639),(s,0,0),[(9,27),(13,25)],2,8)
   disc('Cap',(s*114,-7,1639),(s,0,0),[(13,17),(14,17)],4,8)
   disc('Core',(s*114,-7,1639),(s,0,0),[(14,13),(15,12)],13,8)
  else:
   crownrail([(29,-130,56,3),(34,-123,78,5),(45,-113,75,5),(50,-96,53,2)],s,7)
   panel(helmet,'Temple rail',[(52,1707,1734,2),(63,1704,1740,5),(88,1715,1734,4)],7,s,edge=.75)
   panel(visor,'Mandible',[(32,1583,1595,4),(50,1588,1620,6),(70,1600,1622,5),(78,1622,1628,2)],8,s,edge=.8)
   panel(helmet,'Tracker band',[(43,1680,1696,3),(56,1668,1697,4),(76,1669,1697,4)],7,s,'lateral',edge=.6)
   for j in range(3):
    x=56+6*j
    panel(helmet,'Tracker lamp',[(x,1676,1689,1),(x+3,1676,1689,1)],5 if j==0 else 6,s,'lateral',lift=4,edge=.25)
   if s==-1:visorbar([(1,1644,1650,1),(60,1644,1650,1),(80,1646,1648,1)],s)
 if i==0:
  panel(helmet,'Keel', [(-6,-148,58,3),(6,-148,58,3)],7,top=True,edge=.6)
 elif i==1:
  panel(helmet,'Brow block',[(-87,1690,1722,8),(-70,1682,1730,12),(-35,1687,1737,16),(35,1687,1737,16),(70,1682,1730,12),(87,1690,1722,8)],8,edge=1.25)
  for j in range(-2,3):
   x=j*10
   panel(helmet,'Intake',[(x-2.5,1698,1723,1.5),(x+2.5,1698,1723,1.5)],13,edge=.32)
  panel(visor,'Jaw gasket',[(-49,1585,1617,6),(-34,1568,1627,10),(34,1568,1627,10),(49,1585,1617,6)],1,edge=1.3)
  panel(visor,'Respirator',[(-44,1585,1614,10),(-30,1572,1622,16),(30,1572,1622,16),(44,1585,1614,10)],8,lift=5,edge=1.4)
  for j in range(-3,4):
   x=j*8
   panel(visor,'Grille',[(x-2.3,1583,1612,1.4),(x+2.3,1583,1612,1.4)],13,lift=21,edge=.36)
  panel(helmet,'Spine',[(-5,-114,73,7),(5,-114,73,7)],2,top=True,edge=.5)
 else:
  panel(helmet,'Survey stripe',[(-9,-155,88,1),(9,-155,88,1)],4,top=True,edge=.18)
  panel(visor,'Camera plinth',[(1,1637,1663,5),(14,1627,1671,7),(60,1627,1671,10),(76,1639,1663,8)],7,edge=1)
  optic((36,-168,1650),(.14,-1,0),24)
  optic((69,-156,1655),(.4,-1,0),8)
  optic((68,-157,1637),(.4,-1,0),6)
  disc('Mast base',(110,-4,1639),(1,0,0),[(1,31),(14,30),(18,25)],7)
  disc('Mast tie',(110,-4,1639),(1,0,0),[(18,17),(20,16)],6)
  disc('Mast face',(110,-4,1639),(1,0,0),[(20,13),(22,13)],4)
  for y,l in [(3,165),(-10,112)]:
   p=(121,y,1653);d=(.04,.32,1)
   disc('Antenna root',p,d,[(0,6),(25,6),(33,4.5)],2)
   disc('Antenna',p,d,[(32,3.6),(l,2.4)],13)
   disc('Beacon',p,d,[(l-9,2.8),(l,2.8)],4)
 b.context.view_layer.update()
 for n,(M,count) in base.items():
  assert len(ob[n].data.vertices)==count and max(abs(x-y) for a,c in zip(ob[n].matrix_world,M) for x,y in zip(a,c))<.00001

def render(res,samples):
 cam=sc.camera
 prefs=b.context.preferences.addons['cycles'].preferences
 prefs.compute_device_type='OPTIX';prefs.refresh_devices()
 for d in prefs.devices:d.use=d.type=='OPTIX'
 sc.cycles.device='GPU';sc.render.resolution_percentage=100;sc.render.resolution_x=res;sc.render.resolution_y=res
 sc.cycles.samples=samples;sc.render.use_persistent_data=True
 cam.data.type='ORTHO';cam.data.clip_start=.001
 for n,t,d,size in [('Head',(0,-.028,1.67),(.74,-1,.24),.392),('Front',(0,-.035,1.51),(.13,-1,.1),.71),('Body',(0,-.02,.914),(.42,-1,.14),1.97),('Rear',(0,-.02,1.53),(.73,1,.32),.77)]:
  cam.location=V(t)+V(d).normalized()*3;cam.rotation_euler=(-V(d)).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=size
  sc.render.resolution_x=int(res*.64) if n=='Body' else res
  sc.render.filepath=str(folder/(label+n+'.png'))
  b.ops.render.render(write_still=True)
def inspect():
 from mathutils.bvhtree import BVHTree
 def tree(o):
  a=o.evaluated_get(dg);me=a.data
  return BVHTree.FromPolygons([a.matrix_world@v.co for v in me.vertices],[f.vertices[:] for f in me.polygons],epsilon=0)
 targets=list(col.objects)+[ob[n] for n in [helmet,visor,stern,'Ear | Receiver cartridge','Ear | Receiver cartridge.001','Shoulder cap','Shoulder cap.001','Femur | Inlaid thigh armor','Femur | Inlaid thigh armor.001']]
 trees={o:tree(o) for o in targets}
 for o in col.objects:
  a=o.evaluated_get(dg);me=a.data
  sl=sum(t.area<1e-12 for t in me.loop_triangles)
  bm=bmesh.new();bm.from_mesh(me);nm=sum(not e.is_manifold or not e.is_contiguous for e in bm.edges);bm.free()
  pairs=[(i,j) for i,j in trees[o].overlap(trees[o]) if i<j and not set(me.polygons[i].vertices).intersection(me.polygons[j].vertices)]
  touch=any(trees[o].overlap(trees[p]) for p in targets if o!=p)
  assert not (sl or nm or pairs or not touch),o.name
for index in range(3):
 start(index)
 design(index)
 print(label)
 inspect()
 b.context.preferences.filepaths.save_version=0
 b.ops.wm.save_as_mainfile(filepath=str(folder/(label+'.blend')),compress=True)
 render(1050,18)
