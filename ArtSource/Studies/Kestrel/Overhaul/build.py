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
 # Offset local sampling per part so matching panels age independently.
 # Object Info's random value is constant as the rigid part moves.
 phase=node('VectorMath');phase.operation='SCALE'
 phase.inputs[0].default_value=(2.37,3.83,1.49)
 link(node('ObjectInfo').outputs['Random'],phase.inputs['Scale'])
 coords=node('VectorMath');coords.operation='ADD';coords.name='Finish coordinates'
 link(node('TexCoord').outputs['Object'],coords.inputs[0])
 link(phase.outputs[0],coords.inputs[1])
 co=coords.outputs[0]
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
T=mat('08 | Storm enamel',(.065,.127,.165),.48,.28)
E=mat('09 | Bone enamel',(.43,.54,.58),.42,.34)
# Use curvature for exposed edges and a finer broken paint layer.
for ma in (W,A,G):
 t=ma.node_tree;bs=t.nodes.get('Principled BSDF')
 link=t.links.new
 base=bs.inputs[0].links[0].from_socket
 geo=t.nodes.new('ShaderNodeNewGeometry')
 mix=t.nodes.new('ShaderNodeMixRGB')
 mask=t.nodes.new('ShaderNodeValToRGB')
 mask.color_ramp.elements[0].position=.517
 mask.color_ramp.elements[1].position=.61
 mask.color_ramp.elements[1].color=(.58,.58,.58,1)
 # Break up edge exposure with the same part-specific wear field.
 link(geo.outputs['Pointiness'],mask.inputs[0])
 exposure=node('MapRange')
 link(base.node.inputs[0].links[0].from_socket,exposure.inputs['Value'])
 exposure.inputs['To Min'].default_value=.35
 exposure.inputs['To Max'].default_value=1.65
 edge=node('Math');edge.operation='MULTIPLY'
 link(mask.outputs[0],edge.inputs[0]);link(exposure.outputs[0],edge.inputs[1])
 link(edge.outputs[0],mix.inputs[0])
 link(base,mix.inputs[1]);mix.inputs[2].default_value=(.32,.36,.37,1)
 link(mix.outputs[0],bs.inputs[0])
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
# Normal to the annular land goes through the wrist center.
roll_frame=Matrix.Rotation(-m.atan2(.094,.202375),3,'X')
def gauntlet_collar(v,faces,N,finishes):
 # Roll the ceramic into a compressed seal below a concentric steel
 # seat. Each ring follows the same pitch as the elbow bearing.
 # Drop from seat and radius in mm, finish on the span below.
 profile=[(9.5,48,W),(8.5,47.6,W),(7.9,46.8,E),(7.5,44.1,E),
          (7,44.1,rubber),(6.5,44.8,rubber),(5.7,45.1,rubber),
          (4.6,45.1,rubber),(3.8,44.7,rubber),(3.3,43.6,rubber),
          (.65,43.6,G),(.18,43.4,G),(0,42.9,G)]
 prev=4*N
 for j,(drop,radius,ma) in enumerate(profile):
  start=len(v) if j else prev
  for k in range(N):
   a=2*pi*k/N
   x=.303+.001*radius*cos(a)
   y=.001*radius*sin(a)
   point=V((x,0,1.033375))+roll_frame@V((0,y,-.001*drop))
   if not j:
    v[start+k]=point
    continue
   v.append(point)
   h=(k+1)%N
   finishes[len(faces)]=ma
   faces.append((prev+k,prev+h,start+h,start+k))
  prev=start

def gauntlet_hem(v,faces,N,finishes):
 # Run the rolled seal around the tilted wrist. The ceramic starts at
 # ring two, so the intake, display and elbow keep their original seats.
 # Fraction along the hem, radial adjustment in mm, finish below the ring.
 profile=[(.40,-1.4,G),(.44,-1.4,D),(.47,-.65,rubber),(.51,-.18,rubber),
          (.58,0,rubber),(.65,-.12,rubber),(.69,-.65,rubber),(.72,-.65,rubber),
          (.74,.85,E),(.79,1.18,E),(.85,1.2,W),(1,0,W)]
 prev=0
 for j,(t,delta,mat) in enumerate(profile):
  last=j==len(profile)-1
  start=2*N if last else N if j==0 else len(v)
  for k in range(N):
   if not last:
    p=V(v[k]).lerp(V(v[2*N+k]),t)
    a=2*pi*k/N
    p+=.001*delta*V((cos(a),sin(a),-.304*sin(a)))
    if j==0:v[start+k]=p
    else:v.append(p)
   h=(k+1)%N
   quad=(prev+k,prev+h,start+h,start+k)
   # Reuse the original spans to preserve the machined face indices.
   index=j*N+k if j<2 else len(faces)
   if j<2:faces[index]=quad
   else:faces.append(quad)
   finishes[index]=mat
  prev=start

def gauntlet_window(v,faces,N):
 # Replace the two outer shell quads with a continuous recessed status window.
 # Each row spans the crown of the arm, following the taper of the ceramic.
 del faces[3*N-1],faces[2*N]
 finishes={}
 def panel(indices,material):
  finishes[len(faces)]=material
  faces.append(indices)
 def row(h,width,depth):
  result=[]
  for side in (-1,0,1):
   def sample(j):
    return V(v[j*N]).lerp(V(v[j*N+side%N]),width if side else 0)
   result.append(len(v))
   v.append(sample(2).lerp(sample(3),h)-V((depth,0,0)))
  return result
 def span(a,b,material):
  for k in (0,1):panel((a[k],a[k+1],b[k+1],b[k]),material)
 lower=[3*N-1,2*N,2*N+1]
 upper=[4*N-1,3*N,3*N+1]
 # Shoulder of the pocket, brushed return, seal, and smoked display.
 for width,margin,depth,finish in [(.57,.055,0,W),(.49,.07,.0018,G),
                                    (.39,.084,.0018,H)]:
  lo=row(margin,width,depth);hi=row(1-margin,width,depth)
  span(lower,lo,finish);span(hi,upper,finish)
  panel((lower[0],lo[0],hi[0],upper[0]),finish)
  panel((lo[2],lower[2],upper[2],hi[2]),finish)
  lower,upper=lo,hi
 # The illuminated segments share the lens surface.
 sections=[row(h,.34,.003) for h in (.095,.16,.184,.215,.239,.27,.294,.905)]
 span(lower,sections[0],D)
 span(sections[-1],upper,D)
 panel((lower[0],*[r[0] for r in sections],upper[0]),D)
 panel((lower[2],upper[2],*[r[2] for r in reversed(sections)]),D)
 for i,(a,b) in enumerate(zip(sections,sections[1:])):
  span(a,b,indicator if i%2 else B)
 return finishes

# Height in mm on a 12 mm pitch, setback, finish above the fold.
# Fixed side reveals isolate each blade from the surrounding bezel.
louver_profile=((0,.007,D),(3.5,.007,D),(4.5,.0038,G),
                (6,.003,H),(7.4,.003,G),(10.7,.007,D))

def miter_vent(faces,finishes,index,reverse):
 # Split from the outside corner to the inside corner of each bevel.
 a,b,c,d=faces[index]
 if reverse:a,b,c,d=b,c,d,a
 faces[index]=(a,b,c)
 faces.append((a,c,d))
 finishes.append(finishes[index])

def gauntlet_intake(v,faces,N,finishes):
 # Replace four quads on the front of the gauntlet. Keep their indices
 # stable for the launcher web and the separate status window.
 start=2*N+22
 first=faces.index((start,start+1,start+1+N,start+N))
 def panel(indices,material):
  finishes[len(faces)]=material
  faces.append(indices)
 def point(col,h,depth):
  i=start+int(col)
  def sample(k):return V(v[k]).lerp(V(v[k+N]),h)
  p=sample(i).lerp(sample(i+1),col-int(col))
  v.append(p+V((0,depth,-.34*depth)))
  return len(v)-1
 def row(h,width,depth):
  return [point(col,h,depth) for col in (2-width,1,2,3,2+width)]
 def span(lower,upper,mat):
  for k in range(4):panel((lower[k],lower[k+1],upper[k+1],upper[k]),mat)
 lower=list(range(start,start+5))
 upper=[i+N for i in lower]
 # Sloped ceramic reveal and a narrow metal return around the opening.
 for j,(width,margin,depth,mat) in enumerate([(1.85,.265,0,W),(1.69,.285,.002,G),(1.58,.302,.0025,H)]):
  lo=row(margin,width,depth);hi=row(.96-margin,width,depth)
  if j==0:
   for k in range(4):faces[first+k]=(lower[k],lower[k+1],lo[k+1],lo[k])
  else:span(lower,lo,mat)
  span(hi,upper,mat)
  panel((lower[0],lo[0],hi[0],upper[0]),mat)
  panel((lo[-1],lower[-1],upper[-1],hi[-1]),mat)
  lower,upper=lo,hi
 # Each blade folds back into a shadowed throat. The end walls close
 # against the reveal so the grille remains part of the same casting.
 blades=[]
 for i in range(3):
  for h,d,mat in louver_profile:
   blades.append((row(.318+(i+h/12)*.108,1.48,d),mat))
 span(lower,blades[0][0],D)
 for (a,mat),(c,_) in zip(blades,blades[1:]):span(a,c,mat)
 span(blades[-1][0],upper,D)
 panel((lower[0],*[r[0] for r,_ in blades],upper[0]),D)
 panel((lower[-1],upper[-1],*[r[-1] for r,_ in reversed(blades)]),D)

def loft(n,ma,rows,r=.004,p=.67,N=32):
 fitted=n in ('Shoulder cap','Gauntlet','Scapula','Patella','Toe cap') or n.endswith(' shield') and ma==W
 if fitted:
  # Split the first span into a recessed seat, edge return and outer shell.
  start,end=rows[:2]
  def lip(f,shrink):
   row=[a+(c-a)*f for a,c in zip(start,end)]
   row[3]*=shrink;row[4]*=shrink
   return tuple(row)
  rows=[lip(0,.93),lip(.115,.956),lip(.17,1)]+rows[1:]
 v=[];f=[]
 def e(a):return m.copysign(abs(a)**p,a)
 for row in rows:
  z,x,y,w,h,*tilt=row
  # Author both gauntlets on +X so index zero is always the outer face.
  # Mirror the complete right shell, including the recessed lens, below.
  if n=='Gauntlet':x=abs(x)
  for i in range(N):
   a=2*pi*i/N;u=e(cos(a));t=e(sin(a))
   v.append((x+w*u,y+h*t,z+(tilt[0]*t if tilt else 0)+(tilt[1]*u if len(tilt)>1 else 0)))
 rolled_lip=n in ('Shoulder cap','Toe cap')
 if rolled_lip:
  # Roll both sides of the lip with continuous loops. An angle
  # bevel can start and stop partway around the tilted oval, shifting
  # the seal and ceramic boundaries by a bevel segment at those points.
  base,seal,lip_edge,wall,top=[[V(p) for p in v[j:j+N]] for j in range(0,len(v),N)]
  v=list(base)
  def rolled(prev,corner,nxt,lo,hi):
   for t in (0,.25,.5,.75,1):
    v.extend(b+(a-b)*lo*(1-t)**2+(c-b)*hi*t*t for a,b,c in zip(prev,corner,nxt))
  if n=='Shoulder cap':
   # A titanium lower rail, rolled rubber and a ceramic overhang.
   # Preserve the original eleven loops below the stripe.
   for h,mm in [(.31,-1),(.36,-1),(.41,-.25),(.48,.15),(.59,.15),
                (.66,-.4),(.70,-.4),(.73,1.6),(.80,2.35),(1,2.6)]:
    for k,(a,c) in enumerate(zip(base,lip_edge)):
     t=2*pi*k/N
     v.append(a.lerp(c,h)+.001*mm*V((cos(t),sin(t),0)))
  else:
   rolled(base,seal,lip_edge,.16,.24)
   rolled(seal,lip_edge,wall,.28,.032)
  for h in (.71,.83):
   v.extend(a.lerp(b,h) for a,b in zip(lip_edge,wall))
  v.extend(wall+top)
 for j in range(len(v)//N-1):
  for i in range(N):
   a=j*N+i;c=j*N+(i+1)%N;f.append((a,c,c+N,a+N))
 f.extend([list(reversed(range(N))),list(range(len(v)-N,len(v)))])
 window={}
 if n=='Gauntlet':
  caps=f[-2:]
  del f[-2:]
  # Round the widest section into the elbow taper. Start the roll just
  # above the display and finish tangent to the straight collar approach.
  collar_finish={}
  gauntlet_collar(v,f,N,collar_finish)
  cap=list(range(len(v)-N,len(v)))
  control=list(map(V,v[3*N:4*N]))
  prev=3*N
  for step in range(7):
   t=step/6
   start=len(v) if step else prev
   for k,b in enumerate(control):
    point=b+.085*(1-t)**2*(V(v[2*N+k])-b)+.48*t*t*(V(v[4*N+k])-b)
    if step:v.append(point)
    else:v[start+k]=point
   if step:
    for k in range(N):
     h=(k+1)%N
     f.append((prev+k,prev+h,start+h,start+k))
   prev=start
  for k in range(N):
   h=(k+1)%N
   f[3*N+k]=(prev+k,prev+h,4*N+h,4*N+k)
  window=gauntlet_window(v,f,N)
  # Cutting the window removes two quads before the collar.
  window.update({i-2:mat for i,mat in collar_finish.items()})
  gauntlet_intake(v,f,N,window)
  gauntlet_hem(v,f,N,window)
  f.extend([caps[0],cap])
  window[len(f)-1]=G
  if rows[0][1]<0:
   v=[(-x,y,z) for x,y,z in v]
   f=[face[::-1] for face in f]
  r=.0002
 body=mesh(n,v,f,ma,r)
 if fitted:
  body.data.materials.append(rubber if n=='Toe cap' else D);body.data.materials.append(E)
  seal_end,edge_end=(3,8) if rolled_lip else (1,2)
  for face in body.data.polygons[:edge_end*N]:
   face.material_index=1 if face.index<seal_end*N else 2
  body.data.polygons[-2].material_index=1
 if window:
  slots=[W,D,E,G,H,B,indicator,rubber]
  for material in slots[3:]:body.data.materials.append(material)
  for index,material in window.items():body.data.polygons[index].material_index=slots.index(material)
 if n=='Shoulder cap':
  body.data.materials.append(A)
  body.data.materials.append(G)
  body.data.materials.append(rubber)
  for face in body.data.polygons[:10*N]:
   face.material_index=(4,1,5,5,5,5,5,2,2,0)[face.index//N]
  for face in body.data.polygons[11*N:12*N]:face.material_index=3
 if rolled_lip:
  # Only round the underside and crown. Leave the rolled lip untouched.
  bevel=body.modifiers['Milled edges']
  bevel.limit_method='WEIGHT';bevel.width=.003 if n=='Shoulder cap' else .0012
  weights=body.data.attributes.new('bevel_weight_edge','FLOAT','EDGE')
  # Keep the tilted rim faces planar when cutting the bearing clearance.
  if n=='Shoulder cap':body.modifiers.new('Planar shoulder facets','TRIANGULATE')
  for edge in body.data.edges:
   a,b=(i//N for i in edge.vertices)
   if a==b and a in (0,13,14):weights.data[edge.index].value=1
 return body

# A matte rubber finish keeps the rounded seal distinct from the metal.
rubber=D.copy()
rubber.name='Limb | Compression seal'
seal_shader=rubber.node_tree.nodes.get('Principled BSDF')
roughness=seal_shader.inputs['Roughness']
rubber.node_tree.links.remove(roughness.links[0])
roughness.default_value=.68
seal_shader.inputs['Metallic'].default_value=0

def raise_plating(verts,faces,materials,panels,offset,winding=1,vertical=1,rolled=False,rim_direction=None,corner_run=None,seal_scale=1):
 # Lift the complete patch, including its machined details. Only the
 # perimeter splits into a seat, dark seal and exposed ceramic edge.
 boundary=set()
 for index in panels:
  face=faces[index]
  for a,c in zip(face,face[1:]+face[:1]):
   if (c,a) in boundary:boundary.remove((c,a))
   else:boundary.add((a,c))
 rim={a for a,c in boundary}
 # Inset the ceramic face along the surface, keeping the same silhouette.
 inward={i:V() for i in rim}
 for a,c in sorted(boundary):
  edge=V(verts[c])-V(verts[a])
  for i in (a,c):
   inward[i]+=offset(i,V(verts[i])).cross(edge).normalized()*winding
 # The limb seal rolls out from the casting, then tucks under the shell.
 # Distances along the plate and away from the casting are in millimetres.
 if rolled:
  profile=[(0,0,G),(.25,1.2,rubber),(1,2.1,rubber),(2.2,2.65,rubber),
           (3.5,2.65,rubber),(4.6,2.1,rubber),(5.1,2.1,rubber),(5.1,3.2,rubber),
           (4.4,3.55,E),(4.4,5.6,E),(5,6.45,E),(6.1,6.9,W)]
  loops=[{} for _ in profile]
  for i in sorted({i for index in panels for i in faces[index]}):
   p=V(verts[i]);normal=offset(i,p).normalized()
   if i not in rim:
    verts[i]=p+normal*(.0069*seal_scale)
    continue
   tangent=rim_direction(i,p) if rim_direction else inward[i].normalized()
   if corner_run and i==corner_run[0]:tangent=corner_run[1]
   for j,(run,rise,ma) in enumerate(profile):
    point=p+(.001*seal_scale)*(normal*rise+tangent*run)
    if j:
     loops[j][i]=len(verts);verts.append(point)
    else:
     loops[j][i]=i;verts[i]=point
  for index in panels:
   faces[index]=tuple(loops[-1].get(i,i) for i in faces[index])
  for a,c in sorted(boundary):
   for j,(lower,upper) in enumerate(zip(loops,loops[1:])):
    faces.append((lower[a],lower[c],upper[c],upper[a]))
    materials.append(profile[j+1][2])
  return
 top={};seal={};lip={}
 for i in sorted({i for index in panels for i in faces[index]}):
  p=V(verts[i]);delta=offset(i,p)
  if i in rim:
   seal[i]=len(verts);verts.append(p+delta*.30)
   trim=inward[i].normalized()*delta.length
   trim.z*=vertical
   lip[i]=len(verts);verts.append(p+delta*.57+trim*.07)
   top[i]=len(verts);verts.append(p+delta+trim*.96)
  else:
   verts[i]=p+delta
 for index in panels:
  faces[index]=tuple(top.get(i,i) for i in faces[index])
 for a,c in sorted(boundary):
  faces.extend([(a,c,seal[c],seal[a]),(seal[a],seal[c],lip[c],lip[a]),
                (lip[a],lip[c],top[c],top[a])])
  materials.extend([D,E,E])

def fitted_limb(name,stations,paint,bicep=False,vents=False):
 # Rings share vertices across the rear casting, return flange and ceramic.
 # Profile columns are height, lateral center, split line, width, front/rear radii.
 # Add lens and bezel boundaries between the original casting stations.
 # Keep the station index for the existing armor material transitions.
 levels=[(row,j) for j,row in enumerate(stations)]
 if vents:
  # Only the shin carries a recessed display and vent.
  axis,lo,hi=7,.242,.405
  ticks=[round(lo+d,5) for d in (.019,.022,.026,.029,.033,.036)]
  heights=[round(h,5) for h in (lo+.002,lo+.004,lo+.006,*ticks,hi-.006,hi-.004,hi-.002)]
  # A metal return around three recessed blades, like the gauntlet.
  folds={round(.336+(12*i+dz)*.001,5):(depth,ma)
         for i in range(3) for dz,depth,ma in louver_profile}
  heights.extend([.332,.334,.372,.374,.376,*folds])
  # Sample the long armor spans independently of the vent and lens cuts.
  heights.extend([.205,.218,.23,.295,.308,.32,.39,.398,.415,.425,.435,.445])
  for height in heights:
   if any(row[0]==height for row in stations):continue
   j=next(i for i,row in enumerate(stations) if row[0]>height)-1
   a,b=stations[j:j+2];t=(height-a[0])/(b[0]-a[0])
   levels.append(((height,*(u+(v-u)*t for u,v in zip(a[1:],b[1:]))),j))
  levels.sort()
 def shin_section(z):
  # Round each change in slope over a short interval, keeping the two
  # ends of the plate and the rear piston seats fixed.
  rows=stations[2:11]
  result=[]
  for values in list(zip(*rows))[1:]:
   slopes=[(v-u)/(b[0]-a[0]) for u,v,a,b in zip(values,values[1:],rows,rows[1:])]
   value=values[0]+slopes[0]*(z-rows[0][0])
   for row,before,after in zip(rows[1:-1],slopes,slopes[1:]):
    d=z-row[0];radius=.038
    ramp=(d+radius)**2/(4*radius) if abs(d)<radius else max(0,d)
    value+=(after-before)*ramp
   result.append(value)
  return result
 # Insert support columns only in the broad ceramic spans. Keep the
 # opening coordinates unchanged so the narrow bezel stays symmetric.
 supports={2.25:3.1,2.5:4.2,2.75:5.25,11.5:9.85,13.5:11.24,18.5:14.76} if vents else {}
 columns=sorted([*range(48),*supports])
 stride=len(columns)
 v=[];faces=[];mats=[]
 for j,((z,x,y,w,front,back),station) in enumerate(levels):
  smooth_front=vents and .192<=z<=.457
  if smooth_front:sx,sy,sw,sf,_=shin_section(z)
  for col_index,k in enumerate(columns):
   u=supports.get(k,k);depth=0
   if vents and abs(k-axis)<=4:
    col=abs(k-axis)
    offset=(0,1.02,1.19,1.45,1.76)[col]
    u=axis+.5+m.copysign(offset*.8,k-axis)
    margin=round(min(z-lo,hi-z)*1000)
    if margin>=2 and col<=3:
     depth=.003 if col<=1 and margin>=6 else .0018
   grille=vents and 12<=k<=20
   if grille:
    if k not in supports:u=(10.8,11.04,11.31,12,13,14,14.69,14.96,15.2)[k-12]
    if 13<=k<=19 and .332<=z<=.376:
     depth=.0018
     if 13.5<=k<=18.5 and .334<=z<=.374:
      depth=.00245
      if 14<=k<=18 and .336<=z<=.372:
       depth,vane=folds.get(z,(.007,D))
   # Keep the gasket narrow at the two sides of the casting.
   if k in (1,23):u=.54 if k==1 else 23.46
   # The outer bicep widens toward the elbow. Set the last two columns
   # forward at the hem to keep the seal in line with the edge above it.
   if bicep and station==3:
    u={22:21.55,23:22.82}.get(k,u)
   a=u*pi/24
   # Carry the bicep casting across both elbow uprights, then blend
   # the squared seat back into the oval arm above the trim.
   exponent=.39+.33*max(0,min(1,(z-1.148)/.029)) if bicep else .72
   def power(t):return m.copysign(abs(t)**exponent,t) if abs(t)>1e-8 else 0

   px,py,width,radius=x,y,w,front if k<=24 else back
   if smooth_front and k<=24:
    blend=min(1,k/3,(24-k)/3)
    px,py,width,radius=[u+(v-u)*blend for u,v in zip((x,y,w,front),(sx,sy,sw,sf))]
   if grille:
    # A parallel cut keeps the blade ends square through the taper.
    v.append(P(px-width*power(cos(a)),py-radius*power(sin(a))+depth,z))
   else:v.append(P(px-(width-depth)*power(cos(a)),py-(radius-depth)*power(sin(a)),z))
   if j==len(levels)-1:continue
   i=j*stride+col_index;q=j*stride+(col_index+1)%stride
   faces.append((i,q,q+stride,i+stride))
   mat=paint(station,k)
   if vents and 12<=k<20 and .33<=z<.378:
    border=min(0 if k in (12,19) else 1 if k in (13,18.5) else 2,
               round((z-.33)/.002),round((.378-levels[j+1][0][0])/.002))
    mat=G if border==0 else H if border==1 else vane if 14<=k<18 and .336<=z<.372 else D
   if vents and axis-4<=k<axis+4 and lo<=z<hi:
    border=min(3-int(abs(k+.5-axis)),round((z-lo)/.002),round((hi-levels[j+1][0][0])/.002))
    lit=any(lo<=z<hi for lo,hi in zip(ticks[::2],ticks[1::2]))
    mat=(G,H,D,indicator if lit else B)[border]
   mats.append(mat)
 # Offset along the uncut section, so vents keep their original depth.
 first,last=(3,9) if bicep else (2,10)
 panels=[j*stride+k for j,(_,station) in enumerate(levels[:-1])
         if first<=station<last for k in range(1,stride-25)]
 def outward(i,p):
  x,y=levels[i//stride][0][1:3]
  return V((p.x-s*x,p.y-y,0)).normalized()
 # Carry the full lower bevel up the taper at the outer corner.
 corner=(3*stride+23,V((-.35*s,-.78,1))) if bicep else None
 raise_plating(v,faces,mats,panels,outward,s,rolled=True,corner_run=corner)
 faces.extend([tuple(reversed(range(stride))),tuple(range(stride*(len(levels)-1),stride*len(levels)))])
 miters=set()
 if vents:
  for j,((z,*_),_) in enumerate(levels):
   for low,high,left,right in [(.33,.376,12,19),(.332,.374,13,18.5)]:
    if z not in (low,high):continue
    for k in (left,right):
     index=j*stride+columns.index(k)
     miters.update((index,len(faces)))
     miter_vent(faces,mats,index,(z==low)!=(k==left))
 # From the inside edge via the front to the outside is CCW on the left leg.
 part=mesh(name,v,faces if s>0 else [f[::-1] for f in faces],G)
 part.data.set_sharp_from_angle(angle=.80)
 slots=[G,W,D,E,T,A,H,rubber]+([B,indicator] if vents else [])
 for ma in slots[1:]:part.data.materials.append(ma)
 for f,ma in zip(part.data.polygons,mats):f.material_index=slots.index(ma)
 if vents:
  # Keep the bevel of each machined opening out of the ceramic shading.
  shell_edges=set()
  for face in part.data.polygons:
   if face.material_index==1:shell_edges.symmetric_difference_update(face.edge_keys)
   if face.index in miters:face.use_smooth=False
   row,col=divmod(face.index,stride)
   if row<len(levels)-1 and .33<=levels[row][0][0]<.378 and 12<=columns[col]<20:
    # Break shading across the folds, retaining the curvature across the width.
    for a,c in face.edge_keys:
     if a//stride==c//stride or columns[a%stride] in (13,13.5,14,18,18.5,19):
      shell_edges.add((a,c))
  for edge in part.data.edges:
   if edge.key in shell_edges:edge.use_edge_sharp=True
 return part
def knee_key(y,z,r):
 # The flats lock the shin drum to the axle. The fork and guard
 # ride independently on the round portions.
 return max(-r*.82,min(r*.82,y)),z

def knee_guard(center):
 # Continuous ceramic nose. Keep the carrier stations on the rear face.
 # Rows give height, half-width, nose depth and finish above.
 # Mirror the top lip's 3 mm rise and 6 mm setback below the seal.
 rows=[(.492,.031,.128,G),(.495,.034,.134,W),
       (.503,.037,.139,W),(.520,.045,.148,W),(.533,.051,.154,W),
       (.54,.053,.156,W),(.543,.054,.156,W),(.546,.054,.156,W),
       (.551,.054,.155,W),(.554,.053,.154,W),(.557,.052,.153,W),
       (.572,.048,.148,W),(.58,.045,.145,W),(.591,.039,.137,G),(.594,.036,.131,D)]
 verts=[];faces=[];materials=[];panels=[]
 for j,(z,w,nose,ma) in enumerate(rows):
  half=[(.32,.001),(.67,.005),(.76,.007),(.94,.015),(1,.023)]
  path=[]
  for side in (-1,1):
   for u,d in (reversed(half) if side<0 else half):
    rise=.009*u*max(0,1-abs(z-.548)/.042)
    path.append((center.x+side*w*u,-nose+d,z+rise))
  rear=min(.107,nose-.026)
  flare=max(0,min(1,(z-.495)/.025,(.591-z)/.019))
  outer=w*.96+flare*(.057-w*.96)*.58
  inner=outer-.018
  path.extend((center.x+dx,-rear,z) for dx in (outer,inner,-inner,-outer))
  count=len(path);start=len(verts);verts.extend(path)
  if not j:
   faces.append(tuple(reversed(range(count))));materials.append(G)
   continue
  for k in range(count):
   if k in (10,12) and 3<j<=len(rows)-4:continue
   if 2<=j<len(rows)-1 and k<9:panels.append(len(faces))
   a=start+k;b=start+(k+1)%count
   faces.append((a-count,b-count,b,a))
   mat=rows[j-1][-1]
   if k>=9:mat=G
   materials.append(mat)
 faces.append(tuple(range(start,len(verts))));materials.append(G)
 # Scale the shin's rolled seal to the smaller impact plate.
 first_roll=len(verts)
 raise_plating(verts,faces,materials,panels,lambda i,p:V((p.x-center.x,-.045,0)),
               rolled=True,seal_scale=.65)
 carrier_start=len(verts)
 # The two sides of the carrier grow directly out of the cap's rear
 # perimeter. Each tapers to a moving collar outboard of the thigh fork.
 for side in (-1,1):
  pair=(10,11) if side==1 else (13,12)
  def patch(face):
   faces.append(face if side==1 else face[::-1]);materials.append(G)
  # Leave the front sector of the moving collar open. Each bridge
  # ends on its actual rim vertices, with the pin bore uninterrupted.
  levels=range(3,len(rows)-3)
  arc=[m.asin((rows[j][0]-.546)*.66/.045) for j in levels]
  arc+=[arc[-1]+(2*pi+arc[0]-arc[-1])*k/36 for k in range(1,36)]
  circle=[]
  for angle in arc:
   circle.append(tuple(range(len(verts),len(verts)+4)))
   for x,r in [(.057,.045),(.049,.045),(.049,.0174),(.057,.0174)]:
    y,z=-r*cos(angle),r*sin(angle)
    verts.append((center.x+side*x,center.y+y,center.z+z))
  for i,p in enumerate(circle):
   q=circle[(i+1)%len(circle)]
   for k in range(1 if i<len(levels)-1 else 0,4):
    h=(k+1)%4
    patch((p[k],q[k],q[h],p[h]))
  previous=None
  for i,j in enumerate(levels):
   root=tuple(j*count+k for k in pair)
   rim=circle[i][:2]
   strip=[root]
   for step in range(1,6):
    t=step/6
    strip.append((len(verts),len(verts)+1))
    for a,c in zip(root,rim):
     x,y,z=verts[a];X,Y,Z=verts[c]
     # Ease out of the plate and flatten into the bearing cheeks.
     run=t*(.42+.58*t)
     verts.append((x+(X-x)*t*(1.25-.25*t),y+(Y-y)*run,Z+(z-Z)*(1-t)**2))
   strip.append(rim)
   for k in range(len(strip)-1):
    a,b=strip[k];c,d=strip[k+1]
    if previous is None:patch((a,b,d,c))
    else:
     p,q=previous[k];r,t=previous[k+1]
     patch((p,r,c,a));patch((t,q,b,d))
    if j==levels[-1]:patch((a,c,d,b))
   previous=strip
 guard=mesh('Patella | Impact shell',verts,faces,D,.0014)
 # Leave the modeled lip and rubber returns out of the carrier bevel.
 guard.modifiers['Milled edges'].limit_method='WEIGHT'
 bm=bmesh.new();bm.from_mesh(guard.data)
 weights=bm.edges.layers.float.new('bevel_weight_edge')
 for edge in bm.edges:
  if all(v.index<first_roll or v.index>=carrier_start for v in edge.verts) and edge.calc_face_angle(0)>.38:
   edge[weights]=1
 bm.to_mesh(guard.data);bm.free();guard.data.update()
 guard.data.set_sharp_from_angle(angle=.8)
 slots=[D,G,W,E,rubber]
 for ma in slots[1:]:guard.data.materials.append(ma)
 for poly,ma in zip(guard.data.polygons,materials):poly.material_index=slots.index(ma)

def rear_fastener(brace,x):
 # Fit a flat washer to the local slope across the whole head footprint.
 def surface(dx,dz):
  origin=V((x+dx,.15,.057+dz))
  hit,p,_,_=brace.ray_cast(origin-brace.location,V((0,-1,0)))
  if not hit:raise ValueError('Missing heel fastener seat')
  return p+brace.location
 center=surface(0,0)
 u=(surface(.006,0)-surface(-.006,0)).normalized()
 axis=(surface(0,.006)-surface(0,-.006)).cross(u).normalized()
 v=axis.cross(u)
 # Captive dark seat with a narrow machined bearing face.
 def turned(name,section,n,material):
  verts=[];faces=[]
  for j,(h,r,ma) in enumerate(section):
   for i in range(n):
    a=(i+.5)*2*pi/n
    verts.append(center+.001*(axis*h+r*(cos(a)*u+sin(a)*v)))
    if j:
     p=(j-1)*n+i;q=(j-1)*n+(i+1)%n
     faces.append((p,q,q+n,p+n))
  faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
  part=mesh(name,verts,faces,material)
  part.data.materials.append(H)
  for f in part.data.polygons[:-2]:
   f.material_index=int(section[f.index//n][2]==H)
  part.data.set_sharp_from_angle(angle=.48)
  return part
 turned('Heel | Captive washer',[(-3,8,D),(.32,8,D),(.56,7.8,H),(.56,7.45,H),
        (.98,7.45,H),(1.21,7.18,H),(1.21,5.65,D)],48,D)
 head=turned('Heel | Hex head',[(.85,6.45,G),(3.15,6.45,H),(3.72,5.75,G)],6,G)
 bevel=head.modifiers.new('Edge radius','BEVEL')
 bevel.width=.00016;bevel.segments=3
 head.modifiers.new('Flat lands','WEIGHTED_NORMAL')

def pad_bolts(sole,x,side,name,stations,z):
 # Sample the finished sidewall in the foot's rest space, before toe-out.
 wall=sole.evaluated_get(b.context.evaluated_depsgraph_get())
 for y in stations:
  start=V((x+side*.06,y,z))-sole.location
  hit,point,axis,_=wall.ray_cast(start,V((-side,0,0)))
  if not hit:raise ValueError('Missing bolt seat on '+sole.name)
  center=sole.location+point
  socket_bolt(name,center,axis)

def socket_bolt(name,center,axis,scale=1,finish=G):
 u=axis.cross(V((0,0,1))).normalized()
 v=axis.cross(u)
 # Continuous chamfered head with a recessed hex drive.
 verts=[];faces=[]
 for j,(depth,radius) in enumerate([(-.004,.0065),(.0013,.0065),(.0022,.0056),(.0022,.0028),(.0009,.0028)]):
  if name=='Knuckle' and depth<0:depth=-.0007
  for k in range(24):
   a=k*pi/12
   r=radius if j<3 else radius*cos(pi/6)/cos(a-(k//4+.5)*pi/3)
   verts.append(center+scale*(axis*depth+r*(u*cos(a)+v*sin(a))))
   if j:
    p=(j-1)*24+k;q=(j-1)*24+(k+1)%24
    faces.append((p,q,q+24,p+24))
 faces.extend([tuple(range(96,120)),tuple(reversed(range(24)))])
 head=mesh(name+' socket bolt',verts,faces,finish,.00014*scale)
 head.data.materials.append(D)
 for poly in head.data.polygons:
  if 72<=poly.index<=96:poly.material_index=1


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
def hose(name,points,r=.005,ma=D,elbow=False,straight_ends=False):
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
 if straight_ends:
  # Keep the jacket collinear through the ferrules, then bend smoothly.
  curve.use_fill_caps=False
  for i,j in [(1,0),(-2,-1)]:
   q=sp.bezier_points[i]
   direction=points[i]-points[j]
   sp.bezier_points[j].co=points[j]+direction.normalized()*r
   q.handle_left_type=q.handle_right_type='FREE'
   if j==0:
    q.handle_left=q.co-direction/3
    q.handle_right=q.co+direction
   else:
    q.handle_right=q.co-direction/3
    q.handle_left=q.co+direction
 if elbow:
  # Quarter-circle bend between straight runs, tangent at both ferrules.
  curve.use_fill_caps=False  # Both open ends terminate inside solid sockets.
  a,p,q,c=points
  for point in sp.bezier_points:
   point.handle_left_type=point.handle_right_type='VECTOR'
  k=4*(m.sqrt(2)-1)/3
  corner=p+V((q.x-p.x,0,0))
  sp.bezier_points[1].handle_right_type='FREE'
  sp.bezier_points[2].handle_left_type='FREE'
  sp.bezier_points[1].handle_right=p+(corner-p)*k
  sp.bezier_points[2].handle_left=q+(corner-q)*k
 curve.materials.append(ma);obj(name,curve,(0,0,0),J)
def ring(center,name,start,end,r,material,inner=.0132,axis_y=False):
 verts=[];faces=[]
 for x,radius in [(start,r),(end,r),(end,inner),(start,inner)]:
  for k in range(40):
   angle=k*pi/20
   p=V((x,radius*cos(angle),radius*sin(angle)))
   verts.append(center+(V((-p.y,p.x,p.z)) if axis_y else p))
 for k in range(160):
  nxt=k-k%40+(k+1)%40
  faces.append((k,nxt,(nxt+40)%160,(k+40)%160))
 mesh(name,verts,faces,material,.0008)
def pivot(name,pt,r):
 x,y,z=pt
 for a,c,w,ma in [(-1.6,1.6,.56,H),(-1.7,-1.52,.41,D),(1.52,1.7,.41,D)]:
  rod(name,(x+r*a,y,z),(x+r*c,y,z),w*r,ma,N=12,edge=.0006)
def cast_mount(name,center,axis,arm,r,host,spread):
 # Start with a straight bearing land. Sweep the rectangular section
 # into a quarter-round fillet sampled against the actual receiving skin.
 across=axis.cross(arm)
 def point(d,x,y):return center+arm*d+axis*x+across*y
 verts=[];faces=[]
 def add(p):
  verts.append(p);return len(verts)-1
 half=1.61*r
 cap=[]
 for sign in (-1,1):
  cap.append([add(point(-.81*r*sin(i*pi/24),sign*half,.81*r*cos(i*pi/24))) for i in range(25)])
 for i in range(24):faces.append((cap[0][i],cap[1][i],cap[1][i+1],cap[0][i+1]))
 # Sample the four sides at matching intervals so corners can soften
 # progressively without rounding over the cheeks beside the pin.
 outline=[]
 for a,c in [((-1,1),(1,1)),((1,1),(1,-1)),((1,-1),(-1,-1)),((-1,-1),(-1,1))]:
  for t in (0,.05,.11,.22,.375,.5,.625,.78,.89,.95):
   outline.append(tuple(u+(v-u)*t for u,v in zip(a,c)))
 def surface(x,y):
  hit,p,_,_=host.ray_cast(point(0,x,y)-host.location,arm)
  if not hit:raise ValueError('No mounting surface for '+name)
  return (p+host.location-center).dot(arm)
 run=[]
 for u,v in outline:
  x,y=half*u,.94*r*v
  run.append(surface(x,y))
 for step in range(-1,9):
  angle=max(0,step)*pi/16
  t=1-cos(angle)
  ring=[]
  for (u,v),d in zip(outline,run):
   x=half*u+spread[0]*t*u*(1-.23*v**6)
   y=(.855 if step<0 else .94)*r*v+spread[1]*t*v*(1-.23*u**6)
   reach=min(.70*r,max(.003,d-1.3*r))
   # Ease into the wall almost tangentially before crossing it.
   depth=.8*r if step<0 else surface(x,y)-reach*(1-sin(angle))+.00015*t**4
   ring.append(add(point(depth,x,y)))
  if step<0:
   faces.extend([(cap[0][0],cap[1][0],*ring[10::-1]),
                 (*cap[1],*ring[20:9:-1]),
                 (cap[1][-1],cap[0][-1],*ring[30:19:-1]),
                 (*reversed(cap[0]),ring[0],*ring[:29:-1])])
  else:
   for i in range(len(ring)):faces.append((last[i-1],last[i],ring[i],ring[i-1]))
  last=ring
 # Terminate inside the parent, on a plane clear of the fillet.
 end=max((verts[i]-center).dot(arm) for i in last)+.003
 base=[]
 for i in last:
  p=verts[i]
  base.append(add(p+arm*(end-(p-center).dot(arm))))
 for i in range(len(base)):faces.append((last[i-1],last[i],base[i],base[i-1]))
 faces.append(tuple(reversed(base)))
 part=mesh(name+' | Clevis',verts,faces,host.data.materials[0])
 bm=bmesh.new();bm.from_mesh(part.data)
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 bm.to_mesh(part.data);bm.free();part.data.update()
 return part

def root_shading(host,center,axis,arm,r,spread):
 # Preserve the uncut frame's shading across the small triangles created
 # by the union. Blend back to the fillet over its first millimetre.
 from mathutils.bvhtree import BVHTree
 from mathutils.geometry import barycentric_transform
 source=host.data
 source.calc_loop_triangles()
 points=[v.co.copy() for v in source.vertices]
 tris=[tuple(f.vertices) for f in source.loop_triangles]
 normals=[v.normal.copy() for v in source.vertices]
 tree=BVHTree.FromPolygons(points,tris,all_triangles=True)
 across=axis.cross(arm)
 def apply():
  data=host.data
  updates={}
  for v in data.vertices:
   local=v.co+host.location-center
   if not 0<local.dot(arm)<6*r:continue
   if abs(local.dot(axis))>1.61*r+spread[0]+.006 or abs(local.dot(across))>.94*r+spread[1]+.006:continue
   p,n,index,d=tree.find_nearest(v.co,.0015)
   if p is None or n.dot(arm)>-.25:continue
   tri=tris[index]
   normal=barycentric_transform(p,*(points[i] for i in tri),*(normals[i] for i in tri)).normalized()
   t=d/.0015
   updates[v.index]=(normal,(1-t)**2)
  custom=[]
  for loop,corner in zip(data.loops,data.corner_normals):
   n=corner.vector.copy()
   if loop.vertex_index in updates:
    target,t=updates[loop.vertex_index]
    if n.dot(target)>.45:n=n.lerp(target,t).normalized()
   custom.append(n)
  data.normals_split_custom_set(custom)
 return apply

def fork(name,pt,anchor,r,host=None,spread=(.008,.006),axis_y=False,relief=0):
 # Local frame along the support, with the cross-pin always transverse.
 center=V(pt);base=V(anchor);axis=V((0,1,0) if axis_y else (1,0,0))
 arm=base-center
 length=arm.length
 arm.normalize()
 across=axis.cross(arm)
 def pos(d,w,x):
  return center+arm*d+across*w+axis*x
 # Cut the eye slot from one tapered blank so both ears and the saddle
 # share a continuous outer face all the way to the frame.
 if host:
  casting=cast_mount(name,center,axis,arm,r,host,spread)
  b.context.view_layer.objects.active=casting
  casting.modifiers.new('Blank facets','TRIANGULATE')
  b.ops.object.modifier_apply(modifier='Blank facets')
 else:
  # Independent clevis.
  outline=[(length,-r),(length,r)]
  outline.extend((-.81*r*sin(i*pi/24),.81*r*cos(i*pi/24)) for i in range(25))
  casting=plate(name+' | Clevis',T,[pos(d,w,-1.61*r) for d,w in outline],axis*3.22*r,0)
 end=r*(1.23 if host else 1.52)
 # Slope the upper web away from the shaft as the elbow folds.
 slot=[(-1.1*r,-1.5*r),(end+relief,-1.5*r),(end,0),(end,1.5*r),(-1.1*r,1.5*r)]
 if not relief:slot.pop(2)
 form_part(casting,plate('Eye slot',T,[pos(d,w,-1.12*r) for d,w in slot],axis*2.24*r,0))
 finish_fork(name,casting,center,r,axis_y,host)
 if host:
  # The fork belongs to the frame, while pin, bushings and eye remain serviceable.
  casting.data.set_sharp_from_angle(angle=.68)
  shade=root_shading(host,center,axis,arm,r,spread) if name in ('Femur bracket','Humeral bracket','Calf trunnion') else None
  weld=host.modifiers.new('Cast mounting root','BOOLEAN')
  weld.operation='UNION';weld.solver='MANIFOLD';weld.object=casting
  host.modifiers.move(len(host.modifiers)-1,0)
  b.context.view_layer.objects.active=host
  b.context.view_layer.update()
  b.ops.object.modifier_apply(modifier=weld.name)
  bm=bmesh.new();bm.from_mesh(host.data)
  bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000002)
  bm.to_mesh(host.data);bm.free();host.data.update()
  if not len(host.data.polygons):raise ValueError('Empty casting: '+name)
  if shade:shade()
  b.data.objects.remove(casting,do_unlink=True)

def finish_fork(name,casting,center,r,axis_y,host):
 axis=V((0,1,0) if axis_y else (1,0,0))
 form_part(casting,rod('Pin bore',center-axis*2*r,center+axis*2*r,.44*r,T,edge=0,N=32))
 if host is None:
  bevel=casting.modifiers.new('Edge roll','BEVEL');bevel.width=.00085;bevel.segments=3
  casting.modifiers.new('Forged normals','WEIGHTED_NORMAL')
 for e in (-1,1):
  for label,a,b,radius,mat in [('Thrust race',.96,1.11,.64,H),('Retainer',1.61,1.7,.61,H)]:
   ring(center,name+' | '+label,*sorted((e*a*r,e*b*r)),radius*r,mat,.44*r,axis_y)
  rod(name+' | Hex',center+axis*(e*1.69*r),center+axis*(e*1.83*r),.46*r,D,N=6,edge=.0005)
 rod(name+' | Pin',center-axis*1.7*r,center+axis*1.7*r,.42*r,H,edge=.0004)
 if name=='Calf trunnion':return
 ring(center,name+' | Bush',-.95*r,.95*r,.56*r,D,.44*r,axis_y)

def elbow_casting(elbow):
 # Extended position in the bicep frame. Route the root below the bicep rim.
 turn=Matrix.Rotation(-m.radians(29),3,'X')
 pin=elbow+turn@V((0,.080,.070))
 axis=V((1,0,0))
 host=joint_casting('Ulna',elbow,'elbow')
 direction=turn@Matrix.Rotation(m.radians(14),3,'X')@V((0,1,0))
 start=elbow+direction*.098
 blank=cast_mount('Elbow rocker',start,axis,-direction,.016,host,(0,.006))
 # The first 50 cap vertices and 40 shoulder vertices of cast_mount
 # move together, leaving its sampled root fixed.
 # Sweep the bearing cheeks up to the pin while keeping the root tangent.
 for v in blank.data.vertices:
  if v.index<90:
   v.co=pin+Matrix.Rotation(m.radians(42),3,'X')@(v.co+blank.location-start)-blank.location
 blank.data.update()
 slot=plate('Rod clearance',G,[elbow+V((-.01792,y,z)) for y,z in [(-.01,-.09),(.15,-.09),(.15,.10),(-.01,.10)]],(.03584,0,0),0)
 form_part(blank,slot)
 finish_fork('Elbow rocker',blank,pin,.016,False,host)
 blank.data.set_sharp_from_angle(angle=.68)
 form_part(host,blank,'UNION')
 return host,pin

def elbow_tubes(drive,fixed,moving,paint,alloy,steel,seal):
 # The intermediate sleeve follows half the change in pin spacing.
 # Axial stations and bore radii are millimetres from the fixed pin.
 def tube(label,z0,z1,outer,inner,ma,slide=False):
  verts=[];faces=[]
  for z,radius in [(z0,outer),(z1,outer),(z1,inner),(z0,inner)]:
   for i in range(48):
    t=i*pi/24
    verts.append(V((radius*cos(t),radius*sin(t),z))*.001)
  for i in range(192):
   k=i-i%48+(i+1)%48
   faces.append((i,k,(k+48)%192,(i+48)%192))
  part=mesh(label,verts,faces,ma,.00022)
  part.parent=drive
  part.matrix_parent_inverse=Matrix.Identity(4)
  if slide:
   d=part.driver_add('location',2).driver
   v=d.variables.new();v.type='LOC_DIFF';v.name='span'
   v.targets[0].id=fixed;v.targets[1].id=moving
   d.expression=f'{part.location.z:.8f}+(span-0.1423)*0.5'
 tube('Elbow drive sleeve',25,113,16,12.15,paint)
 for z in (25,95,108):tube('Elbow drive gland',z,z+6,17,12.15,alloy)
 tube('Elbow slide',26,120,11.8,8.25,steel,True)
 tube('Elbow slide wiper',115,120,12.6,11.75,seal,True)

def piston_eye(label,drive,target,r,length,lip,axis_y=False,rod_side=False):
 # Split tracking into hinge rotation and lateral rod inclination.
 # The bore stays coaxial with the pin even on the offset leg drives.
 global J
 center=drive.location.copy()
 hinge=joint(label+' | Hinge',center,drive.parent)
 for part,lock in [(hinge,'LOCK_Y' if axis_y else 'LOCK_X'),
                   (drive,'LOCK_X' if axis_y else 'LOCK_Y')]:
  track=part.constraints.new('LOCKED_TRACK')
  track.target=target;track.lock_axis=lock;track.track_axis='TRACK_Z'
 drive.parent=hinge;drive.matrix_parent_inverse=Matrix.Translation(-center)
 eye,weights=eye_casting(label,center,r,length,lip,.95*r,.56*r,axis_y,rod_side)
 # Follow the inclined sleeve at the lip, fading to the rigid pin at the root.
 group=eye.vertex_groups.new(name='Neck')
 for idx,w in weights.items():group.add([idx],w,'REPLACE')
 hook=eye.modifiers.new('Rod alignment','HOOK')
 hook.object=drive;hook.vertex_group=group.name
 hook.matrix_inverse=Matrix.Translation(eye.location-center)
 J=drive

def eye_casting(label,center,r,length,lip,half,bore,axis_y=False,rod_side=False,cup=None):
 # Open a rectangular window in the developed bearing surface. Wrap
 # the perimeter into a round shoulder without a boolean or a pole.
 verts=[];faces=[];weights={}
 def add(x,y,z):
  verts.append(center+V((-y,x,z) if axis_y else (x,y,z)))
  return len(verts)-1
 def at(x,a,radius=r):return add(x,radius*sin(a),radius*cos(a))
 def join(a,b):
  for i in range(len(a)):faces.append((a[i-1],a[i],b[i],b[i-1]))
 n=16;count=64;arc=.94
 angles=[arc*(2*i/n-1) if i<n else arc+(2*pi-2*arc)*(i-n)/(count-n) for i in range(count)]
 grid={}
 for i in range(n+1):
  for j,a in enumerate(angles):
   if 0<i<n and 0<j<n:continue
   grid[i,j]=at(.91*half*(2*i/n-1),a)
 for i in range(n):
  for j in range(n,count):
   k=(j+1)%count
   faces.append((grid[i,j],grid[i+1,j],grid[i+1,k],grid[i,k]))
 # Roll both edges of the eye into flat annular thrust faces.
 for e,row in [(-1,0),(1,n)]:
  last=[grid[row,j] for j in range(count)]
  for x,rad in [(half-.0006,r),(half-.00018,r-.00018),(half,r-.0006),
                (half,bore+.00035),(half-.00035,bore)]:
   nxt=[at(e*x,a,rad) for a in angles]
   if e<0:join(last,nxt)
   else:join(nxt,last)
   last=nxt
  if e<0:left=last
  else:join(left,last)
 boundary=[grid[i,j] for i,j in ([(k,0) for k in range(n)]+[(n,k) for k in range(n)]+
                                 [(n-k,n) for k in range(n)]+[(0,n-k) for k in range(n)])]
 depth=(.12 if rod_side else .34)*r
 throat=lip if rod_side else .78*lip
 if cup:
  # Tangent to the first span of the turned socket, with no shoulder seam.
  z0,r0,_=cup[0];z1,r1,_=cup[1]
  depth=.004
  throat=lip-depth*(r1-r0)/(z1-z0)
 def sweep(t):
  row=[]
  for k in range(count):
   a=2*pi*k/count-3*pi/4
   x=.845*half*cos(a);y=.77*r*sin(a)
   z=m.sqrt(r*r-y*y)
   # Cubic tangent to the cylinder at the root and flaring into the collar.
   u=1-t
   root_scale=.76 if rod_side else .54
   q=V((x,y,z))*u**3+V((root_scale*x,root_scale*y,z+(1-root_scale)*y*y/z))*(3*u*u*t)
   q+=V((throat*cos(a),throat*sin(a),length-depth))*(3*u*t*t)
   q+=V((lip*cos(a),lip*sin(a),length))*t**3
   idx=add(*q);row.append(idx)
   if t:weights[idx]=t*t*(3-2*t)
  return row
 for j in range(13):
  row=sweep(j/12)
  join(boundary,row);boundary=row
 if rod_side:
  # Ease the edge into the chrome without flaring back out.
  for dz,dr in [(.00025,-.00008),(.0004,-.00036)]:
   row=[]
   for k in range(count):
    a=2*pi*k/count-3*pi/4
    idx=add((lip+dr)*cos(a),(lip+dr)*sin(a),length+dz)
    row.append(idx);weights[idx]=1
   join(boundary,row);boundary=row
 # Continue the eye's last loop around the retainer and into the ball seat.
 first=len(faces)
 if cup:
  for z,radius,_ in cup[1:]:
   row=[]
   for k in range(count):
    a=2*pi*k/count-3*pi/4
    row.append(add(.001*radius*cos(a),.001*radius*sin(a),length+.001*(z-z0)))
   join(boundary,row);boundary=row
 faces.append(tuple(boundary))
 eye=mesh(label+' | Eye',verts,faces,G)
 if cup:
  materials=list(dict.fromkeys([G]+[ma for _,_,ma in cup]))
  for ma in materials[1:]:eye.data.materials.append(ma)
  for i,(_,_,ma) in enumerate(cup):
   for face in eye.data.polygons[first+i*count:first+(i+1)*count]:
    face.material_index=materials.index(ma)
 eye.data.set_sharp_from_angle(angle=.55)
 return eye,weights

def shoulder_relief(cover,axis):
 # Sweep the chest clearance about the actual shoulder axle. The cut
 # flares away from the bearing, preserving the crown and outer silhouette.
 n=96
 # Follow the swept sternum closely near the bearing, then ease into
 # a short ceramic return over the liner at the crown.
 rings=[(.105,.145),(.140,.145),(.1655,.096),(.1655,.085),
        (.166,.081),(.167,.077),(.1685,.073),(.1705,.069),
        (.173,.065),(.176,.061),(.179,.057),(.182,.053),
        (.187,.046),(.187,.012),(.105,.012)]
 clearance=.0011
 verts=[P(x+clearance,axis.y+r*cos(i*2*pi/n),axis.z+r*sin(i*2*pi/n))
        for x,r in rings for i in range(n)]
 faces=[]
 for j in range(len(rings)):
  a=j*n;b=(j+1)%len(rings)*n
  for i in range(n):
   k=(i+1)%n
   face=(a+i,a+k,b+k,b+i)
   faces.append(face if s>0 else face[::-1])
 cutter=mesh('Shoulder clearance',verts,faces,W)
 for ma in (D,E):cutter.data.materials.append(ma)
 for face in cutter.data.polygons:
  radius=rings[face.index//n][1]
  face.material_index=0 if radius>.081 else 2 if radius>.073 else 1
 form_part(cover,cutter)

def drive_clearance(cover,x,z,r):
 # Mill the underside of the cover concentrically with the trunnion.
 start,end=(P(0,0,z),P(x,0,z)) if x else (P(.237,0,1.31),P(.237,0,z))
 cutter=rod('Temporary bore',start,end,r,D,edge=0,N=64)
 form_part(cover,cutter)

def form_part(cover,cutter,operation='DIFFERENCE'):
 cut=cover.modifiers.new('Machine casting','BOOLEAN')
 cut.operation=operation;cut.object=cutter
 b.context.view_layer.objects.active=cover
 b.context.view_layer.update()
 for mod in list(cover.modifiers):b.ops.object.modifier_apply(modifier=mod.name)
 b.data.objects.remove(cutter,do_unlink=True)

def hip_cowl():
 # One continuous saddle from the pelvic yoke to the outer return.
 # Rows are in mm from the hip axis. The flat crown seats the piston.
 verts=[];faces=[];mats=[]
 def point(x,y,z):
  verts.append(V(P(x*.001,y*.001,.965+z*.001)))
  return len(verts)-1
 def quad(a,c,d,e,ma=G):
  faces.append((a,c,d,e));mats.append(ma)
 top={};bottom={};normals={}
 xs=[50,53,72,88,96,101,106,115,128,135,140,144,149,153,155,156]
 for j,x in enumerate(xs):
  u=max(0,min(1,(x-77)/34))
  u=u*u*(3-2*u)
  v=max(0,(x-113)/43)**2
  w=max(0,(x-134)/22)**2
  # Short front skirt with a swept rear hem and rounded outer corners.
  fy=41-2*v-6*w
  fz=50+v
  ry=49+16*u-6*v-11*w
  rz=44-34*u+11*v+12*w
  z=70-4*w
  row=[(-fy,fz),(-fy+.15,fz+1.6),(-fy+.6,fz+3.5),
       (-fy+2,fz+8),(-fy+5-2*w,z-4),(-29+3*w,z-1.4),(-25+2*w,z-.3),
       (-21,z),(-16,z),(-8,z),(0,z),(8,z),(16,z),(21,z),(25,z),
       (31,z-.8),(37-3*w,z-3),(41-4*w,z-7),
       (ry-5,rz+.54*(z-rz)),(ry-2,rz+.29*(z-rz)),
       (ry-.6,rz+4),(ry-.15,rz+1.8),(ry,rz)]
  for k,(y,h) in enumerate(row):
   top[j,k]=point(x,y,h)
   a=m.atan2(y,h)
   # Distribute the bore quads independently of the crown curvature.
   low=m.atan2(-fy,fz);high=m.atan2(ry,rz)
   a=low+(high-low)*k/(len(row)-1)
   bottom[j,k]=point(x,54.45*sin(a),54.45*cos(a))
   dy,dh=V(row[min(k+1,len(row)-1)])-V(row[max(k-1,0)])
   normals[top[j,k]]=V((0,-dh,dy)).normalized()
 # The ceramic is a single U-shaped patch. Roll its entire boundary
 # through a rubber seat before the ceramic lip, including the recess.
 rim=set();panel=[]
 for j in range(len(xs)-1):
  for k in range(len(row)-1):
   keys=((j,k),(j+1,k),(j+1,k+1),(j,k+1))
   quad(*(bottom[i] for i in keys[::-1]))
   ring=[top[i] for i in keys]
   if 5<=j<13 and 2<=k<20 and (k<7 or k>=13 or j>=10):
    panel.append(ring)
    for a,c in zip(ring,ring[1:]+ring[:1]):
     if (c,a) in rim:rim.remove((c,a))
     else:rim.add((a,c))
   else:quad(*ring)
 for k in range(len(row)-1):
  for j,d in ((0,1),(len(xs)-1,-1)):
   a,c=(j,k),(j,k+1)
   if d<0:a,c=c,a
   quad(top[a],top[c],bottom[c],bottom[a])
 for j in range(len(xs)-1):
  for k,d in ((0,1),(len(row)-1,-1)):
   a,c=(j,k),(j+1,k)
   if d<0:a,c=c,a
   quad(top[c],top[a],bottom[a],bottom[c])
 edge=sorted(rim)
 prev={a:a for a,c in edge}
 for height,ma in [(.2,rubber),(1.35,rubber),(1.72,rubber),(1.95,E),(2.35,W),(3.92,W),(4.38,W)]:
  layer={}
  for a,c in edge:
   layer[a]=len(verts)
   verts.append(verts[a]+normals[a]*(height*.001))
  for a,c in edge:quad(prev[a],prev[c],layer[c],layer[a],ma)
  prev=layer
 for i in {a for f in panel for a in f if a not in prev}:
  verts[i]+=normals[i]*.00438
 for f in panel:quad(*(prev.get(i,i) for i in f),ma=W)
 part=mesh('Hip cowl',verts,faces if s>0 else [f[::-1] for f in faces],G)
 slots=[G,D,rubber,E,W]
 for ma in slots[1:]:part.data.materials.append(ma)
 for face,ma in zip(part.data.polygons,mats):face.material_index=slots.index(ma)
 smooth=part.modifiers.new('Continuous saddle','SUBSURF')
 smooth.levels=smooth.render_levels=2
 return part

def bearing_lip(ball_radius):
 # Millimetres from the ball centre. A common wall, wiper and turned
 # retainer fit both ball sizes without scaling the machined details.
 r=ball_radius
 lip=[(-3.2,r+2.8,D),(-2.95,r+2.55,D),(-2.45,r+2.55,H),
      (-2.20,r+3.05,H),(-1.98,r+3.15,H),(.05,r+3.15,H),
      (.35,r+2.85,G),(.35,r+2.55,G),(2.15,r+2.25,G),
      (2.55,r+1.85,D),(2.55,r+1,D),(2.95,r+.75,D),(2.95,r,D)]
 lip.extend(((r+.25)*sin(k*pi/48),(r+.25)*cos(k*pi/48),D) for k in range(3,-24,-1))
 return lip

def calf_cup_profile(entry_slope=0):
 # The fork starts vertical. The eye is already flaring at the neck.
 cup=[]
 for i in range(13):
  t=i/12
  radius=13.8+2*t*t*(3-2*t)+4.5*entry_slope*t*(1-t)**2
  cup.append((-12+4.5*t,radius,G))
 return cup+bearing_lip(13)

def hamstring_fork(pin):
 # One casting from the two axle bores through the spherical liner.
 # Dimensions in mm from the shared calf pin, in the knee rocker's frame.
 import bmesh
 verts=[];faces=[];slots=[]
 def point(x,y,z):
  verts.append(pin+V((x,y,z))*.001)
  return len(verts)-1
 def face(indices,ma=G):
  faces.append(indices);slots.append(ma)
 def join(a,c,ma=G,closed=True):
  for i in range(0 if closed else 1,len(a)):
   face((a[i-1],a[i],c[i],c[i-1]),ma)
 # Rounded 38.4 x 30 section. Continue both edge radii around the pin.
 corner=[(19.2,14.15*i/5) for i in range(5)]
 corner.extend((18.35+.85*cos(i*pi/8),14.15+.85*sin(i*pi/8)) for i in range(5))
 corner.extend((18.35*(1-i/7),15) for i in range(1,8))
 outline=corner+[(-x,y) for x,y in corner[-2::-1]]
 outline+=[(x,-y) for x,y in outline[-2:0:-1]]
 n=len(outline)
 # Keep each cheek a single flat face until the bush bore is cut.
 rim={k:point(*outline[k],0) for k in (*range(5,28),*range(37,60))}
 arc=[rim[k] for k in range(5,28)]
 right=[];left=[]
 for i in range(1,33):
  a=i*pi/32
  row=([point(x,y*cos(a),-y*sin(a)) for x,y in outline[5:28]]
       if i<32 else [rim[n-k] for k in range(5,28)])
  join(row,arc,closed=False)
  if i<32:
   right.append(row[0]);left.append(row[-1])
  arc=row
 # Draw the flat cheeks into a short neck, then flare into the round cup.
 circle=[(cos(2*pi*k/n),sin(2*pi*k/n)) for k in range(n)]
 last=rim
 for i in range(17):
  t=i/16
  u=t*t*(3-2*t)
  row=[point(x+(13.8*dx-x)*u,y+(13.8*dy-y)*u,20+6*t)
       for (x,y),(dx,dy) in zip(outline,circle)]
  if i==0:
   for start in (5,37):
    for k in range(start,start+22):face((rim[k],rim[k+1],row[k+1],row[k]))
   face([rim[59],*row[-5:],*row[:6],rim[5],*right][::-1])
   face([rim[37],*row[27:38][::-1],rim[27],*left])
  else:join(last,row)
  last=row
 cup=calf_cup_profile()
 finish_ma=cup[0][2]
 for z,radius,ma in cup[1:]:
  row=[point(radius*x,radius*y,38+z) for x,y in circle]
  join(last,row,finish_ma);last=row
  finish_ma=ma
 face(last,D)
 fork=mesh('Hamstring | Yoke',verts,faces,G)
 fork.data.materials.append(D);fork.data.materials.append(H)
 for poly,ma in zip(fork.data.polygons,slots):poly.material_index=[G,D,H].index(ma)
 # Keep the through-slot open for the independently pitching Achilles eye.
 slot=[(-.020,-.018),(.020,-.018),(.020,.019),(-.020,.019)]
 form_part(fork,plate('Eye relief',G,[pin+V((-.0117,y,z)) for y,z in slot],(.0234,0,0),0))
 form_part(fork,rod('Bush bore',pin-V((.03,0,0)),pin+V((.03,0,0)),.0107,G,edge=0,N=40))
 bm=bmesh.new();bm.from_mesh(fork.data)
 bm.normal_update()
 edges=[e for e in bm.edges if e.calc_face_angle(0)>1.4 and
        all((v.co+fork.location-pin).z<.0191 for v in e.verts)]
 bmesh.ops.bevel(bm,geom=edges,offset=.00055,segments=4,profile=.5)
 bm.to_mesh(fork.data);bm.free()
 fork.data.update()
 fork.data.set_sharp_from_angle(angle=.54)
 return fork

def achilles_upper(pin,rocker,side):
 # The eye pitches on the axle. The stud alone swivels toward the heel.
 cup=calf_cup_profile(entry_slope=.56)
 z,radius,_=cup[0]
 eye_casting('Achilles',pin,.017,.038+.001*z,.001*radius,.01024,.011,cup=cup)
 seat=pin+V((0,0,.038))
 return joint('Achilles upper.'+side,seat,rocker)

def achilles_barrel(seat,target):
 track=J.constraints.new('DAMPED_TRACK')
 track.target=target;track.track_axis='TRACK_Z'
 stud=[(13*sin(k*pi/48),13*cos(k*pi/48),T) for k in range(-23,14)]
 stud.extend([(10.6,8.15,T),(11.2,8.1,T),(12,8.4,T),(13,9.1,T),
              (17.8,14.3,T),(18.6,14.9,G),(19.2,15,G),(21,15,G)])
 rod_end('Achilles upper | Ball stud',seat,stud)
 # Turn the collars with the barrel so the painted wall ends under
 # each lip. The chrome rod slides into a blind bore from below.
 barrel=[(21,18.9,H),(21.2,19.3,H),(21.6,19.5,H),(27.4,19.5,H),
         (27.8,19.3,H),(28,18.9,H),(28,18,A),(92,18,D),
         (92,19,D),(92.5,19.5,D),(98.5,19.5,D),(99,19,D),
         (99,18,A),(107,18,H),(107,18.9,H),(107.2,19.3,H),
         (107.6,19.5,H),(113.4,19.5,H),(113.8,19.3,H),(114,18.9,H),
         (114,11.6,D),(114.3,11.3,D),(114.3,10.1,D),(114,9.85,D),(30,9.85,D)]
 rod_end('Achilles sleeve',seat,barrel)

def heel_socket(seat):
 # Foot-fixed pedestal. Ease the rectangular heel pad into a round cup.
 verts=[];faces=[];n=64
 rows=[(-52.9,29,18,3.6),(-52.2,29.3,18.3,4),(-50,29.3,18.3,4),
       (-49,29,18,4.5),(-47,27,17.7,6),(-43,23,17,9),
       (-38,19,16,12),(-32,16.8,15.6,14),(-27,15.8,15.6,15.4),
       (-23,15.7,15.7,15.7),(-21,16,16,16),(-19,17,17,17),
       (-16,19,19,19),(-13,20.2,20.2,20.2),(-10,20.7,20.7,20.7),
       (-4,20.7,20.7,20.7),(-3.4,20.3,20.3,20.3),(-3.4,19,19,19)]
 for j,(z,w,h,r) in enumerate(rows):
  for k in range(n):
   a=2*pi*(k+.5)/n
   # Ray intersection with a rounded rectangle, in millimetres.
   u=abs(cos(a));v=abs(sin(a))
   d=min(w/u,h/v)
   if d*u>w-r and d*v>h-r:
    q=(w-r)*u+(h-r)*v
    d=q+(q*q+r*r-(w-r)**2-(h-r)**2)**.5
   verts.append(seat+V((d*cos(a),d*sin(a),z))*.001)
   if j:
    i=(j-1)*n+k;l=(j-1)*n+(k+1)%n
    faces.append((i,l,l+n,i+n))
 # The spherical liner clears the ball even at combined pitch and bank.
 for k in range(n):
  a=2*pi*(k+.5)/n
  verts.append(seat+V((16.7*cos(a),16.7*sin(a),-3.4))*.001)
  i=(len(rows)-1)*n+k;l=(len(rows)-1)*n+(k+1)%n
  faces.append((i,l,l+n,i+n))
 for j in range(1,22):
  t=.201+j*(1.54-.201)/21
  for k in range(n):
   a=2*pi*(k+.5)/n
   verts.append(seat+V((17.05*cos(t)*cos(a),17.05*cos(t)*sin(a),-17.05*sin(t)))*.001)
   i=(len(rows)+j-1)*n+k;l=(len(rows)+j-1)*n+(k+1)%n
   faces.append((i,l,l+n,i+n))
 faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
 body=mesh('Achilles | Socket pedestal',verts,faces,G)
 body.data.set_sharp_from_angle(angle=.72)
 # Captive silver retaining ring and a recessed dark wiper.
 section=[(-3.4,18.8,H),(-3.4,20.4,H),(-3,21,H),(-1,21,H),
          (-.6,20.6,G),(-.6,20.1,G),(1.7,20.1,G),(2.2,19.7,D),
          (2.2,19,D),(3.6,18.6,D),(4,18.1,D),(4,16.65,D),
          (3.6,16.5,D),(2,16.85,D),(0,17,D),(-3.4,16.8,D)]
 verts=[];faces=[]
 for j,(z,r,ma) in enumerate(section):
  for k in range(n):
   a=2*pi*k/n
   verts.append(seat+V((r*cos(a),r*sin(a),z))*.001)
   i=j*n+k;l=j*n+(k+1)%n
   faces.append((i,l,(l+n)%(n*len(section)),(i+n)%(n*len(section))))
 ring=mesh('Achilles | Socket retainer',verts,faces,H)
 ring.data.materials.append(G);ring.data.materials.append(D)
 for f in ring.data.polygons:f.material_index=[H,G,D].index(section[f.index//n][2])
 ring.data.set_sharp_from_angle(angle=.7)

def heel_stud(seat,target):
 # Aim the rigid sphere, neck and chrome shaft from their shared centre.
 track=J.constraints.new('DAMPED_TRACK')
 track.target=target;track.track_axis='TRACK_Z'
 stud=[(16.5*sin(k*pi/64),16.5*cos(k*pi/64),T) for k in range(-31,22)]
 stud.extend([(14.6,8.3,T),(15.4,8.3,T),(16.3,8.6,T),(19.1,11.2,T),
              (19.6,11.4,G),(22.5,11.4,G),(23,10.9,D),(23,9.4,D)])
 rod_end('Achilles | Ball stud',seat,stud)

def rod_end(name,seat,section):
 # Meridian in millimetres relative to the ball centre, finish to next row.
 n=48;verts=[];faces=[];slots=[]
 for i,(z,r,ma) in enumerate(section):
  for k in range(n):
   a=k*2*pi/n
   verts.append(seat+V((r*cos(a),r*sin(a),z))*.001)
   if i:
    u=(i-1)*n+k;v=(i-1)*n+(k+1)%n
    faces.append((u,v,v+n,u+n));slots.append(section[i-1][2])
 faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
 slots.extend([section[0][2],section[-1][2]])
 finishes=list(dict.fromkeys(slots))
 body=mesh(name,verts,faces,finishes[0])
 for ma in finishes[1:]:body.data.materials.append(ma)
 for poly,ma in zip(body.data.polygons,slots):poly.material_index=finishes.index(ma)
 body.data.set_sharp_from_angle(angle=.54)

seal_profile=[(.48,-1.25),(.48,.60),(.70,1.02),(1.0,1.38),(1.38,1.55),
              (1.78,1.51),(2.23,1.25),(2.53,.86),(2.66,.32),(2.66,-1.25)]
def rib_mount(point):
 # The socket passes through a molded boot into the rigid upper frame.
 # Sample the curved thorax along the bracket axis to seat the whole lip.
 center=V(point)
 axis=V((0,1,0))
 arm=V((-s*.036,0,.030)).normalized()
 across=axis.cross(arm)
 outline=[]
 for i in range(4):
  a=i*pi/2
  u,w=cos(a),sin(a)
  x,y=m.copysign(9.15,cos(a+pi/4)),m.copysign(15.25,sin(a+pi/4))
  for j in range(7):
   q=a+j*pi/12
   outline.append((x,y,cos(q),sin(q)))
  # Even samples down the straight sides keep the seal on the curved wall.
  for j in range(1,12):
   t=1-2*j/12
   outline.append((x*t if i%2==0 else x,y if i%2==0 else y*t,-w,u))
 n=len(outline)
 profile=seal_profile
 verts=[];faces=[];depths=[]
 for radius,rise in profile:
  for x,y,u,w in outline:
   origin=center+.001*((x+u*radius)*across+(y+w*radius)*axis)
   hit,p,_,_=chest.ray_cast(origin-chest.location,arm)
   if not hit:raise ValueError('Unseated thorax grommet')
   contact=p+chest.location
   depths.append((contact-center).dot(arm))
   verts.append(contact-.001*rise*arm)
 for j in range(len(profile)):
  for k in range(n):
   a=j*n+k;c=j*n+(k+1)%n
   faces.append((a,c,(c+n)%len(verts),(a+n)%len(verts)))
 boot=mesh('Rib stay | Compression boot',verts,faces,rubber)
 boot.data.set_sharp_from_angle(angle=.96)
 rib_socket(center,arm,across,outline,1000*max(depths)+3)

def rib_socket(center,arm,across,outline,depth):
 # Blend the rectangular land under the compression boot into a downward
 # facing socket. All sections are in mm from the original pivot.
 n=len(outline)
 verts=[];faces=[];slots=[]
 tilt=Matrix.Rotation(s*m.radians(8),3,'Y')
 up=tilt@V((0,0,1))
 ring=[tilt@V((cos(i*2*pi/n+pi/6),sin(i*2*pi/n+pi/6),0)) for i in range(n)]
 def row(points,ma=G):
  base=len(verts)
  verts.extend(center+.001*p for p in points)
  if base:
   for i in range(n):
    a=base+i;c=base+(i+1)%n
    faces.append((a-n,a,c,c-n));slots.append(ma)
  else:
   faces.append(tuple(range(n)));slots.append(ma)
 land=[across*(x+.85*u)+V((0,y+.85*w,0)) for x,y,u,w in outline]
 row(p+depth*arm for p in land)
 for k in range(25):
  t=k/24;u=1-t
  curve=[]
  for p,d in zip(land,ring):
   outside=(1+s*d.x)/2
   a=p+25*arm
   c=a-(3.3+9*outside)*arm
   f=17.25*d+2.1*up
   e=f+(2.6+16.5*outside)*up
   curve.append(u**3*a+3*t*u*u*c+3*t*t*u*e+t**3*f)
  row(curve)
 # A recessed wiper and a shallow retaining lip leave the stem room to tilt.
 section=[(1.65,17.25,G),(1.3,17,D),(.9,17,D),(.65,17.5,H),
          (.45,17.75,H),(-1.5,17.75,H),(-1.95,17.3,H),(-1.95,16.95,G),
          (-2.55,16.7,G),(-2.95,16.3,G),(-2.95,15,D),(-3.25,14.7,D),
          (-3.25,13.89,D)]
 section.extend((14.25*sin(i*pi/48),14.25*cos(i*pi/48),D) for i in range(-3,24))
 for z,r,ma in section:row((d*r+up*z for d in ring),ma)
 faces.append(tuple(reversed(range(len(verts)-n,len(verts)))));slots.append(D)
 cup=mesh('Rib stay | Socket',verts,faces,G)
 cup.data.materials.append(D);cup.data.materials.append(H)
 for face,ma in zip(cup.data.polygons,slots):face.material_index=[G,D,H].index(ma)
 cup.data.set_sharp_from_angle(angle=.54)

def rib_stud(point):
 # The stud and the cylinder move together, with the ball concentric
 # to the fixed seat even when all three spine controls rotate.
 stud=[(14*sin(k*pi/48),14*cos(k*pi/48),T) for k in range(-23,19)]
 stud.extend([(13.3,5.25,T),(14,5.2,T),(15.6,5.2,T),(16.6,5.4,T),
              (17.8,5.95,T),(25.4,10.5,T),(26.6,10.95,T),(27.3,11,G),
              (27.3,11.35,G),(27.65,11.7,G),(30.35,11.7,G)])
 rod_end('Rib stay | Ball stud',V(point),stud)

def waist_drive(lower,upper):
 global J
 side='L' if s>0 else 'R'
 J=root
 cowl=hip_cowl()
 # A spherical carrier pivots inside the fixed hip pedestal. Both
 # bearings share a center, so the rod travel and anchor stay unchanged.
 base=[(-28,15,G),(-23,15,G),(-22.5,17.45,G),(-22,17.95,G),
       (-19.6,17.95,G),(-19.1,17.8,G),(-18.6,17.45,G),
       (-17.6,16.2,G),(-16.5,15.25,G),(-15.5,14.8,G),
       (-14.4,14.6,G),(-12.25,14.6,G),(-11.8,14.15,D),(-11.8,13.35,D)]
 base.extend((17.75*sin(k*pi/48),17.75*cos(k*pi/48),D) for k in range(-12,-24,-1))
 rod_end('Waist | Pedestal',V(lower),base)
 foot=joint('Waist anchor.'+side,lower,root)
 J=torso
 rib_mount(upper)
 top=joint('Rib anchor.'+side,upper,torso)
 # Keep the retaining lip above the equator even in the resting pose.
 J=joint('Waist carrier.'+side,foot.location,foot)
 guide=J.constraints.new('DAMPED_TRACK')
 guide.target=top;guide.track_axis='TRACK_Z';guide.influence=.40
 # Retain the spherical seat inside the pedestal. Ease the exposed
 # shoulder into the same cylindrical wall as the two shin cups.
 cup=[(17.45*sin(k*pi/48),17.45*cos(k*pi/48),G) for k in range(-23,-9)]
 z0,r0,_=cup[-1]
 for i in range(1,13):
  t=i/12
  z=z0+(-5-z0)*t
  r=r0+(16.8-r0)*t*t*(3-2*t)-z0/r0*(-5-z0)*t*(1-t)**2
  cup.append((z,r,G))
 cup.extend(bearing_lip(14))
 rod_end('Waist | Socket',V(lower),cup)
 for origin,target in [(foot,top),(top,foot)]:
  J=joint('Waist slide.'+side,origin.location,origin)
  track=J.constraints.new('DAMPED_TRACK')
  track.target=target;track.track_axis='TRACK_Z'
  if origin==foot:
   stud=[(14*sin(k*pi/48),14*cos(k*pi/48),T) for k in range(-23,18)]
   stud.extend([(12.9,5.9,T),(13.4,5.9,T),(13.9,6.2,T),(15.7,8.1,T),
                (16.2,8.25,G),(18.6,8.25,G),(19,7.85,D),(19,6.85,D)])
   rod_end('Waist | Ball stud',V(lower),stud)
  else:rib_stud(upper)
  def end(d):return origin.location+V((0,0,d))
  if origin==foot:
   # Clear the upper stud at full compression. The slide retains 11 mm
   # of engagement with the ram when extended.
   rod('Waist | Ram',end(.019),end(.079),.007,H,edge=.00025,N=48)
  else:
   rod('Waist | Cylinder',end(.030),end(.084),.015,T)
   for d in (.030,.067,.079):
    rod('Waist | Gland',end(d),end(d+.006),.016,H,edge=.0007)
   # Two fixed-length sleeves, extending in order with retained overlap.
   for label,length,radius,travel in [
      ('Inner stage',.057,.012,'max(.089, travel - .119)'),
      ('Slide',.057,.0095,'max(.092, travel - .068)')]:
    for slider in [rod('Waist | '+label,end(-length),end(0),radius,G,edge=.00045),
                   rod('Waist | Wiper',end(-.003),end(.001),radius+.0005,D,edge=.0004)]:
     driver=slider.driver_add('location',2).driver
     distance=driver.variables.new()
     distance.name='travel';distance.type='LOC_DIFF'
     distance.targets[0].id=foot;distance.targets[1].id=top
     driver.expression=f'{slider.location.z} + {travel}'
 J=torso

def rotary_face(name,center,side,seat,radius,depth,spindle=None):
 # A turned retainer seats against the bearing seal. The index band and
 # broached hex recess share the same surface, including their chamfers.
 rows=[(0,.95,D),(.15,1,G),(.52,1,G),(.68,.94,T),
       (.68,.72,G),(.57,.68,D),(.57,.64,A),(.57,.49,D),
       (.63,.46,G),(.75,.43,H),(.75,.32,G),(.66,.285,D),(.23,.285,D)]
 # On a shoulder, the socket is the actual end of the torso spindle.
 if spindle:
  start,bore=spindle
  rows=[((start-seat)/depth,bore/radius,H),(0,bore/radius,H)]+rows
 offset=len(rows)-13
 verts=[];faces=[];mats=[]
 n=48
 for j,(d,r,ma) in enumerate(rows):
  for k in range(n):
   angle=2*pi*k/n
   rho=radius*r
   if j>=offset+10:
    rho*=cos(pi/6)/cos((k%8-4)*pi/24)
   verts.append(V(center)+V((side*(seat+d*depth),rho*cos(angle),rho*sin(angle))))
   if j:
    a=(j-1)*n+k;b=(j-1)*n+(k+1)%n
    faces.append((a,b,b+n,a+n));mats.append(rows[j-1][2])
 faces.append(tuple(reversed(range(n))));mats.append(D)
 # A fan avoids ambiguous triangulation along the six flat socket walls.
 hub=len(verts)
 verts.append(V(center)+V((side*(seat+rows[-1][0]*depth),0,0)))
 for k in range(n):
  faces.append((hub-n+k,hub-n+(k+1)%n,hub));mats.append(D)
 if name=='Lift | Cap screw' or name.endswith(' | Pivot screw'):
  verts=[center+Matrix.Rotation(pi/2,3,'Z')@(v-center) for v in verts]
 part=mesh(name,verts,faces if side>0 else [f[::-1] for f in faces],D)
 slots=[D,G,T,A,H]
 for ma in slots[1:]:part.data.materials.append(ma)
 for face,ma in zip(part.data.polygons,mats):
  face.material_index=slots.index(ma)
  face.use_smooth=offset*n<=face.index<(offset+3)*n or (spindle is not None and face.index<n)

def joint_casting(name,center,kind="hip"):
 forearm=kind=="elbow"
 # The elbow feeds into a sloped gauntlet. Turn the saddle toward the
 # wrist while keeping the spindle on the elbow's transverse axis.
 if forearm:
  left,right,radius,bore=-.027,.027,.039,.0132
  mid,half,arc=0,.026,.032
  rotation=Matrix.Rotation(-.41,3,'X')
 elif kind=='ankle':
  left,right,radius,bore=-.023,.023,.036,.0124
  mid,half,arc=0,.0215,.030
  rotation=Matrix.Identity(3)
 elif kind=='knee':
  left,right,radius,bore=-.035,.035,.046,.0174
  mid,half,arc=0,.034,.038
  rotation=Matrix.Rotation(.13,3,'X')
 else:
  left,right,radius,bore=-.023,.039,.048,.01725
  mid,half,arc=.011,.027,.040
  rotation=Matrix.Identity(3)
 def foot(u,v,width,drop=0):
  if kind=='ankle':
   return V((width*u,width*v,-.042-drop))
  if forearm:
   return V((0,-.024,-.064625))+roll_frame@V((width*u,width*v,.009625-drop))
  if kind=='knee':
   return V((.002+width*u,.007+width*v,-.055-drop))
  if kind=='shoulder':
   return V((.022+width*u,1.11*width*v,-.061-drop))
  return V((.007+width*u,width*1.11*v,-.052-drop))
 # Open the bottom of the drum and carry its surface down to the race.
 # Coordinates are relative to the axle, mirrored only at the end.
 verts=[];faces=[];grid={}
 def vertex(x,y,z):
  # The ankle casting rises from the axle to the underside of the shin.
  if kind=='ankle':y,z=-y,-z
  verts.append(center+V((s*x,y,z)))
  return len(verts)-1
 def band(top,bottom):
  for i,a in enumerate(top):
   j=(i+1)%len(top)
   faces.append((a,bottom[i],bottom[j],top[j]))
 # Ten axial and fourteen circumferential edges bound the saddle.
 for j in range(11):
  for k in range(-20,20):
   if 0<j<10 and abs(k)<7:continue
   a=k*pi/20
   grid[j,k]=vertex(*(rotation@V((mid+half*(j/5-1),radius*sin(a),-radius*cos(a)))))
 for j in range(10):
  for k in range(-20,20):
   if -7<=k<7:continue
   h=k+1 if k<19 else -20
   faces.append((grid[j,k],grid[j,h],grid[j+1,h],grid[j+1,k]))
 # Return through the bore. Keep the original race and rim diameters.
 last=[grid[10,k] for k in range(-20,20)]
 for x,r in [(right-.0003,radius-.0002),(right,radius-.0007),(right,bore),
             (left,bore),(left,radius-.0007),(left+.0003,radius-.0002),(left+.001,radius)]:
  if (forearm or kind=='knee') and x==left+.001:continue  # Already shared with the first drum row.
  row=[]
  for k in range(-20,20):
   px,py,pz=rotation@V((x,r*sin(k*pi/20),-r*cos(k*pi/20)))
   if kind=='knee' and r==bore:py,pz=knee_key(py,pz,r)
   row.append(vertex(px,py,pz))
  band(row,last)
  last=row
 band([grid[0,k] for k in range(-20,20)],last)
 edge=([grid[10,k] for k in range(7)]+[grid[j,7] for j in range(10,0,-1)]+
       [grid[0,k] for k in range(7,-7,-1)]+[grid[j,-7] for j in range(10)]+
       [grid[10,k] for k in range(-7,0)])
 flange={'hip':.039,'elbow':.030,'knee':.0305,'shoulder':.034,'ankle':.0295}[kind]
 # Blend from the cylindrical tangent into a flared elliptical foot.
 for step in range(11):
  t=step/10
  row=[]
  for i in range(len(edge)):
   a=i*2*pi/len(edge);u=cos(a);v=sin(a)
   z=-m.sqrt(radius**2-(arc*v)**2)
   p=rotation@V((mid+(half-.0015)*u,arc*v,z))
   q=rotation@V((mid+(half-.007)*u,(arc-.009)*v,z+arc*.009*v*v/z))
   r=foot(u,v,.018) if forearm else V((.009+.021*u,.029*v,-.052))
   if kind=='ankle':r=foot(u,v,.017)
   if kind=='knee':r=foot(u,v,.020)
   # Keep the neck between the thrust faces until it clears the rotor.
   if kind=='shoulder':r=V((.014+.018*u,.027*v,-.061))
   end=foot(u,v,flange-.0005)
   point=p*(1-t)**3+3*q*t*(1-t)**2+3*r*t*t*(1-t)+end*t**3
   row.append(vertex(*point))
  band(edge,row);edge=row
 for drop in (.0003,.001):
  row=[vertex(*foot(cos(i*pi/24),sin(i*pi/24),flange,drop)) for i in range(48)]
  band(edge,row);edge=row
 faces.append(tuple(reversed(edge)))
 body=mesh(name+' | Cast rotor',verts,faces if s>0 else [f[::-1] for f in faces],G)
 body.data.polygons[-1].use_smooth=False
 for face in body.data.polygons:
  if face.index in range(340,380) or face.index in range(420,460):face.use_smooth=False

 return body

def cross_drive(label,center,pin,parent,ankle=False):
 # The through shaft carries pitch. Short opposed trunnions stop
 # outside that shaft so the second bearing can turn independently.
 global J
 pivot=joint(label+'.'+side,pin,parent)
 pivot.rotation_mode='XYZ'
 pivot['usage']='Local Y bank +/-15 degrees' if ankle else 'Local Y spread, L negative / R positive, up to 40 degrees'
 rotor,fork_parent=(pivot,parent) if ankle else (parent,pivot)
 radius,span,bore=(.024,.023,.0124) if ankle else (.030,.031,.01725)
 r,wall,edge,base=(.010,.006,.001,.043) if ankle else (.012,.0075,.00085,.053)
 J=rotor
 lo,hi=(-span,span) if ankle else sorted((-s*.023,s*.039))
 drum=rod(label+' | Pitch hub',center+V((lo,0,0)),center+V((hi,0,0)),radius,G,edge=0,N=64)
 axis=V((0,1,0))
 reach=radius+.001
 boss=rod('Journal blank',pin-axis*reach,pin+axis*reach,r*.86,G,edge=0,N=48)
 form_part(drum,boss,'UNION')
 form_part(drum,rod('Pitch clearance',center-V((.06,0,0)),center+V((.06,0,0)),bore,G,edge=0,N=56))
 inside=reach+.001
 outside=inside+wall
 for e in (-1,1):
  start=bore+.001
  form_part(drum,rod('Blind seat',pin+axis*(e*start),pin+axis*(e*.06),r*.48,D,edge=0,N=40))
  rod(label+' | Stub axle',pin+axis*(e*start),pin+axis*(e*(outside+.00074)),r*.46,H,edge=.00025,N=40)
  ring(pin,label+' | Journal race',*sorted((e*reach,e*(inside-.00004))),r*.86,H,r*.48,True)
 J=fork_parent
 # One flared bridge across both ears with a relieved opening.
 zsign=1 if ankle else -1
 profile=[(-1.15*r,base),(1.15*r,base),(1.15*r,base-.008),(r,.009)]
 profile.extend((r*cos(k*pi/32),-r*sin(k*pi/32)) for k in range(33))
 profile.extend([(-r,.009),(-1.15*r,base-.008)])
 yoke=plate(label+' | Fork',G,[pin+V((x,-outside,zsign*z)) for x,z in profile],axis*(2*outside),0)
 relief=[(-.03,-.024),(.03,-.024),(.03,base-.005),(-.03,base-.005)]
 form_part(yoke,plate('Drive relief',G,[pin+V((x,-inside,zsign*z)) for x,z in relief],axis*(2*inside),0))
 form_part(yoke,rod('Clevis bore',pin-axis*.06,pin+axis*.06,r*.48,G,edge=0,N=40))
 # Carry the whole fork footprint on a single rolled steel flange.
 z=pin.z+zsign*base
 for v in yoke.data.vertices:
  if abs((v.co.z+yoke.location.z)-z)<.00001:v.co.z-=zsign*.001
 x,w,h=(center.x,.0295,.0365) if ankle else (s*.112,.033,.044)
 foot=loft('Fork flange',G,sorted([(z,x,0,w,h),(z-zsign*.0016,x,0,w,h),(z-zsign*.004,x,0,w-.003,h-.001)]),0,.82,64)
 form_part(yoke,foot,'UNION')
 # Keep the ground journal seam sharp. Only roll the ends of the drum.
 drum.data.set_sharp_from_angle(angle=.48)
 bm=bmesh.new();bm.from_mesh(drum.data)
 weights=bm.edges.layers.float.new('bevel_weight_edge')
 for e in bm.edges:
  if abs(abs((e.verts[0].co+drum.location).x-(center.x+(hi+lo)/2))-(hi-lo)/2)<.00001 and abs(e.verts[0].co.x-e.verts[1].co.x)<.00001:
   e[weights]=1
 bm.to_mesh(drum.data);bm.free()
 rim=drum.modifiers.new('Turned rims','BEVEL');rim.limit_method='WEIGHT';rim.width=.00065;rim.segments=3
 drum.modifiers.new('Bearing lands','WEIGHTED_NORMAL').keep_sharp=True
 bevel=yoke.modifiers.new('Edge radius','BEVEL');bevel.width=.00086;bevel.segments=4;bevel.angle_limit=.45
 yoke.modifiers.new('Bearing faces','WEIGHTED_NORMAL')
 for e in (-1,1):
  ring(pin,label+' | Wiper',*sorted((e*outside,e*(outside+.0008))),r*.84,D,r*.48,True)
  rotary_face(label+' | Pivot screw',pin,e,outside+.0008,r*.78,.0035)
 J=pivot
 return pivot

def limb_drive(name,pivot,parent,limb,shoulder=False):
 # The fixed spindle and the moving hub share the rig's transverse axis.
 global J
 x,y,z=pivot
 center=V(P(x,y,z))
 def sleeve(label,lo,hi,r,inner,mat):
  a,b=sorted((s*lo,s*hi))
  ring(center,name+' | '+label,a,b,r,mat,inner)
 J=parent
 start=-.077 if shoulder else -.085
 if shoulder:
  rotary_face(name+' | Socket spindle',center,s,.093,.029,.011,spindle=(start,.017))
 else:
  rod(name+' | Through shaft',P(x+start,y,z),P(x+.04695,y,z),.017,H)
 sleeve('Gear case',start,-.032,.045,.017,G)
 sleeve('Output race',-.032,-.026,.046,.017,H)
 sleeve('Dust seal',-.026,-.02335,.042,.017,D)
 J=limb
 if shoulder:
  joint_casting(name,center,'shoulder')
 else:
  limb=cross_drive('HipSpread',center,V(P(.110,0,.965)),limb)
  J=limb.parent
 sleeve('Driven rim',-.023,-.017,.051 if shoulder else .036,.048 if shoulder else .030,G)
 sleeve('Outboard race',.039,.044,.046 if shoulder else .031,.01725,H)
 sleeve('Face seal',.044,.047,.043 if shoulder else .029,.01725,D)
 if shoulder:
  # The rotor's flanged sleeve registers against the inside of the armor.
  # Its bore runs around the fixed axle, up to the thrust washer under the hex.
  sleeve('Retainer',.047,.059,.039,.01725,G)
  sleeve('Bearing sleeve',.059,.090,.0338,.01725,T)
  sleeve('Thrust washer',.090,.093,.0338,.01725,D)
 else:
  rotary_face(name+' | Retainer',center,s,.047,.028,.010)
  J=limb
 # Leave room below the driven rim for the flared shoulder casting.
 if shoulder:
  base,cx=1.331,.232
  collar=[('Seat',-.0006,.004,.043,.041,T),
          ('Wiper',.004,.0065,.039,.039,D),('Race',.0065,.009,.038,.038,H)]
 else:
  base,cx=.899,.112
  collar=[('Seat',0,.006,.044,.043,T),
          ('Wiper',.006,.01,.041,.041,D),('Race',.01,.013,.046,.046,H)]
 for label,lo,hi,r1,r2,ma in collar:
  if not shoulder and label=='Race':
   loft(name+' | '+label,ma,[(height,s*cx,0,.034,.044) for height in (base+lo,base+hi)],.0005,.82,64)
   continue
  loft(name+' | '+label,ma,[(base+lo,s*cx,0,r1,r1*1.11),
       (base+hi,s*cx,0,r2,r2*1.11)],.0005 if shoulder else .0007,1,40)
 return limb
# Blue anodized inserts share the alloy grain, brushed across the spine.
anodized=H.copy()
anodized.name='Anodized blue | Abdominal inserts'
anodized.diffuse_color=(.063,.12,.155,1)
nodes=anodized.node_tree.nodes
links=anodized.node_tree.links
brush=nodes.new('ShaderNodeVectorMath');brush.operation='MULTIPLY'
brush.inputs[1].default_value=(.28,1,2.5)
links.new(nodes['Finish coordinates'].outputs[0],brush.inputs[0])
for n in nodes:
 if n.type=='TEX_NOISE':links.new(brush.outputs[0],n.inputs[0])
 if n.type=='VALTORGB':
  for stop,value in zip(n.color_ramp.elements,(.65,.8,1.13)):
   stop.color=(*(v*value for v in anodized.diffuse_color[:3]),1)

indicator=mat('Status | Amber LED',(1,.105,.012),.08,.23,1.65)

standby_lens=mat('Status | Unlit gray lens',(.115,.13,.145),.08,.23)

# Plate inset, vertical adjustment and rigid position along the spine chain.
# The upper display needs a little extra room under the chest in flexion.
abdominal_fit={0:(.008,0,.56),1.5:(.014,-.002,1.39),3:(.008,-.005,2.32)}
plate_follow={}
def abdominal_shell(segment):
 inset_y,drop_z,follow=abdominal_fit[segment]
 lamp=indicator if segment==3 else standby_lens
 # Model the chamfers explicitly so each finish ends at a full edge loop.
 # Lift the lower corners progressively, keeping the center register
 # evenly spaced and the top plate tucked under the breastplate.
 blend=1-segment/3
 base=1.063+(.104/3)*segment
 width={0:.082,1.5:.0795,3:.093}[segment]
 # Height, width factor, reach, additional inset, finish above the row.
 rows=[(0,.89,.089,0,D),(.001,.91,.091,0,D),(.004,.93,.094,0,G),
       (.005,.94,.0946,0,anodized),(.009,.96,.096,0,anodized),
       (.0125,.971,.0966,0,anodized),(.0132,.974,.0968,.0004,D),
       (.014,.975,.097,.0015,B),(.0163,.982,.097,.0015,lamp),
       (.0197,.988,.097,.0015,B),(.022,.994,.097,.0015,D),
       (.0228,.995,.0968,.0004,anodized),(.0235,.996,.0966,0,anodized),
       (.028,1,.096,0,anodized),(.031,.995,.0947,0,G),
       (.032,.99,.094,0,D),(.034,.975,.092,0,D),(.035,.96,.09,0,D)]
 verts=[];faces=[];finishes=[]
 for j,(h,f,reach,inset,finish) in enumerate(rows):
  # Roll the outer edges into the side returns at both ends of the arc.
  edge=min(h,.035-h)
  w=width*f-.004*(1-m.sqrt(1-max(0,1-edge/.006)**2))
  # Leave smoked glass around the amber strip on all four sides.
  half=[(.0064,.0045+inset),(.0088,.0045+inset),(.010,.0049),
        (.011,.0059),(.013,.0062),(.015,.0065),(.0175,.0041),
        (.019,.0039),(w*.62,.008),(w*.82,.014),(w*.92,.023),
        (w*.97,.032),(w-.0008,.041),(w,.046),
        (w-.00045,.049),(w-.002,.052),(w-.005,.0545),
        (w-.009,.056),(w-.014,.057)]
  # Roll the back corners forward too. A constant bow here would leave
  # two points beyond the rounded middle when viewed from the side.
  roll=.013*(1-m.sqrt(1-max(0,1-edge/.009)**2))
  path=[(side*x,bow-reach-roll*max(0,(bow-.023)/.034)) for side in (-1,1)
        for x,bow in (reversed(half) if side<0 else half)]
  path.extend([(w*.64,-.020),(-w*.64,-.020)])
  start=len(verts);count=len(path)
  for x,y in path:
   # Keep each end plane flat. Adjacent plates converge slightly toward
   # the back, so taper their thickness to preserve the clearance.
   z=base+.006+h*.71+(.20+.18*blend-.085*h/.035)*(y+.096)
   # Follow the chest-to-waist taper through the face and center strip.
   # Reduce the shift at the buried returns so they stay in the frame.
   setback=.16*(1.20-z)-.17*blend*(y+.093)
   verts.append((x,y+setback+inset_y,z+drop_z))
  if not j:
   faces.append(tuple(reversed(range(count))));finishes.append(D)
   continue
  color=rows[j-1][-1]
  for k in range(count):
   a=start+k;b=start+(k+1)%count
   faces.append((a-count,b-count,b,a))
   d=abs(k-len(half)+1)
   if k>=2*len(half)-1:mat=D
   elif d>=len(half)-2:mat=D
   elif d==0:mat=color
   elif d==1 and color in (B,lamp):mat=B
   elif d<=2:mat=D if inset and rows[j-1][3] else color
   elif d==3:mat=G
   elif d<=5:mat=D
   elif d==6:mat=anodized
   else:mat=G
   finishes.append(mat)
 faces.append(tuple(range(start,len(verts))));finishes.append(D)
 shell=mesh('Abdominal lamella',verts,faces,D)
 plate_follow[shell]=follow
 slots=[D,G,anodized,B,lamp]
 for material in slots[1:]:shell.data.materials.append(material)
 for poly,material in zip(shell.data.polygons,finishes):
  poly.material_index=slots.index(material)
  poly.use_smooth=material not in (B,lamp) and len(poly.vertices)==4
 shell.data.set_sharp_from_angle(angle=.53)
 # Keep the two horizontal bezel lips continuous and miter the recess
 # corners along the same slope as the side walls.
 for j in (5,6,11,12):
  for k in (16,21):
   v=shell.data.vertices[j*40+k]
   r=shell.data.vertices[j*40+(17 if k==16 else 20)]
   v.co.y=r.co.y
   v.co.z=r.co.z
 for j in (6,11):
  for k in (17,20):
   v=shell.data.vertices[j*40+k]
   v.co.x*=.00955/.0088
   v.co.y+=.0004125
   v.co.z+=.0004125*(shell.data.vertices[8*40+17].co.z-shell.data.vertices[8*40+16].co.z)/(shell.data.vertices[8*40+17].co.y-shell.data.vertices[8*40+16].co.y)
 for e in shell.data.edges:
  a,c=sorted(e.vertices)
  if c-a==40 and a%40 in (16,21) and 5<=a//40<=11:e.use_edge_sharp=True
  if c-a==1 and a%40 in (16,17,18,19,20) and a//40 in (5,6,7,10,11,12):e.use_edge_sharp=True
 shell.data.update()

def hip_shield():
 verts=[];faces=[];finishes=[]
 def panel(indices,material):
  faces.append(indices);finishes.append(material)
 # Front reach and rear seating depths in millimetres. Follow the
 # narrower waist at the lower tip and keep the display land planar.
 rows=[(.939,.035,79,75,72),(.944,.040,83,77.5,74),
       (.980,.06016,93.84,92,68),(.994,.068,100,87,64),
       (1.002,.071,102,85,64),(1.006,.072,102,83,64),
       (1.027,.078,95,78,70),(1.036,.080,92,78,74),(1.040,.077,89,78,75)]
 key=.017
 count=12
 lower,upper=5,6
 for j,(z,w,front,center,outer) in enumerate(rows):
  depth=front-outer
  half=[(key,.6),(w*.66,.6),(w*.66+.004,min(2.2,.21*depth)),
        (w*.82,min(7.84,.38*depth)),(w*.96,min(16.8,.61*depth)),(w,.80*depth)]
  verts.extend((side*x,(bow-front)*.001,z) for side in (-1,1)
               for x,bow in (reversed(half) if side<0 else half))
  if j:
   for k in range(count-1):
    if j==upper and 4<=k<=6:continue
    i=j*count+k
    panel((i-count,i+1-count,i+1,i),G)
 # One continuous steel return. A separate inset pad spans the changing
 # gap behind the shield so the perimeter bevel never mixes finishes.
 size=len(verts)
 for j,(z,w,front,center,outer) in enumerate(rows):
  for k in range(count):
   x=verts[j*count+k][0]
   verts.append((x*.984,-.001*(center+(outer-center)*abs(x/w)**3),z))
 def close_grid(offset,add):
  for j in range(len(rows)-1):
   for k in range(count-1):
    i=j*count+k+offset
    add((i,i+count,i+count+1,i+1))
 boundary=list(range(count))+list(range(2*count-1,size,count))+list(range(size-2,size-count-1,-1))+list(range(size-2*count,0,-count))
 def walls(add):
  for a,c in zip(boundary[-1:]+boundary[:-1],boundary):
   add((c,a,a+size,c+size))
 close_grid(size,lambda face:panel(face,G))
 walls(lambda face:panel(face,G))
 pad=[];pad_faces=[]
 for x,y,z in verts[size:]:
  pad.append((x*.67*.956,y-.0014,.990+(z-.990)*.966))
 for x,y,z in pad[:]:
  pad.append((x,-.053,z))
 close_grid(0,lambda face:pad_faces.append(face[::-1]))
 close_grid(size,pad_faces.append)
 walls(pad_faces.append)
 mount=mesh('Hip shield | Compression pad',pad,pad_faces,rubber,.0008)
 # Machine a single continuous reveal. Each finish turns all four
 # corners on the same loop, independent of the exterior edge bevel.
 rim=[row*count+k for row in (lower,upper) for k in (range(4,8) if row==lower else range(7,3,-1))]
 skin=len(faces)
 for inset,depth,material in [(.00065,.00035,G),(.002,.002,T),
                              (.003,.0045,T),(.0036,.005,B),(.006,.005,B)]:
  ring=[]
  for direction in (-1,1):
   z=1.0165+direction*(.0105-inset)
   span=.0495+direction*.00198-inset
   for x in (span,key,-key,-span):
    ring.append(len(verts))
    verts.append((direction*x,-.1134+(z-1.006)/3+depth,z))
  for i in range(8):panel((rim[i-1],rim[i],ring[i],ring[i-1]),material)
  rim=ring
 for i in range(3):
  panel((rim[i],rim[i+1],rim[6-i],rim[7-i]),indicator if i==1 else B)
 # Narrow the front shield and its display together between the legs.
 verts=[(x*.67,y+(.012 if i>=2*size else 0),z) for i,(x,y,z) in enumerate(verts)]
 shell=mesh('Hip shield',verts,faces,D,.00085)
 slots=[D,G,T,indicator,B]
 for material in slots[1:]:shell.data.materials.append(material)
 for poly,material in zip(shell.data.polygons,finishes):
  poly.material_index=slots.index(material)
  poly.use_smooth=poly.index<skin
 me=shell.data
 weights=me.attributes.new('bevel_weight_edge','FLOAT','EDGE')
 # Round the outer contours and the shoulder below the light, leaving
 # the continuous side panels and the hand-modeled bezel alone.
 n=len(rows)
 for e in me.edges:
  i,j=sorted(e.vertices)
  if j>=2*size:continue
  a,k=divmod(i,count)
  c,h=divmod(j,count)
  if (a==c and a in (5,6) and 4<=k<7) or (a==5 and c==6 and k in (4,7)):
   e.use_edge_sharp=True
  if ((a==c and a in (0,n-1,n,2*n-1)) or (k==h and k in (0,count-1) and c-a<=1)
      or (a==c and a in (4,5) and (a==4 or k<4 or k>=7))
      or (k==h and k in (3,8) and c<n) or (c==a+n and a in (0,n-1))):
   weights.data[e.index].value=1
 bevel=shell.modifiers['Milled edges']
 bevel.limit_method='WEIGHT'
 bevel.width=.00075
 shell.modifiers['Surface normals'].weight=15

C=collection('01 | Chassis')
root=joint('ROOT • Kestrel 07',(0,0,1))
# Bring the front of the waist out 11 mm, keeping the back at y=.083.
# Stop the rim below the lowest lamella, above the rotation bearing.
pelvis=loft('Pelvic yoke',D,[(.916,0,0,.04,.063),(.98,0,0,.046,.088),(1.017,0,.006,.061,.078),(1.04,0,.01,.097,.085),(1.061,0,.0065,.093,.0765)])
# The front of the waist changes slope by only 21 degrees. Carry the
# bevel through the shallow center so the rim never ends in a triangle.
pelvis.modifiers['Milled edges'].angle_limit=m.radians(19)
hip_shield()
loft('Waist rotation bearing',H,[(1.043,0,.011,.090,.070),(1.057,0,.011,.090,.070)],.002)
lumbar_joint=joint('Spine',(0,0,1.084),root)
mid_joint=joint('Chest',(0,0,1.134),lumbar_joint)
torso=joint('UpperChest',(0,0,1.184),mid_joint)
for i in (0,1.5,3):abdominal_shell(i)
# Continuous thorax. The breastplate wraps into a two-step side rebate.
v=[];faces=[];mats=[]
ribs=[(1.202,.103,.082,.092,.0),(1.223,.108,.113,.096,.0),
      (1.23,.11,.118,.097,.0),(1.295,.151,.139,.112,.016),
      (1.392,.186,.138,.115,.012),(1.444,.18,.102,.101,.008),
      (1.480,.111,.079,.092,0)]
# Shape the optical recess in the rib sections themselves. Every return,
# lens and ceramic edge shares its boundary with the adjacent surface.
def rib(j,k):
 z,w,front,back,lift=ribs[j]
 # Sweep the upper plate forward around the shoulder bearings.
 a=k*pi/32
 if 0<k<32:
  edge=min(k,32-k)
  shift=(0,0,0,.12,.405,.43,.15)[j]
  a+=m.copysign(shift*min(1,edge/2)*max(0,1-(edge-2)/12),16-k)
 power=lambda t:m.copysign(abs(t)**.78,t)
 inset=.004 if j>=2 and k in (1,31) else 0
 return V((-(w-inset)*power(cos(a)),-(front if k<32 else back)*power(sin(a)),z+lift*abs(cos(a))))
def panel(indices,ma):
 faces.append(indices);mats.append(ma)
vent_rims=[]
def intake(indices):
 # Tapered ceramic reveal, dark inner wall and recessed intake floor.
 corners=[v[i] for i in indices]
 previous=indices
 for u,h,depth,ma in [(.24,.24,0,W),(.32,.27,.0018,G),(.34,.29,.007,D)]:
  current=[]
  for x,y in [(u,h),(1-u,h),(1-u,1-h),(u,1-h)]:
   pt=corners[0].lerp(corners[1],x).lerp(corners[3].lerp(corners[2],x),y)
   current.append(len(v));v.append(pt+V((0,depth,-depth*.6)))
  for i in range(4):
   panel((previous[i-1],previous[i],current[i],current[i-1]),ma)
  if not depth:vent_rims.append((indices,current))
  previous=current
 panel(previous,D)
# Extra sections only where the cooling ribs roll into the flank.
rib_ends=[48+side*d for side in (-1,1) for d in
          (3.75,3.85,4.25,4.50,5.10,5.25,5.5,5.75,11.25,11.5,11.75,11.90)]
# Leave three full ceramic spans between each display end and the gasket.
# The two extra columns turn the same stepped bezel down each short edge.
screen_ends=[k for step in (5.22,5.44) for k in (step,32-step)]
columns=sorted(list(range(64))+rib_ends+screen_ends+[16+s*u for s in (-1,1) for u in (.23,1.65,2.55,3.35,3.75,4.55)])
N=len(columns)
# Band offsets from its centre, depth into the shell and finish above.
profile=[(-.013,0,E),(-.011,.002,G),(-.009,.0035,B),(-.0024,.0035,L),
         (.0024,.0035,B),(.009,.0035,G),(.011,.002,E),(.013,0,W)]
# Continue the sternum down to the waist. Each rib rises from and
# returns to the same surface, including where it crosses the chest.
# Continue the close spacing of the ribs down to the waist so the
# sidewall has enough sections to round into the narrowest part.
lumbar={round(1.052+i*.0085,4):0 for i in range(9)}
def rib_fade(k):
 t=max(0,min(1,(13-abs(k-48))/4))
 return t*t*(3-2*t)
# Round both shoulders explicitly so a threshold bevel cannot stop midway.
flank=[(0,0),(.0008,.00045),(.002,.0036),(.0035,.00545),(.005,.006)]
for i in range(5):
 for dz,depth in flank+[(.019-h,d) for h,d in reversed(flank)]:
  lumbar[round(1.131+i*.029+dz,4)]=depth
# Preserve the chest contours between the ridge samples.
for height,*_ in ribs[:3]:
 if height not in lumbar:
  a=max(z for z in lumbar if z<height)
  c=min(z for z in lumbar if z>height)
  lumbar[height]=lumbar[a]+(lumbar[c]-lumbar[a])*(height-a)/(c-a)
levels=sorted(lumbar)
def rib_inner(z):
 # Follow the narrower foot of the pack on the first split rib.
 return 0 if z<1.18 else 3.75 if z<1.213 else 5
def rib_relief(k,z):
 # Roll the ends down to the rubber over a short radius. Leave the
 # carrier land clear between the top three pairs of cooling fins.
 d=abs(k-48)
 run=min(12-d,d-rib_inner(z) if rib_inner(z) else 12)
 u=max(0,min(1,run/.75))
 return m.sqrt(u*(2-u))
def lower_section(k):
 angle=k*pi/32
 power=lambda t:m.copysign(abs(t)**.78,t)
 x,y=-power(cos(angle)),-power(sin(angle))
 controls=[V((x*.093,y*.074,1.02)),V((x*.082,.014+y*.068,1.12))]
 controls.extend(rib(j,k) for j in range(4))
 # Fade out before the lateral mounting lands.
 t=rib_fade(k)
 radial=V((x,y,0)).normalized()
 result=[]
 for z in levels:
  for j,(a,c) in enumerate(zip(controls,controls[1:])):
   if z>c.z+1e-6:continue
   h=c.z-a.z
   u=(z-a.z)/h
   point=a.lerp(c,u)
   if z<1.223 and t<1:
    # Match tangents across the waist and lower ribs. Leave the ridged
    # spine and the mounting rebate above the armor edge intact.
    before=controls[max(0,j-1)]
    after=controls[j+2]
    left=(c-before)/(c.z-before.z)
    right=(after-a)/(after.z-a.z) if j<2 else (c-a)/h
    curve=a.lerp(c,u*u*(3-2*u))+h*u*(1-u)*((1-u)*left-u*right)
    point=curve.lerp(point,t)
   # Ease the black flank into the chest slope below the piston foot.
   # Interpolate across both short transition spans, including the
   # side rebate, with the waist and mounting plane as end tangents.
   side_distance=min(abs(k-32),abs(k-64),k)
   if 1.202<=z<1.241 and side_distance<4:
    a,b,c,d,e=controls[1:]
    t0=(c-a)/(c.z-a.z)
    t1=(e-d)/(e.z-d.z)
    h=1.241-b.z
    u=(z-b.z)/h
    curve=b.lerp(d+t1*(1.241-d.z),u*u*(3-2*u))+h*u*(1-u)*((1-u)*t0-u*t1)
    point=point.lerp(curve,min(1,(4-side_distance)/3))
   result.append(point+lumbar[z]*rib_relief(k,z)*radial)
   break
 return result
# Separate steel face assignment keeps the rounded returns opaque.
rib_finish=G.copy()
rib_finish.name='Thorax | Cooling ribs'
for k in columns:
 lower,upper=rib(3,k),rib(4,k)
 section=lower_section(k)+[lower]
 reach=min(1,abs(upper.x)/.15) if k<=32 else 1
 center=.243+.53*reach
 for offset,depth,ma in profile:
  pt=lower.lerp(upper,center+offset*(1-.49*reach)/(upper.z-lower.z))
  edge=min(k,32-k)
  pt.y+=min(depth,0 if edge<=5 else .002 if edge<5.44 else .0035)
  section.append(pt)
 section.extend(rib(j,k) for j in range(4,7))
 v.extend(section)
stride=len(section)
breastplate=[]
upper_finishes=[W]+[p[2] for p in profile]+[W,W]
for i,k in enumerate(columns):
 d=abs((k+columns[(i+1)%N])*.5-16)
 for row in range(stride-1):
  # Keep the intake returns and illuminated strip on the armor face.
  if 2<=k<30 and (row>=len(levels) or levels[row]>=1.23):
   breastplate.append(len(faces))
  # Index the optical band relative to the first upper chest row.
  q=i*stride+row;r=(i+1)%N*stride+row
  j=row-len(levels)
  if row<len(levels):
   z=levels[row]
   ma=D
   if (36<=k<60 and (k<48-rib_inner(z) or k>=48+rib_inner(z)) and row+1<len(levels)
       and (lumbar[z] or lumbar[levels[row+1]])):ma=rib_finish
   elif 1<k<30 and z>=1.23:ma=W
   panel((q,r,r+1,q+1),ma)
   continue
  ma=upper_finishes[j]
  quad=(q,r,r+1,q+1)
  if k<2 or k>=30:ma=D
  elif 1<=j<=7 and d>11:ma=W
  elif 1<=j<=7 and d>10.78:ma=E
  elif 2<=j<=6 and d>10.56:ma=G
  elif j==4:
   ma=L if .23<d<1.65 else indicator if 2.55<d<3 or 3.35<d<3.75 or 4<d<4.55 else B
  if j==9 and 5<d<9:
   intake(quad)
   breastplate.extend(range(breastplate[-1]+1,len(faces)))
  else:panel(quad,ma)
panel(tuple(reversed(range(0,N*stride,stride))),D)
panel(tuple(range(stride-1,N*stride,stride)),D)
# Miter the seal in the plate's two surface directions. The side and
# bottom returns must travel the same distance right through each corner.
def chest_run(i,p):
 k=columns[i//stride]
 run=V((0,0,0))
 if k in (2,30):
  run=V((-p.y,p.x,0)).normalized()*(1 if k==2 else -1)
 if abs(p.z-1.23)<1e-6:run.z=1
 if abs(p.z-1.48)<1e-6:run+=(v[i-1]-p).normalized()
 return run
# Redistribute the close rows shared with the rear ribs above the return.
for i in {i for index in breastplate for i in faces[index]}:
 p=v[i]
 if 1.23001<p.z<1.247:
  p.z+=.0061*(1.247-p.z)/.017
def chest_normal(i,p):
 slope=max(0,min(1,(p.z-1.409)/.065))
 return V((p.x,p.y,0)).normalized()+V((0,0,slope*1.4))
raise_plating(v,faces,mats,breastplate,chest_normal,
              rolled=True,rim_direction=chest_run)
# Fit each opening to the finished ceramic slope. Applying the lift
# independently to the inner corners would warp the narrow surrounds.
vent_edges=set()
for (a,c,d,e),rim in vent_rims:
 for j,(x,y) in enumerate(((.24,.24),(.76,.24),(.76,.76),(.24,.76))):
  v[rim[j]]=v[a].lerp(v[c],x).lerp(v[e].lerp(v[d],x),y)
  vent_edges.add(tuple(sorted((rim[j-1],rim[j]))))
chest=mesh('Rib cage | Fitted sternum',v,faces,D,.00055)
# Keep the automatic bevel off the modeled seal and ceramic return.
import bmesh
bevel=chest.modifiers['Milled edges']
bevel.limit_method='WEIGHT'
bm=bmesh.new();bm.from_mesh(chest.data)
weights=bm.edges.layers.float.new('bevel_weight_edge')
for edge in bm.edges:
 if tuple(sorted(vtx.index for vtx in edge.verts)) in vent_edges:edge.smooth=False
 if any(mats[f.index]==rib_finish for f in edge.link_faces):
  if any(mats[f.index]!=rib_finish for f in edge.link_faces):edge.smooth=False
  continue
 if all(mats[f.index]==D for f in edge.link_faces) and all(
     1.20<vtx.co.z+chest.location.z<1.244 for vtx in edge.verts):continue
 if edge.calc_face_angle(0)>.38 and all(vtx.index<N*stride for vtx in edge.verts):
  edge[weights]=1
bm.to_mesh(chest.data);bm.free();chest.data.update()
# Weight the hard armor panels only. The exposed flank needs smooth
# normals across the unevenly spaced rows of the rear cooling ribs.
hard_panels=chest.vertex_groups.new(name='Armor and rib details')
vent_vertices={i for corners,rim in vent_rims for i in (*corners,*rim)}
hard_panels.add([i for i,p in enumerate(v) if i not in vent_vertices and (p.z>=1.223 and p.y<-.025 or p.z>1.27)],1,'REPLACE')
chest.modifiers['Surface normals'].vertex_group=hard_panels.name
slots=[D,G,W,E,B,L,indicator,rubber,rib_finish]
for ma in slots[1:]:chest.data.materials.append(ma)
for f,ma in zip(chest.data.polygons,mats):f.material_index=slots.index(ma)
# Printed serial follows the ceramic instead of occupying a separate badge.
data=b.data.curves.new('K / 07','FONT');data.body='K / 07';data.size=.022
data.align_x='CENTER';data.align_y='CENTER'
serial=obj('Sternum | Serial',data,(0,-.16,1.367),torso)
serial.rotation_euler.x=pi/2;data.materials.append(G)
sub=serial.modifiers.new('Conform lettering','SUBSURF');sub.subdivision_type='SIMPLE';sub.levels=2
wrap=serial.modifiers.new('Pad print','SHRINKWRAP');wrap.target=chest
wrap.wrap_method='PROJECT';wrap.use_project_z=True;wrap.use_negative_direction=True;wrap.offset=.00012
# Molded dust boots. Each loop follows a fraction of the joint travel.
boot=mat('Bellows | Graphite rubber',(.019,.027,.038),.015,.48)
nodes=boot.node_tree.nodes
noise=nodes.new('ShaderNodeTexNoise')
noise.inputs['Scale'].default_value=210
noise.inputs['Detail'].default_value=2
grain=nodes.new('ShaderNodeBump')
grain.inputs['Strength'].default_value=.21
grain.inputs['Distance'].default_value=.000085
boot.node_tree.links.new(noise.outputs['Fac'],grain.inputs['Height'])
boot.node_tree.links.new(grain.outputs[0],nodes.get('Principled BSDF').inputs['Normal'])
boots=[]
def bellows(label,target,low,high,folds,neck=False):
 n=96
 rows=[]
 steps=folds*20
 for i in range(steps+1):
  t=i/steps
  z=low+(high-low)*t
  ridge=.5-.5*cos(2*pi*i/20)
  if neck:
   radius=.0465+.0085*ridge
   rows.append((z,0,0,radius,radius))
  else:
   # Rounded lips surround the spindle and seat inside the upper ferrule.
   ridge=.5-.5*cos(2*pi*folds*max(0,min(1,(t-.06)/.86)))
   w=.025+.0075*t+.0063*ridge
   h=.029+.007*t+.0063*ridge
   rows.append((z,s*.303,-.094+(z-.831)/3,w,h,-h*.304))
 sleeve=loft(label,boot,rows,0,1,n)
 weights=sleeve.vertex_groups.new(name='Moving cuff')
 for i in range(steps+1):
  t=max(0,min(1,(i/steps-.045)/.91))
  weights.add(list(range(i*n,(i+1)*n)),t if neck else 1-t,'REPLACE')
 sleeve.data.set_sharp_from_angle(angle=1.2)
 boots.append((sleeve,target))
neck_axis=(0,0,1.54)
def neck():
 # Seat the foot on the flat clavicle deck with 7 mm of front land.
 # Only the foot shifts aft. The bearing remains on the head pivot.
 rows=[(1.479,.078,.075,.006,D),(1.482,.078,.075,.006,D),
       (1.482,.080,.078,.006,G),(1.493,.069,.067,.002,G),
       (1.497,.064,.064,0,G),(1.497,.050,.050,0,G)]
 rows.extend([(1.5,.050,.050,0,G),(1.501,.049,.049,0,D)])
 bellows('Neck | Bellows','Head',1.499,1.544,5,True)
 n=64
 verts=[];faces=[]
 for j,(z,w,h,y,ma) in enumerate(rows):
  for k in range(n):
   angle=2*pi*k/n
   verts.append((w*cos(angle),y+h*sin(angle),z))
   if j:
    p=(j-1)*n+k;q=(j-1)*n+(k+1)%n
    faces.append((p,q,q+n,p+n))
 faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
 part=mesh('Neck | Collar',verts,faces,G,.00048)
 part.data.materials.append(D)
 for poly in part.data.polygons[:-2]:
  if rows[poly.index//n+1][-1]==D:poly.material_index=1
 part.data.polygons[-1].material_index=1
neck()
# A single flanged carrier spans both radiator feet and narrows to a
# central tongue between the ribs. Fit its roots to the actual thorax.
dock_y=.120
def dorsal_seal(outline):
 # Offset each edge in the carrier plane, then project onto the rubber.
 corners=[V((x,0,z)) for x,z in outline]
 offsets=[]
 for i,p in enumerate(corners):
  a=(p-corners[i-1]).normalized()
  c=(corners[(i+1)%len(corners)]-p).normalized()
  offsets.append(V((0,1,0)).cross(a+c)/(1+a.dot(c)))
 samples=[]
 for i,p in enumerate(corners):
  q=corners[(i+1)%len(corners)]
  count=m.ceil((q-p).length/.002)
  for k in range(count):
   samples.append((p.lerp(q,k/count),offsets[i].lerp(offsets[(i+1)%len(corners)],k/count)))
 # Keep the same exposed section all around. Bury the tail into the flexible skin.
 verts=[];faces=[]
 n=len(samples)
 for width,rise in seal_profile:
  depth=-5 if rise<0 else rise
  for p,outward in samples:
   origin=p+.001*(width-1.15)*outward+V((0,.2,0))
   hit,contact,normal,_=chest.ray_cast(origin-chest.location,V((0,-1,0)))
   if not hit:raise ValueError('Unseated carrier seal')
   verts.append(contact+chest.location+V((0,.001*depth,0)))
 for j in range(len(seal_profile)):
  for k in range(n):
   a=j*n+k;c=j*n+(k+1)%n
   faces.append((a,c,(c+n)%len(verts),(a+n)%len(verts)))
 seal=mesh('Dorsal | Carrier seal',verts,faces,rubber)
 seal.data.set_sharp_from_angle(angle=.96)
def dorsal_carrier():
 half=[(.023,1.186),(.047,1.226),(.047,1.312),(.059,1.329),
       (.129,1.329),(.143,1.343),(.143,1.413),(.123,1.439),
       (.060,1.439),(.039,1.455)]
 outline=half+[(-x,z) for x,z in reversed(half)]
 dorsal_seal(outline)
 carrier=plate('Dorsal | Carrier',G,[(x,.03,z) for x,z in outline],(0,dock_y-.03,0),.0016)
 # Machine the hidden side from an inset copy of the thorax. The web
 # keys 1 mm into the skin without continuing into the shoulder drives.
 cutter=mesh('Thorax seat',[chest.location+p.co-V((0,.001,0)) for p in chest.data.vertices],
             [tuple(f.vertices) for f in chest.data.polygons],G)
 cutter.modifiers.new('Planar seat facets','TRIANGULATE')
 b.context.view_layer.objects.active=cutter
 b.ops.object.modifier_apply(modifier='Planar seat facets')
 form_part(carrier,cutter)
 carrier.data.materials.append(rubber)
 return carrier
carrier=dorsal_carrier()

def back_module(x):
 # Each section runs across the exposed face, around its chamfered sides
 # and down to a locating foot. Form the ducts directly in that perimeter.
 radiator=x!=0
 shell=W if radiator else G
 verts=[];faces=[];finishes=[];panels=[]
 def section(z,w,y,depth=0,face=None,trim=None,edge=None,duct=None):
  nonlocal previous
  # x fractions from the centreline. Keep the duct inside the ceramic lip.
  half=[(.44,depth),(.57,depth),(.64,depth*.32),(.69,0),(.79,0),(.86,0),(1,min(.010,(y-dock_y)*.40))]
  if duct:
   rim,wall,_,_,_=duct
   half=[(.44,depth),(.57,depth),(.583,wall),(.62,rim),(.66,0),(.86,0),half[-1]]
  back=dock_y-.002
  path=[(x+sign*w*u,y-d,z) for sign in (-1,1)
        for u,d in (reversed(half) if sign<0 else half)]
  path.extend([(x+w*.87,back+.003,z),(x+w*.54,back,z),
               (x-w*.54,back,z),(x-w*.87,back+.003,z)])
  start=len(verts);verts.extend(path)
  if start:
   for k,ma in enumerate(previous):
    a=start+k;b=start+(k+1)%len(path)
    if radiator and k<13 and 1.321<z<=1.451:panels.append(len(faces))
    faces.append((a-len(path),a,b,b-len(path)))
    finishes.append(ma)
  else:
   faces.append(tuple(range(len(path))));finishes.append(D)
  skin=edge or shell
  fields=[face or skin,trim or face or skin,trim or skin,skin,skin,skin]
  if duct:fields=[face,*duct[2:],skin,skin]
  previous=fields[::-1]+[face or skin]+fields+[D,D,D,D,D]
 previous=[]
 corners=[]
 def bank(z,count,w,y,pitch):
  # The three outer spans are the sidewall, silver return and steel rim.
  def cut(h,d,ma,rim=.0018,wall=.00245,sides=(D,H,G)):
   section(h,w,y,d,ma,duct=(rim,wall,*sides))
  cut(z-.005,0,G,0,0,(G,G,G))
  corners.extend([(len(faces),2,False),(len(faces)+18,3,False)])
  cut(z-.003,.0018,H,.0018,.0018,(H,H,G))
  cut(z-.0015,.00245,D)
  for k in range(count):
   for dz,depth,ma in louver_profile:
    cut(z+(k+dz/12)*pitch,depth,ma)
  end=z+count*pitch
  cut(end,.007,D)
  cut(end+.0015,.00245,H,sides=(H,H,G))
  corners.extend([(len(faces),3,True),(len(faces)+18,2,True)])
  cut(end+.003,.0018,G,.0018,.0018,(G,G,G))
  cut(end+.005,0,shell,0,0,(shell,shell,shell))
 if radiator:
  section(1.315,.039,.143,edge=D)
  section(1.321,.043,.15)
  section(1.328,.044,.151)
  bank(1.338,6,.044,.151,.012)
  section(1.421,.044,.151)
  section(1.441,.041,.145)
  section(1.451,.032,.135,edge=G)
  section(1.453,.030,.132)
 else:
  section(1.180,.032,.135,edge=D)
  section(1.193,.038,.143)
  section(1.226,.053,.157,edge=T)
  section(1.232,.054,.161)
  bank(1.242,7,.054,.161,.012)
  section(1.338,.054,.161,0,T,T)
  section(1.345,.054,.161,.003,B,B)
  for k in range(3):
   h=1.352+.011*k
   section(h,.054,.161,.003,L,B)
   section(h+.0036,.054,.161,.003,B,B)
  section(1.384,.054,.161,.003,T,T)
  section(1.39,.054,.161)
  section(1.397,.054,.161,edge=A)
  section(1.401,.054,.161)
  section(1.417,.054,.161)
  section(1.448,.047,.149)
  section(1.464,.039,.132)
 faces.append(tuple(reversed(range(len(verts)-len(previous),len(verts)))));finishes.append(D)
 seat=[(x+(u-x)*1.035,y,z) for u,y,z in verts]
 seat_faces=list(faces)
 if radiator:
  def normal(i,p):
   k=i%18
   slope=max(0,min(1,(p.z-1.421)/.030))
   return V((-1 if k==0 else 1 if k==13 else 0,1,slope)).normalized()
  def inward(i,p):
   k=i%18
   run=V((0,0,0))
   if k in (0,13):run+=(V(verts[i+(1 if k==0 else -1)])-p).normalized()
   if p.z<1.322:run+=(V(verts[i+18])-p).normalized()
   if p.z>1.45:run+=(V(verts[i-18])-p).normalized()
   return run
  raise_plating(verts,faces,finishes,panels,normal,rolled=True,rim_direction=inward,seal_scale=.6)
 for row,left,top in corners:
  for k in (left,12-left):
   miter_vent(faces,finishes,row+k,top!=(k!=left))
 part=mesh('Scapular radiator' if radiator else 'Dorsal power spine',verts,faces,D,0 if radiator else .00025)
 if radiator:part.data.set_sharp_from_angle(angle=.72)
 slots=[D,G,W,E,B,T,L,A,rubber,H]
 for material in slots[1:]:part.data.materials.append(material)
 for poly,material in zip(part.data.polygons,finishes):poly.material_index=slots.index(material)
 # Separate the blade highlights from the jambs and the painted face.
 for poly in part.data.polygons:
  if poly.material_index in (0,1,9) and all((1.332<v[2]<1.416 if radiator else 1.236<v[2]<1.332)
       and abs(v[0]-x)<.037 for v in (verts[i] for i in poly.vertices)):
   poly.use_smooth=False
 # Cut the matching recess with the actual chamfered return so each
 # housing rests on a continuous floor and is captured at both sides.
 cutter=mesh('Housing seat',seat,seat_faces,G)
 cutter.data.materials.append(rubber)
 for poly in cutter.data.polygons:poly.material_index=1
 form_part(carrier,cutter)
back_module(0)
for s in [-1,1]:
 def P(x,y,z):return (s*x,y,z)
 # Keep the socket root above the 1.230 m break in the flank.
 waist_drive(P(0.119,0,1.062),P(0.144,0,1.235))
 back_module(s*.111)
 # Flat lands on the manifold and underside of the radiator take the fittings.
 for k in range(2):
  z=1.249+.028*k
  x=.131-.033*k
  y=.133
  radius=.019 if k else .032
  hose('Coolant '+('return' if k else 'feed'),
       [P(.054,y,z),P(x-radius,y,z),P(x,y,z+radius),P(x,y,1.315)],
       .0055,D if k else A,elbow=True)

# Keep the machined lands planar across the long faces left by the cuts.
carrier.data.set_sharp_from_angle(angle=.48)
for face in carrier.data.polygons:
 if len(face.vertices)>4 or abs(face.normal.x)>.999:face.use_smooth=False

C=collection('02 | Sensor helmet')
head=joint('Head',neck_axis,torso)
loft('Neck | Helmet ferrule',G,[(1.542,0,0,.049,.049),(1.544,0,0,.052,.052),(1.549,0,0,.052,.052)],.00055,1,96)
visor=loft('Visor • panoramic',B,[(1.536,0,-.081,.037,.05),(1.573,0,-.077,.07,.078),(1.651,0,-.067,.101,.101),(1.702,0,-.047,.102,.107,.014),(1.731,0,-.036,.088,.085,.016)],.006,.81)
# Pull only the hidden return of the lens forward, keeping the optical
# surface and its shader coordinates intact through the chin opening.
for vert in visor.data.vertices:
 p=vert.co+visor.location
 # Tuck the top return under the carbon brow at both temples.
 # Leave the front arc and the row carrying the HUD untouched.
 if p.z>1.68:
  t=max(0,min(1,(p.y+.126)/.065))
  vert.co.x*=1-.048*t*t*(3-2*t)
 if p.y>-.081 and p.z<1.574:
  clearance=.069 if p.z<1.55 else .036
  vert.co.y=min(p.y,-clearance)-visor.location.y
visor.data.update()
# Preserve the rubber grain without the tan paint-chip threshold.
seal=D.copy();seal.name='Brow | Carbon seal'
tone=seal.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].links[0].from_node
tone.color_ramp.elements.remove(tone.color_ramp.elements[0])
def helmet_shell():
 # Continuous horizontal sections from the neck seal to the crown.
 # The brow rolls forward over the glass, fading into the temples.
 rows=[ # height, half width, side y, front y, back y, brow drop
  (1.546,.059,0,-.068,.065,0),
  (1.547,.061,0,-.069,.067,0),
  (1.549,.062,0,-.070,.068,0),
  (1.553,.068,0,-.075,.075,0),
  (1.605,.093,-.004,-.099,.111,0),
  (1.653,.101,-.014,-.130,.112,0),
  (1.686,.104,-.024,-.151,.111,.009),
  (1.692,.105,-.025,-.163,.1105,.012),
  (1.694,.106,-.0253,-.169,.1103,.014),
  (1.696,.107,-.0255,-.170,.1101,.014),
  (1.703,.108,-.026,-.171,.1095,.006),
  (1.710,.109,-.026,-.171,.109,.003),
  (1.729,.108,-.024,-.161,.105,0),
  (1.754,.099,-.020,-.137,.095,0),
  (1.779,.078,-.013,-.100,.077,0),
  (1.795,.051,-.007,-.062,.051,0),
  (1.802,.025,-.005,-.032,.023,0),
  (1.804,.009,-.005,-.015,.005,0)]
 n=48
 verts=[];faces=[]
 for j,(z,w,y,front,back,drop) in enumerate(rows):
  for i in range(n):
   a=2*pi*i/n
   f=-sin(a)
   exponent=.85 if j<13 else min(1,.85+.04*(j-13))
   # Closely spaced brow rings follow one fair curve around the sides.
   radius=.1085-1.60*(z-1.721)**2 if 5<=j<=12 else w
   x=radius*m.copysign(abs(cos(a))**exponent,cos(a))
   depth=(front if f>0 else back)-y
   verts.append((x,y+depth*abs(f)**exponent,z-drop*max(0,f)))
   # Carry the skull's side wall forward under the receiver, then roll
   # it in toward the visor. Both cheeks share the crown's control cage.
   col=12-abs(i-36)
   if 0<=col<=12 and j<=5:
    # Distance forward and relief from the broad filter land, in mm.
    section=[(4,0),(20,0),(36,0),(50,0),(64,0),(75,0),(80,1),
             (82,4),(84,12),(88,26),(92,46),(94,70),(95,100)]
    run,relief=section[col]
    height=z
    if j==4:height=1.608
    width=.103+.27*(height-1.6)
    xside=width-.00007*(run-50)-.001*relief
    if col==12:xside=0
    elif col>=9:xside=width*(12-col)/4
    if j==5:
     # The upper return disappears into the glass below the brow.
     xside=min(xside,.100-.00036*max(0,run-31))
     run+=max(0,col-6)*4
    pt=V((m.copysign(xside,cos(a)),-run*.001,height))
    blend=(.22,.37,.8,.98,1,1)[j]
    if col==0:blend=0
    elif col==1:blend*=.68
    verts[-1]=V(verts[-1]).lerp(pt,blend)
 # Subdivision carries the seals around the crown and the lower jaw.
 # The brow fades out at the receiver to keep the rear shell continuous.
 cage=list(map(V,verts));verts=[];bands=[]
 def course(j,t,lift,front,back,temple=False):
  for k in range(n):
   a=2*pi*k/n
   p=cage[j*n+k].lerp(cage[(j+1)*n+k],t)
   fade=min(1,max(0,-sin(a)*2.8)) if temple else 1
   verts.append(p+.001*lift*fade*V((cos(a),sin(a),0)))
  bands.append((front,back))
 course(0,0,0,1,1)
 for t,mm,ma in [(0,0,3),(.28,.7,3),(.55,.85,3),(.76,.45,3),
                 (.82,2.25,2),(.90,3.4,2),(1,3.9,0)]:
  course(1,t,mm,ma,ma)
 for j in range(3,10):course(j,0,0,1 if j>=5 else 0,0)
 for t,mm,ma in [(0,0,1),(.16,0,3),(.26,.9,3),(.42,1.45,3),(.59,1.45,3),
                 (.67,.9,3),(.73,.85,2),(.76,3.45,2),(.85,4.35,0),(1,4.7,0)]:
  course(10,t,mm,ma,0,True)
 for j in range(12,len(rows)-1):course(j,0,2 if j==12 else 0,0,0,True)
 course(len(rows)-2,1,0,0,0)
 for j in range(len(bands)-1):
  for i in range(n):
   p=j*n+i;q=j*n+(i+1)%n
   faces.append((p,q,q+n,p+n))
 faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
 body=mesh('Helmet | Continuous shell',verts,faces,W)
 for ma in (seal,E,rubber):body.data.materials.append(ma)
 for poly in body.data.polygons[:-2]:
  j,k=divmod(poly.index,n)
  poly.material_index=bands[j][0 if k>=n//2 else 1]
 body.data.polygons[-2].material_index=1
 smooth=body.modifiers.new('Crown curvature','SUBSURF')
 smooth.levels=smooth.render_levels=2
 return body
helmet=helmet_shell()
def filter_slot(body,a,c,normal,width):
 # Match the sternum intakes with a square-cut steel reveal and dark throat.
 # Matching material indices transfer the lip and walls onto the cut.
 for material in (G,D):
  if material.name not in body.data.materials:body.data.materials.append(material)
 center=(a+c)*.5
 u=normal.cross(c-a).normalized()
 v=normal.cross(u)
 verts=[];faces=[]
 for j,(depth,inset) in enumerate([(-.003,.0007),(-.00085,.0007),(.0001,0),(.002,0)]):
  x=width/2-inset;y=(c-a).length/2-inset
  path=[(-x,-y),(x,-y),(x,y),(-x,y)]
  for k,(dx,dy) in enumerate(path):
   verts.append(center+normal*depth+u*dx+v*dy)
   if j:
    p=(j-1)*4+k;q=(j-1)*4+(k+1)%4
    faces.append((p,q,q+4,p+4))
 faces.extend([tuple(reversed(range(4))),tuple(range(12,16))])
 tool=mesh('Filter pocket cutter',verts,faces,body.data.materials[0])
 for material in list(body.data.materials)[1:]:tool.data.materials.append(material)
 for poly in tool.data.polygons:
  poly.material_index=body.data.materials.find((G if 4<=poly.index<12 else D).name)
 form_part(body,tool)
def filter_finish(body):
 edge=body.modifiers.new('Filter edge break','BEVEL')
 edge.width=.00012;edge.segments=2;edge.angle_limit=.52
 body.modifiers.new('Filter normals','WEIGHTED_NORMAL')

# Give the receiver a machined seat in the chassis. The helmet flares
# locally to meet the rim while the lens ends inside the same opening.
ear_y,ear_z,ear_radius=-.007,1.639,.058
b.context.view_layer.objects.active=helmet
b.ops.object.modifier_apply(modifier='Crown curvature')
for vertex in helmet.data.vertices:
 p=vertex.co+helmet.location
 radius=m.hypot(p.y-ear_y,p.z-ear_z)
 t=min(1,max(0,(.092-radius)/.026))
 if t:
  # Let the temple taper into the jaw below the receiver.
  low=max(0,min(1,(ear_z-p.z)/.060))
  front=max(0,min(1,(ear_y-p.y)/.052))
  land=.1015-.012*low*low
  brow=max(0,min(1,(p.z-1.647)/.028))
  land-=front*front*(.014+.015*low-.012*brow)
  if p.z<1.631:t*=max(0,min(1,(p.y+.044)/.036))
  vertex.co.x+=m.copysign(1,p.x)*(land-abs(p.x))*t*t*(3-2*t)
helmet.data.update()
helmet.modifiers.new('Socket cutting surface','TRIANGULATE')

def socket_wall(body,depth):
 # Continue every edge of the curved opening down to the seat, avoiding
 # long, nearly collinear polygons on the cylindrical return.
 import bmesh
 bm=bmesh.new();bm.from_mesh(body.data)
 cut=[f for f in bm.faces if any(abs(s*(v.co.x+body.location.x)-depth)<1e-6
      and m.hypot(v.co.y+body.location.y-ear_y,v.co.z+body.location.z-ear_z)<.06001 for v in f.verts)]
 bmesh.ops.delete(bm,geom=cut,context='FACES')
 rim=[e for e in bm.edges if e.is_boundary]
 foot={}
 for e in rim:
  for v in e.verts:
   if v not in foot:
    p=v.co.copy();p.x=s*depth-body.location.x
    foot[v]=bm.verts.new(p)
 hub=bm.verts.new(V(P(depth,ear_y,ear_z+.0026))-body.location)
 for e in rim:
  loop=e.link_loops[0]
  a,c=loop.vert,loop.link_loop_next.vert
  wall=bm.faces.new([c,a,foot[a],foot[c]])
  wall.material_index=1;wall.smooth=True
  bm.faces.new([foot[c],foot[a],hub]).material_index=1
 bm.to_mesh(body.data);bm.free()
 body.data.update()

def receiver_socket():
 # One concentric opening through both cosmetic skins. Retain a solid
 # bottom in the helmet to support the inboard end of the cartridge.
 def center(x):return V(P(x,ear_y,ear_z))
 for body,depth in [(helmet,.061),(visor,.046)]:
  cutter=rod('Receiver relief',center(depth),center(.145),.060,body.data.materials[0],edge=0,N=96)
  form_part(body,cutter)
  if body==helmet:socket_wall(body,depth)
  body.data.set_sharp_from_angle(angle=.65)
 # A continuous turned shoulder carries the seal and inset face.
 rows=[(.0605,.054,G),(.076,.054,G),(.076,.0598,rubber),
       (.1019,.0598,rubber),(.1024,.0593,rubber),(.1025,.058,rubber),
       (.1025,.055,D),(.101,.054,D),(.100,.053,G),
       (.104,.053,G),(.108,.049,G),(.108,.047,D),
       (.109,.046,G),(.114,.046,G),(.116,.044,G),
       (.116,.033,D),(.117,.032,B),(.119,.031,B),
       (.119,.024,A),(.121,.023,A),(.121,.017,B),
       (.122,.016,B),(.122,.006,L)]
 verts=[];faces=[];materials=[]
 n=64
 for j,(x,r,ma) in enumerate(rows):
  for i in range(n):
   a=2*pi*i/n
   verts.append(P(x,ear_y+r*cos(a),ear_z+r*sin(a)))
   if j:
    p=(j-1)*n+i;q=(j-1)*n+(i+1)%n
    faces.append((p,q,q+n,p+n));materials.append(rows[j-1][2])
 faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
 materials.extend([G,L])
 part=mesh('Ear | Receiver cartridge',verts,faces if s>0 else [f[::-1] for f in faces],G)
 slots=[G,rubber,D,B,A,L]
 for ma in slots[1:]:part.data.materials.append(ma)
 for poly,ma in zip(part.data.polygons,materials):poly.material_index=slots.index(ma)
 part.data.set_sharp_from_angle(angle=.57)
 for i in range(6):
  y=ear_y+.038*cos(i*pi/3);z=ear_z+.038*sin(i*pi/3)
  rod('Headset fastener',P(.115,y,z),P(.1175,y,z),.003,H,N=6,edge=.0004)

for s in [-1,1]:
 receiver_socket()
 # Sample the continuous helmet surface at each end of the vents.
 def cheek_surface(y,z):
  ray=V(P(.15,y,z))-helmet.location
  hit,p,_,_=helmet.ray_cast(ray,V((-s,0,0)))
  if not hit:raise ValueError('Missing cheek surface')
  return p+helmet.location
 for i in range(3):
  y=-.067+i*.009
  a=cheek_surface(y,1.564)
  c=cheek_surface(y+.004,1.59-.002*i)
  filter_slot(helmet,a,c,V((s,-.07,-.27)).normalized(),.0052)
 helmet.data.set_sharp_from_angle(angle=.65)
helmet.modifiers.new('Filter wall triangulation','TRIANGULATE').min_vertices=5
# The optical trace lives in the glass shader, in visor-local coordinates.
display=B.copy();display.name='K07 | Sapphire HUD'
visor.data.materials[0]=display
t=display.node_tree
split=t.nodes.new('ShaderNodeSeparateXYZ')
t.links.new(t.nodes.new('ShaderNodeTexCoord').outputs['Object'],split.inputs[0])
def calc(op,x,y=0):
 n=t.nodes.new('ShaderNodeMath');n.operation=op
 for inp,value in zip(n.inputs,(x,y)):
  if isinstance(value,(float,int)):inp.default_value=value
  else:t.links.new(value,inp)
 return n.outputs[0]
x=calc('ABSOLUTE',split.outputs[0])
def fade(value,start,end):
 n=t.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';n.clamp=True
 t.links.new(value,n.inputs[0])
 for i,num in enumerate((start,end,1,0),1):n.inputs[i].default_value=num
 return n.outputs[0]
front=fade(split.outputs[1],-.127-visor.location.y,-.098-visor.location.y)
z=calc('SUBTRACT',split.outputs[2],1.645-visor.location.z)
dist=calc('ABSOLUTE',calc('SUBTRACT',z,calc('MULTIPLY',x,.14)))
# Bright core and softer phosphor falloff with tapered outer ends.
edge=calc('MAXIMUM',0,calc('SUBTRACT',x,.052))
dist=calc('ADD',dist,calc('MULTIPLY',edge,.066))
def falloff(scale):
 return calc('MAXIMUM',0,calc('SUBTRACT',1,calc('MULTIPLY',dist,scale)))
core=calc('MINIMUM',1,calc('MULTIPLY',falloff(312),5))
halo=calc('POWER',falloff(62),3)
core=calc('MULTIPLY',core,fade(x,.061,.083))
halo=calc('MULTIPLY',halo,fade(x,.063,.092))
signal=calc('ADD',calc('MULTIPLY',core,4),calc('MULTIPLY',halo,.56))

bs=t.nodes.get('Principled BSDF')
bs.inputs['Emission Color'].default_value=(.015,.69,1,1)
t.links.new(calc('MULTIPLY',front,signal),bs.inputs['Emission Strength'])
def rear_processor(shell):
 # Sample the finished helmet so the gasket follows the shell at every edge.
 wall=shell.evaluated_get(b.context.evaluated_depsgraph_get())
 verts=[];faces=[];materials=[]
 def vertex(x,y,z):
  verts.append((x,y,z))
  return len(verts)-1
 def skin_y(x,z):
  hit,p,_,_=wall.ray_cast(V((x,.2,z))-shell.location,V((0,-1,0)))
  if not hit:raise ValueError('Missing rear helmet seat')
  return p.y+shell.location.y
 def panel(points,ma):
  faces.append(points);materials.append(ma)
 def bridge(a,c,ma):
  for k in range(len(a)):
   panel((a[k-1],a[k],c[k],c[k-1]),ma)
 # Each aperture folds into the face. The top lip shades the dark throat.
 def pocket(loop,z,light):
  w,h=(.020,.0036) if light else (.040,.0052)
  steps=[(0,0,0,0,G),(.0012,.001,.001,.001,T)]
  if light:steps.append((.002,.0015,.0016,.0016,D))
  else:steps.extend([(.002,.002,.006,.0025,G),(.003,.003,.007,.007,D)])
  for dx,dz,base,top,ma in steps:
   rim=[vertex(sign*(w-dx),.122-depth,z+level*(h-dz))
        for sign,level,depth in [(-1,-1,base),(-1,1,top),(1,1,top),(1,-1,base)]]
   if not dx:
    panel((loop[0],loop[1],rim[1],rim[0]),ma)
    panel((*loop[1:8],rim[2],rim[1]),ma)
    panel((loop[7],loop[8],rim[3],rim[2]),ma)
    panel((*loop[8:],loop[0],rim[0],rim[3]),ma)
   else:bridge(loop,rim,ma)
   loop=rim
  panel(loop,indicator if light else D)
 rows=[(1.566,.033)]+[(1.604+.015*i,.049) for i in range(6)]+[(1.712,.034)]
 strips=[];width=dict(rows)
 for j,(z,w) in enumerate(rows):
  row=[]
  for u in (-1,-.66,-.33,0,.33,.66,1):
   x=w*u
   row.append(vertex(x,skin_y(x,z)+.008 if j in (0,len(rows)-1) else .122,z))
  strips.append(row)
 for j,(low,high) in enumerate(zip(strips,strips[1:])):
  if 1<=j<=5:
   pocket(low[:1]+high+low[:0:-1],rows[j][0]+.0075,j==5)
  else:
   for k in range(6):panel((low[k],high[k],high[k+1],low[k+1]),G)
 border=[row[0] for row in strips]+strips[-1][1:]+[row[-1] for row in strips[-2::-1]]+strips[0][-2:0:-1]
 # Sample the long diagonal returns more often than the flat housing
 # face so the rubber follows the crown instead of cutting across it.
 def seat(i,offset,lip):
  x,_,z=verts[i]
  x+=offset*x/width[z]
  if z==rows[0][0]:z-=lip
  elif z==rows[-1][0]:z+=lip
  return x,z
 loop=[]
 for offset,lip,depth,ma in [(.006,.003,.004,G),(.0065,.0035,.0035,G),
                             (.0065,.0035,.0026,D),(.0072,.0042,.0026,rubber),
                             (.0079,.0049,.0022,rubber),(.0083,.0053,.0015,rubber),
                             (.0083,.0053,-.002,D)]:
  ring=[]
  for k,i in enumerate(border):
   a=border[k-1]
   x0,z0=seat(a,offset,lip);x1,z1=seat(i,offset,lip)
   steps=4 if abs(verts[a][2]-verts[i][2])>.025 else 1
   for j in range(steps):
    x=x0+(x1-x0)*j/steps;z=z0+(z1-z0)*j/steps
    ring.append(vertex(x,skin_y(x,z)+depth,z))
   if not loop:panel((*ring[-steps:],len(verts),i,a),ma)
  if loop:bridge(ring,loop,ma)
  else:faces[-1]=(*faces[-1][:-3],ring[0],i,a)
  loop=ring
 hub=vertex(0,.071,1.642)
 for k,i in enumerate(loop):panel((i,loop[k-1],hub),D)
 part=mesh('Occipital processor',verts,faces,G,.0002)
 slots=[G,T,D,indicator,rubber]
 for ma in slots[1:]:part.data.materials.append(ma)
 for poly,ma in zip(part.data.polygons,materials):poly.material_index=slots.index(ma)
rear_processor(helmet)
def chin_guard():
 # Millimetre stations run from the front centre around the cheek and
 # back to the throat. The two upper rows form the mandible faces.
 rows=[
  [(0,-131,1531),(23,-129,1531),(34,-119,1531),(39,-103,1531),
   (40,-85,1531),(35,-69,1531),(25,-61,1531),(0,-62,1531)],
  [(0,-146,1543),(27,-143,1543),(44,-137,1543),(62,-108,1543),
   (65,-76,1543),(57,-46,1543),(34,-52,1543),(0,-62,1543)],
  [(0,-151,1549),(26,-150,1549),(45,-147,1547),(86,-116,1582),
   (86,-79,1577),(72,-31,1557),(38,-46,1554),(0,-59,1554)],
  [(0,-157,1558),(24,-156,1558),(35,-154,1558),(87,-115,1606),
   (87,-78,1593),(71,-31,1574),(38,-46,1565),(0,-59,1565)]]
 verts=[];faces=[]
 for j,row in enumerate(rows):
  path=row+[(-x,y,z) for x,y,z in row[-2:0:-1]]
  n=len(path)
  for i,p in enumerate(path):
   verts.append(V(p)*.001)
   if j:
    a=(j-1)*n+i;c=(j-1)*n+(i+1)%n
    faces.append((a,c,c+n,a+n))
 faces.append(tuple(reversed(range(n))))
 start=len(verts)-n
 for k in range(n//2):
  strip=[start+k,start+k+1,start+(n-k-1)%n,start+(n-k)%n]
  faces.append(tuple(dict.fromkeys(strip)))
 guard=mesh('Chin guard',verts,faces,G,.0016)
 # Locate each vent directly across the inclined face.
 for side in [-1,1]:
  for t in (.21,.43,.65):
   a,c=[V(row[2]).lerp(V(row[3]),t)*.001 for row in rows[-2:]]
   a.x*=side;c.x*=side
   along=V((side*.0465,.035,.0415))
   normal=along.cross(c-a).normalized()*side
   filter_slot(guard,a.lerp(c,.20),a.lerp(c,.80),normal,.0048)
 filter_finish(guard)
 return guard

def visor_seal(glass,shell,chin):
 # Find the visible glass boundary in cylindrical coordinates, including
 # the corners where the mandible takes over from the cheek.
 dg=b.context.evaluated_depsgraph_get()
 objects=[o.evaluated_get(dg) for o in (glass,shell,chin)]
 def sample(o,p,d):
  hit,q,_,_=o.ray_cast(p+d*.3-o.location,-d)
  return (q+o.location-p).dot(d) if hit else -1
 def boundary(a):
  lo,hi=0,1.2
  for _ in range(16):
   r=(lo+hi)/2
   phi=1.9*r*cos(a)
   d=V((sin(phi),-cos(phi),0))
   p=V((0,-.05,1.63+.10*r*sin(a)))
   radius=sample(objects[0],p,d)
   # Stay on the lens side of the machined ear socket.
   q=p+d*radius
   if m.hypot(q.y-ear_y,q.z-ear_z)>.0616 and radius>.07 and radius>max(sample(o,p,d) for o in objects[1:]):
    lo=r;point=p+d*radius
   else:hi=r
  return point
 # Resample by arc length so the rolled edge can turn tight corners.
 curve=[boundary(2*pi*i/512) for i in range(512)]
 # The raised mandible hides part of the lower edge from radial
 # sampling. Follow the actual jaw seat vertically at fixed azimuth.
 def jaw_edge(phi):
  d=V((sin(phi),-cos(phi),0))
  low,high=1.54,1.63
  for _ in range(16):
   p=V((0,-.05,(low+high)/2))
   radius=sample(objects[0],p,d)
   if radius>max(sample(o,p,d) for o in objects[1:]):
    high=p.z;point=p+d*radius
   else:low=p.z
  return point
 jaw=[jaw_edge(m.radians(i/4)) for i in range(-260,261)]
 start,end=[min(range(len(curve)),key=lambda i:(curve[i]-p).length) for p in (jaw[0],jaw[-1])]
 curve[start:end+1]=jaw
 curve.append(curve[0])
 lengths=[0]
 for a,c in zip(curve,curve[1:]):lengths.append(lengths[-1]+(c-a).length)
 path=[];k=0
 count=384
 for i in range(count):
  dist=i*lengths[-1]/count
  while lengths[k+1]<=dist:k+=1
  path.append(curve[k].lerp(curve[k+1],(dist-lengths[k])/(lengths[k+1]-lengths[k])))
 for step in range(26):
  path=[p.lerp((path[i-1]+path[(i+1)%count])*.5,
               .5 if step<6 else .5*max(0,min(1,(p.z-1.630)/.012)))
        for i,p in enumerate(path)]
 verts=[];faces=[]
 # Flatten the section against the glass and bury the foot in the frame.
 section=[(-1.45,-.85),(-1.45,.04),(-1.18,.37),(-.65,.52),(.6,.55),(1.25,.40),(1.65,.06),(1.65,-.85)]
 n=len(section);normals=[]
 for i,q in enumerate(path):
  p=V((0,-.05,q.z));d=(q-p).normalized()
  hit,pt,normal,_=objects[0].ray_cast(p+d*.3-glass.location,-d)
  if not hit:raise ValueError('Missing visor seat')
  path[i]=pt+glass.location
  normals.append(normal)
 for i,pt in enumerate(path):
  normal=sum((normals[j%count] for j in range(i-2,i+3)),V()).normalized()
  along=(path[(i+1)%count]-path[i-1]).normalized()
  across=along.cross(normal).normalized()
  # Ease the inner lip onto the glass where the cheek stands proud.
  # Leave the buried edge fixed so it stays seated behind the ceramic.
  cheek=m.exp(-((pt.y+.082)/.009)**2-((pt.z-1.628)/.006)**2)
  # Extend the buried flange into the acute cheek/mandible corner.
  jaw_return=m.exp(-((pt.y+.090)/.005)**2-((pt.z-1.599)/.004)**2)
  # Flare only the frame side at the two Y junctions.
  junction=m.exp(-((pt.y+.071)/.005)**2-((pt.z-1.632)/.004)**2)
  junction+=m.exp(-((pt.y+.062)/.005)**2-((pt.z-1.671)/.004)**2)
  # Sink the lens return under the single continuous ear lip.
  distance=m.hypot(pt.y-ear_y,pt.z-ear_z)
  tuck=max(0,min(1,(.064-distance)/.0023))
  for w,h in section:
   h-=.76*tuck*tuck*(3-2*tuck)
   if w>0:
    w*=1+.62*junction
    w*=1+.64*jaw_return
    h-=max(0,-h)*jaw_return
   if w<0:w*=1+.45*cheek
   verts.append(pt+(across*w+normal*h)*.001)
  for j in range(n):
   a=i*n;c=((i+1)%count)*n;l=(j+1)%n
   faces.append((a+j,a+l,c+l,c+j))
 # Carry the outer lip around the receiver, sharing the forward
 # arc with the visor. The seat falls away under the ear, so sample
 # the cheek and lens separately before joining either loop.
 def receiver_lip(side):
  verts=[];faces=[]
  steps=384
  profile=[(59.25,-2.1),(59.25,.16),(59.85,.50),(60.55,.66),
           (61.45,.63),(62.15,.45),(62.62,.12),(62.75,-.42),(62.75,-2.1)]
  n=len(profile)
  origin=V((0,ear_y,ear_z));axis=V((side,0,0))
  for i in range(steps):
   a=2*pi*i/steps
   radial=V((0,cos(a),sin(a)))
   angle=m.degrees(a)
   # A broad fillet at the brow, a smaller return below the lens.
   flare=2.85*m.exp(-((angle-148)/4.8)**2)+1.3*m.exp(-((angle-186)/4.3)**2)
   for j,(r,h) in enumerate(profile):
    r+=flare*max(0,r-60)/2.75
    seat=origin+radial*(.001*max(60.25,r))
    x=max(sample(o,seat,axis) for o in objects[:2])
    if x<.08:raise ValueError('Missing receiver seat')
    verts.append(origin+radial*(.001*r)+axis*(x+.001*h))
    k=i*n;l=((i+1)%steps)*n;u=(j+1)%n
    quad=(k+j,k+u,l+u,l+j)
    faces.append(quad if side>0 else quad[::-1])
  # Fair the axial surface across the break between glass and shell.
  for _ in range(5):
   heights=[p.x for p in verts]
   for i,p in enumerate(verts):
    p.x=.5*heights[i]+.25*(heights[i-n]+heights[(i+n)%len(verts)])
  return verts,faces
 lips=[receiver_lip(side) for side in (-1,1)]
 seal=mesh('Visor | Perimeter seal',verts,faces,rubber)
 for points,quads in lips:
  form_part(seal,mesh('Receiver seal',points,quads,rubber),'UNION')
visor_seal(visor,helmet,chin_guard())






def carpal_socket():
 bellows('Wrist | Bellows','Wrist.'+side,.817,.864,4)
 loft('Wrist | Ferrule',G,[(z,s*.303,-.094+(z-.831)/3,w,h,-h*.304)
      for z,w,h in [(.861,.035,.039),(.863,.036,.040),(.865,.033,.037),(.875,.032,.037)]],.00045,1,64)

def knuckle_line(y):
 # Height in mm in the knuckle frame, with the fingers pointing down.
 # Tangents to a shallow arch, easing to a straight pinky-side return.
 u=y+141
 t=min(30,u)
 return 719+.06*u+.008*t*(2*u-t)

def knuckle_pin(i):
 y=-165+i*24.5
 return V(P(.303,.001*y,.001*(knuckle_line(y)-9)))

# Swing the entire knuckle arch toward the wrist axis. Anchor the cut
# near the index so the extra length goes mostly to the little finger.
knuckle_frame=(Matrix.Translation((0,-.165,.718)) @
               Matrix.Rotation(m.radians(-18),4,'X') @
               Matrix.Translation((0,.165,-.720)))

def knuckle_lands():
 # Rotate the tangent planes along with their hinges. Heights in mm.
 for y in (-165,-140.5,-116,-111):
  point=knuckle_frame@V((0,.001*y,.001*knuckle_line(y)))
  normal=knuckle_frame.to_3x3()@V((0,.06+.016*(y+141),-1))
  slope=-normal.y/normal.z
  yield slope,1000*(point.z-slope*point.y)

# Paired traction pads on the planar land, clear of the thumb bevel.
# Outlines are in millimetres in the finished wrist frame.
palm_pads=[
 [(-104,794),(-85,794),(-80,789),(-82,746),(-86,727),(-92,722),(-111,721),(-116,726)],
 [(-131,780),(-119,797),(-109,795),(-120,726),(-126,720),(-144,722),(-152,732)]]

thumb_angle=m.radians(30)
thumb_pitch=m.radians(27)
seat_x,seat_y,seat_z=.3005,-.160,.780

def thumb_seat(s):
 return Matrix.Rotation(s*thumb_angle,3,'Z') @ Matrix.Rotation(s*thumb_pitch,3,'Y')

def palm_casting():
 # Plane equations in mm. The middle knuckle projects the farthest.
 # The inclined thumb face runs out into the flat grip above the index fork.
 from mathutils.geometry import points_in_planes
 import bmesh
 normal=thumb_seat(1)@V((-1,0,0))
 seat=V((seat_x,seat_y,seat_z))*1000
 # Keep the back planar. Cut close to the bearing first, then narrow
 # the shoulder more steeply where it meets the wrist spindle.
 def thumb_edge(slope,height):
  y=-175.2-.01*(height-780)
  return (.30,-1,slope,y-.30*309-slope*height)
 planes=[
  (-1,0,0,289.5), (1,0,-.033,-290.695),        # grip and dorsal cover
  (0,1,0,75.4), thumb_edge(-.01,780),          # taper toward the knuckles
  (0,1,-.11,75.4+.11*758),
  (0,.2,1,-786.5),                             # wrist
  thumb_edge(.68,781), thumb_edge(2.5,796.5),
  (*normal,-normal.dot(seat))]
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

def join_cheek(palm,pivot_point,normal,sign):
 start=pivot_point+normal*(sign*.00725)
 depth=.014
 lug=plate('Knuckle | Cheek',G,[start+V((0,y,z)) for y,z in
     [(.006*cos(t*pi/20),.006*sin(t*pi/20)) for t in range(20,41)]+[(.006,depth),(-.006,depth)]],
     normal*(sign*.0026),0)
 form_part(lug,rod('Pin bore',pivot_point-normal*.012,pivot_point+normal*.012,.0029,G,edge=0,N=32))
 lug.data.transform(Matrix.Translation(-lug.location)@knuckle_frame@Matrix.Translation(lug.location))
 lug.data.update()
 form_part(palm,lug,'UNION')

def palm_fork(palm,center,axis,w,thumb):
 # Carry the full width of both ears into the palm. Keep a straight
 # bearing land around the pin before turning the thumb root inward.
 back=V((s,0,0)) if thumb else V((0,0,1))
 across=back.cross(axis)
 rows=[]
 for i in range(1,13):
  a=i*pi/24
  rows.append((-.75*w*cos(a),0,.91*w,(.75*w if thumb else .00665)*sin(a)))
 rows.append((w*.91,0,.91*w,.75*w if thumb else .00665))
 if thumb:
  rows.append((.012,0,.84*w,.69*w))
 else:
  # Each finger has a different pivot height, but all four shoulders
  # meet the same underside and finish just inside the palm.
  rows.append((.012,0,.64*w,.00665))
 verts=[];faces=[]
 for j,(d,offset,width,height) in enumerate(rows):
  for x,y in [(-width,-height),(width,-height),(width,height),(-width,height)]:
   verts.append(center+back*d+axis*(offset+x)+across*y)
  if j:
   for k in range(4):
    p=(j-1)*4+k;q=(j-1)*4+(k+1)%4
    faces.append((p,q,q+4,p+4))
 faces.extend([(3,2,1,0),tuple(range(len(verts)-4,len(verts)))])
 blank=mesh('Knuckle blank',verts,faces,G)
 profile=[(-w,-w),(w,-w),(w,w*.88),(-w,w*.88)]
 slot=plate('Knuckle slot',G,[center-axis*w*.49+across*x+back*y for x,y in profile],axis*w*.98,0)
 form_part(blank,slot)
 form_part(blank,rod('Knuckle bore',center-axis*w,center+axis*w,w*.308,G,edge=0,N=32))
 if thumb:
  # The fork rotates on its own broad, low-profile foot.
  foot=rod('Thumb | Turntable',center+back*.011,center+back*.0135,.0126,T,edge=0,N=48)
  form_part(foot,blank,'UNION')
  bevel=foot.modifiers.new('Eased fork','BEVEL')
  bevel.width=.00034;bevel.segments=3;bevel.angle_limit=.4
  foot.modifiers.new('Fork normals','WEIGHTED_NORMAL')
 else:
  # Pivot on an X pin between two cheeks sunk into the heel of the palm.
  swivel_center=center+back*.012
  axis_x=V((1,0,0))
  crown=rod('Knuckle | Journal',swivel_center-axis_x*.0067,
            swivel_center+axis_x*.0067,.0058,G,edge=0,N=40)
  form_part(blank,crown,'UNION')
  form_part(blank,rod('Knuckle | Cross bore',swivel_center-axis_x*.012,
                      swivel_center+axis_x*.012,.0029,D,edge=0,N=32))
  blank.name='Knuckle | Swivel'
  edge=blank.modifiers.new('Fork radii','BEVEL')
  edge.width=.00028;edge.segments=3;edge.angle_limit=.42
  blank.modifiers.new('Pin lands','WEIGHTED_NORMAL')

def finger_lug(name,center,axis,direction,w,lo,hi,reach,ma):
 # A rounded eye blends into a straight tang. Match the bore to the pin.
 normal=axis.cross(direction)
 outer=.68 if ma==D else .75
 path=[(outer*cos(a*pi/16),outer*sin(a*pi/16)) for a in range(8,25)]
 path.extend([(.29,-outer),(.56,-outer),(reach,-.55),(reach,0),(reach,.55),(.56,outer),(.29,outer)])
 verts=[];faces=[];n=len(path)
 for offset,inner in ((lo,False),(hi,False),(hi,True),(lo,True)):
  for x,y in path:
   radial=direction*x+normal*y
   if inner:radial=radial.normalized()*.323
   verts.append(center+w*(axis*offset+radial))
 for i in range(4*n):
  q=i-i%n+(i+1)%n
  faces.append((i,q,(q+n)%(4*n),(i+n)%(4*n)))
 mesh(name,verts,faces,ma,w*.038)

def finger_axle(name,a,u,w,at_palm):
 # Turn the shaft, shoulders and recessed socket drives as one part.
 seat=.91 if at_palm else .918
 profile=[(.94,.194,D),(1.012,.194,D),(1.012,.365,H),(.96,.438,H),
          (seat,.438,H),(seat,.299,T)]
 rings=[(-d,r,ma) for d,r,ma in profile]+profile[::-1]
 verts=[];faces=[];n=24
 for j,(d,r,ma) in enumerate(rings):
  for k in range(n):
   angle=k*pi/12
   radius=r
   if r==.194:radius*=cos(pi/6)/cos(angle-(k//4+.5)*pi/3)
   verts.append(a+w*(u*d+V((cos(angle),0,-u.y*sin(angle)))*radius))
   if j:
    p=(j-1)*n+k;q=(j-1)*n+(k+1)%n
    faces.append((p,q,q+n,p+n))
 for e in (-1,1):
  start=0 if e<0 else len(verts)-n-1
  hub=len(verts)
  verts.append(a+u*(e*.94*w))
  for k in range(n):
   p=start+k;q=start+(k+1)%n
   faces.append((q,p,hub) if e<0 else (p,q,hub))
 pin=mesh(name+' | Socket axle',verts,faces,H,w*.012)
 for ma in (T,D):pin.data.materials.append(ma)
 for poly in pin.data.polygons:
  i=poly.index//n
  poly.material_index=2 if i==0 or i>=10 else 1 if i==5 else 0

def finger_link(name,a,c,u,w,next_w,first,last):
 # One perimeter carries the ceramic shield, frame and rubber pad.
 # Leave a short narrow land at each end for the mating tang.
 delta=c-a;f=V((delta.x,0,delta.z)).normalized()
 v=f.cross(u);length=delta.dot(f)
 start=.86*w;end=length if last else length-.90*next_w
 sections=[(0,.78),(.18,.96),(.24,1),(.35,1),(.72 if first else .76,.94),(.9,.88),(1,.66)]
 path=[(-.62,-.95),(.62,-.95),(.81,-.78),(.81,-.56),(.94,-.48),
       (.94,.39),(.77,.63),(.77,.78),(.59,.96),(-.59,.96),
       (-.77,.78),(-.77,.63),(-.94,.39),(-.94,-.48),(-.81,-.56),(-.81,-.78)]
 verts=[];faces=[];materials=[];n=len(path)
 for j,(t,scale) in enumerate(sections):
  pos=a+f*(start+t*(end-start))+u*(delta.dot(u)*t)
  for k,(x,y) in enumerate(path):
   verts.append(pos+(u*x+v*y)*w*scale)
   if j:
    p=(j-1)*n+k;q=(j-1)*n+(k+1)%n
    faces.append((p,q,q+n,p+n))
    ma=G
    if k in (0,1,2,14,15):ma=D
    if k in (6,10):ma=T
    # Leave the tapered end bare where it enters the next hinge fork.
    if 7<=k<=9 and (not first or j<=4):
     ma=A if first and j==3 else W if first else E
    materials.append(ma)
 if first:
  # Carry the stripe with the pad and keep the seal inside the hinge width.
  pads=[i for i,ma in enumerate(materials) if ma in (W,A)]
  raise_plating(verts,faces,materials,pads,lambda i,p:v,rolled=True,seal_scale=.11)
 end_ring=(len(sections)-1)*n
 faces.extend([tuple(reversed(range(n))),tuple(range(end_ring,end_ring+n))])
 body=mesh(name+' | Articulated link',verts,faces,G,.00028)
 slots=[G,D,T,W,E,A,rubber]
 for ma in slots[1:]:body.data.materials.append(ma)
 for poly,ma in zip(body.data.polygons,materials):poly.material_index=slots.index(ma)
 if last:
  for t in (.38,.54,.70):
   p=a+f*(start+t*(end-start))+u*(delta.dot(u)*t)-v*w*.95*(1-.06*(t-.35)/.41)
   rod('Grip rib',p-u*w*.55,p+u*w*.55,.00048,T,edge=.00015,N=8)

def dorsal_cover():
 # Sections in the wrist frame, in mm. The first three follow the
 # arched knuckle line. Higher sections narrow into the wrist and
 # keep the three-bar register the same size on both hands.
 rows=[(-165,-85,1.2,1.0),(-166,-84,5,1.9),(-167,-84,8.5,2.9),
       (-169,-80,746,4.7),(-168,-78,768,5.7),(-165,-78,777,5.9),
       (-164,-78,778,5.9),(-153,-78,789,5.3),(-152,-78,790,5.2),(-136,-79,805,3.6)]
 verts=[];faces=[];finishes=[]
 def panel(points,ma):
  faces.append(points if s>0 else points[::-1]);finishes.append(ma)
 n=33
 for j,(left,right,rise,crown) in enumerate(rows):
  for k in range(n):
   u=k/16-1
   y=left+(right-left)*k/32
   notch=(1+cos(k*pi/4))/2
   if j<3:
    z=max(slope*y+h for slope,h in knuckle_lands())+rise+2*notch*(1-j*.5)
   else:
    z=rise+(4 if j==3 else -6)*u
    if j==9:z-=2*abs(u)**6
    # The indicator rails run straight, independent of the side taper.
    if 5<=j<=8:
     y0=-116+.22*(z-783)+2.18*(k-16)
     y+=(y0-y)*min(1,(1-abs(u))/.69)
   recess=j in (6,7) and k in (13,14,16,17,19,20)
   x=290.695+.033*z+crown*(1-.38*u*u)-.85*recess
   verts.append(V(P(x*.001,y*.001,z*.001)))
   if j and k:
    p=(j-1)*n+k-1
    ma=D if j==1 else G if j==2 else W
    if 6<=j<=8 and 13<=k<=21:
     ma=T if j!=7 or k not in (14,17,20) else A if k==14 else D
    panel((p,p+1,p+n+1,p+n),ma)
 last=(len(rows)-1)*n
 edge=list(range(n))+[i*n-1 for i in range(2,len(rows)+1)]
 edge+=list(range(last+n-2,last-1,-1))+list(range(last-n,0,-n))
 border=edge
 for dx,shrink,ma in [(.001,.976,E),(.002,.965,D),(.008,.955,G)]:
  rim=[]
  for i in border:
   p=verts[i]
   rim.append(len(verts))
   verts.append(V((p.x-s*dx,-.122+(p.y+.122)*shrink,.760+(p.z-.760)*shrink)))
  for i in range(len(edge)):
   panel((edge[i],edge[i-1],rim[i-1],rim[i]),D if border[i]<2*n else ma)
  edge=rim
 back=dict(zip(border,edge))
 for i in range(n*len(rows)):
  if i not in back:
   p=verts[i];back[i]=len(verts)
   verts.append(V((p.x-s*.008,-.122+(p.y+.122)*.955,.760+(p.z-.760)*.955)))
  if i>=n and i%n:
   panel((back[i],back[i-n],back[i-n-1],back[i-1]),D)
 # Lift the recessed register with the face, leaving the scalloped
 # knuckle support and the fitted wrist perimeter at their original depth.
 panels=range(2*(n-1),(len(rows)-1)*(n-1))
 raise_plating(verts,faces,finishes,panels,lambda i,p:V((s,0,0)),rolled=True,seal_scale=.20)
 # The modeled rolled edge already supplies the bevel. Keep the
 # register walls crisp without beveling the fine seal a second time.
 part=mesh('Dorsal shell',verts,faces,W)
 part.data.set_sharp_from_angle(angle=.75)
 slots=[W,G,D,T,A,E,rubber]
 for ma in slots[1:]:part.data.materials.append(ma)
 for poly,ma in zip(part.data.polygons,finishes):poly.material_index=slots.index(ma)

for s in [-1,1]:
 side='R' if s<0 else 'L'
 C=collection('03 | Arm.'+side)
 # The anterior/posterior pin lives above the original shoulder gearbox.
 axle=V(P(.149,0,1.467))
 lift=joint('ShoulderLift.'+side,axle,torso)
 lift.rotation_mode='XYZ'
 lift['usage']='Local Y lift, negative on L and positive on R, 0 to 90 degrees'
 arm=joint('Shoulder.'+side,P(.21,0,1.401),lift)
 limb_drive('Shoulder drive',(.21,0,1.401),lift,arm,True)
 J=torso
 # Taper the gearbox pocket below the original ceramic return.
 if s<0:chest.modifiers.new('Freeze surface before machining','TRIANGULATE')
 wall=[(-.048,1.349),(.048,1.349),(.048,1.435),(.046,1.459),(.040,1.486),(-.033,1.486),(-.040,1.459),(-.048,1.435)]
 form_part(chest,plate('Gear pocket',D,[P(.119,y,z) for y,z in wall],(s*.109,0,0),.001))
 if s>0:
  # The pocket boolean can split a nearly collinear edge at the rib mount.
  bm=bmesh.new();bm.from_mesh(chest.data)
  border=[v for v in bm.verts if v.is_boundary]
  if border:
   bmesh.ops.remove_doubles(bm,verts=border,dist=.000012)
   if any(not e.is_manifold for e in bm.edges):raise ValueError('Open shoulder pocket')
   bm.to_mesh(chest.data);chest.data.update()
  bm.free()
 # Machine a single blue steel fork from the clavicle end block.
 # Its back seats against the flat pocket wall on a compressed shim. The lug slot terminates
 # behind the pin with enough clearance for the rotating barrel.
 profile=[(-.0285,-.015),(0,-.014)]+[(.014*cos(k*pi/32),.014*sin(k*pi/32)) for k in range(-15,17)]+[(-.009,.014),(-.0285,.006)]
 frame=plate('Lift | Clavicle fork',G,[axle+V((s*x,-.033,z)) for x,z in profile],(0,.066,0),0)
 slot=[(.124,1.438),(.177,1.438),(.177,1.49),(.124,1.49)]
 form_part(frame,plate('Bearing clearance',G,[P(x,-.024,z) for x,z in slot],(0,.048,0),0))
 form_part(frame,rod('Bore',axle-V((0,.05,0)),axle+V((0,.05,0)),.0072,D,edge=0,N=48))
 edge=frame.modifiers.new('Cast fillets','BEVEL');edge.width=.00085;edge.segments=4
 frame.modifiers.new('Machined flats','WEIGHTED_NORMAL')
 seat=[(-.032,1.453),(.032,1.453),(.032,1.472),(-.032,1.472)]
 plate('Lift | Mount isolator',D,[P(.119,y,z) for y,z in seat],(s*.0015,0,0),.0004)
 for y in (-.015,.015):
  for z in (1.457,1.470):
   c=V(P(.124,y,z))
   ring(c,'Lift | Mount washer',*sorted((0,s*.0008)),.0037,H,.00295)
   rod('Lift | Mount bolt',c,c+V((s*.002,0,0)),.0029,T,N=6,edge=.00022)
 rod('Lift | Cross pin',axle-V((0,.034,0)),axle+V((0,.034,0)),.007,H,edge=.0003,N=48)
 for e in (-1,1):
  ring(axle,'Lift | Race',*sorted((e*.022,e*.024)),.012,H,.0072,True)
  ring(axle,'Lift | Seal',*sorted((e*.033,e*.034)),.0118,D,.0072,True)
  rotary_face('Lift | Cap screw',axle,e,.034,.0108,.004)
 J=lift
 ring(axle,'Lift | Bearing',-.022,.022,.0146,G,.0085,True)
 ring(axle,'Lift | Journal',-.022,.022,.0085,D,.0072,True)
 for e in (-1,1):
  ring(axle,'Lift | Band',*sorted((e*.0185,e*.02)),.0153,T,.01455,True)
  ring(axle,'Lift | Stripe',*sorted((e*.016,e*.018)),.0149,A,.01455,True)
 # Blend the lower bearing into the gearbox along both cylinder surfaces.
 web=[(.135,1.44),(.164,1.44),(.164,1.445),(.160,1.451),(.157,1.457),(.138,1.457)]
 saddle=plate('Lift | Gear saddle',G,[P(x,-.014,z) for x,z in web],(0,.028,0),0)
 for prefix in ['Lift | Bearing','Shoulder drive | Gear case']:
  body=next(o for o in C.objects if o.name.startswith(prefix) and o.parent==lift)
  body.modifiers.clear()
  form_part(saddle,body,'UNION')
 edge=saddle.modifiers.new('Cast radius','BEVEL');edge.width=.00085;edge.segments=4;edge.angle_limit=.42
 saddle.modifiers.new('Casting normals','WEIGHTED_NORMAL')
 # Closing plate on the inboard end of the pitch spindle.
 hub=V(P(.133,0,1.401))
 for label,lo,hi,r,inner,ma in [('Outer seal',.0000,.0015,.039,.017,D),
                              ('End plate',.0015,.004,.037,.017,T),
                              ('Race',.004,.005,.026,.018,H)]:
  ring(hub,'Lift | '+label,*sorted((-s*lo,-s*hi)),r,ma,inner)
 rotary_face('Lift | Spindle lock',hub,-s,0,.0178,.007)
 for k in range(6):
  a=(k+.5)*pi/3
  q=hub+V((0,.031*cos(a),.031*sin(a)))
  rod('Lift | Fastener',q-V((s*.004,0,0)),q-V((s*.0053,0,0)),.0028,H,N=6,edge=.0002)
 J=arm
 cover=loft('Shoulder cap',W,[(1.37,s*.239,.008,.064,.088,.021,-s*.022),(1.442,s*.227,.007,.075,.1,.011,-s*.013),(1.49,s*.212,.004,.052,.063)],.009,N=64)
 # Area weighting exaggerates the transition from the narrow stripe to the skirt.
 cover.modifiers.remove(cover.modifiers['Surface normals'])
 drive_clearance(cover,.269,1.401,.054)
 drive_clearance(cover,None,1.383,.055)
 shoulder_relief(cover,arm.location)
 arm=joint('BicepRoll.'+side,P(.232,0,1.331),arm)
 def arm_finish(j,k):
  if j in (1,2,9):return D
  if k==0 or k>=23 or j in (0,10):return G
  return W
 humerus=fitted_limb('Arm frame | Inlaid bicep',[
  (1.144,.265,.022,.050,.046,.046),(1.148,.265,.022,.050,.046,.046),
  (1.156,.264,.021,.050,.049,.047),(1.161,.263,.019,.050,.052,.047),
  (1.177,.261,.015,.0505,.064,.05),(1.22,.254,.012,.052,.074,.055),
  (1.27,.246,.009,.054,.083,.064),(1.299,.241,.007,.055,.08,.061),
  (1.307,.240,.006,.055,.079,.061),(1.324,.237,.002,.054,.065,.061),
  (1.328,.237,0,.052,.061,.059),(1.331,.237,0,.051,.059,.058)],arm_finish,bicep=True)
 # Keep the entire clevis below the 1.324 m trim, including the
 # uphill edge where the fork meets the curved back of the bicep.
 top=P(.241,0.095,1.308)
 fork('Humeral bracket',top,P(.241,.032,top[2]-.013),.016,humerus,(.008,.004))
 # Both uprights land directly on the flat end of the bicep casting.
 elbow=V(P(.265,.024,1.098))
 axis=V((1,0,0))
 outline=[(.037*cos(i*pi/32),.037*sin(i*pi/32)) for i in range(32,65)]
 outline.extend([(.035,.025),(.032,.046),(-.036,.046),(-.039,.030)])
 yoke=plate('Elbow | Yoke',G,[(elbow.x-.046,elbow.y+y,elbow.z+z)
                             for y,z in outline],(.092,0,0),0)
 throat=plate('Hub clearance',G,[(elbow.x-.030,y,z) for y,z in
              [(-.04,1.04),(.09,1.04),(.09,1.16),(-.04,1.16)]],(.060,0,0),0)
 form_part(yoke,throat)
 form_part(yoke,rod('Axle bore',elbow-axis*.06,elbow+axis*.06,.0133,G,edge=0,N=40))
 edge=yoke.modifiers.new('Cast edge radius','BEVEL');edge.width=.0012;edge.segments=3
 yoke.modifiers.new('Casting normals','WEIGHTED_NORMAL')
 for e in [-1,1]:
  ring(elbow,'Thrust washer',e*.0285-.001,e*.0285+.001,.031,H)
  ring(elbow,'Bearing seal',e*.047-.001,e*.047+.001,.029,D)
  rotary_face('Elbow | Retainer',elbow,e,.048,.024,.008)
 rod('Elbow through pin',elbow-V((.048,0,0)),elbow+V((.048,0,0)),.013,H)

 # The shoulder spindle continues through the bored armor to the service face.
 drive_clearance(cover,.318,1.401,.0345)
 # Collapse tiny slivers where the bores graze the rim, then fix the
 # triangulation of the cut faces before the arm moves into its pose.
 import bmesh
 bm=bmesh.new();bm.from_mesh(cover.data)
 bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000003)
 bmesh.ops.triangulate(bm,faces=[face for face in bm.faces if len(face.verts)>4])
 # Split shading at the machined bore. Its inward normals otherwise
 # pull the smooth crown into a dark fan above the spindle.
 for edge in bm.edges:
  if edge.calc_face_angle(0)>m.radians(37):edge.smooth=False
 # Relax only the paint surface normals along the circumferential
 # rings. Leave the sharp bore, bevels and gasket shading untouched.
 bm.normal_update()
 field={v:v.normal.copy() for v in bm.verts}
 neighbors={}
 for v in bm.verts:
  if not all(f.material_index in (0,3) for f in v.link_faces):continue
  if any(not e.smooth for e in v.link_edges):continue
  if abs(v.normal.z)>.85:continue
  row=[e.other_vert(v) for e in v.link_edges
       if abs((e.other_vert(v).co-v.co).normalized().z)<.5
       and e.other_vert(v).normal.dot(v.normal)>.95]
  if len(row)==2:neighbors[v]=row
 for _ in range(3):
  field.update({v:(2*field[v]+field[a]+field[c]).normalized()
                for v,(a,c) in neighbors.items()})
 bm.verts.index_update()
 normals={v.index:field[v] for v in neighbors}
 bm.to_mesh(cover.data);bm.free();cover.data.update()
 cover.data.normals_split_custom_set([normals.get(loop.vertex_index,(0,0,0)) for loop in cover.data.loops])
 fore=joint('Elbow.'+side,P(.265,.024,1.098),arm)
 elbow=V(P(.265,.024,1.098))
 ulna,local_pin=elbow_casting(elbow)
 # End the rigid core inside the gauntlet, clear of the flexing valleys.
 core=rod('Ulna',P(.265,-.072,.882),P(.265,-.012,1.025),.029,D,.022)
 # The seat lands parallel to the ceramic's top plane. The wiper and
 # polished race have the same pitch as the cast foot above them.
 for label,lo,hi,r0,r1,ma in [('Seat',-.0008,.0034,.039,.037,T),
                              ('Wiper',.0034,.006,.035,.035,D),
                              ('Race',.006,.008625,.0345,.0345,H)]:
  spindle=V((elbow.x,0,1.033375))
  up=roll_frame.col[2]
  bearing=rod('Ulna | '+label,spindle+lo*up,spindle+hi*up,r0,ma,r1,edge=.00032,N=64)
  if label=='Seat':rotating_seat=bearing
 # Track opposing pin anchors independently so the rod slides inside the sleeve.
 fixed=joint('Cylinder pin.'+side,top,arm)
 moving=joint('Rod pin.'+side,local_pin,fore)
 for origin,target in [(fixed,moving),(moving,fixed)]:
  J=joint('Elbow drive.'+side,origin.location,origin)
  if origin==fixed:piston_eye('Humeral bracket',J,target,.016,.026,.014)
  else:piston_eye('Elbow rocker',J,target,.016,.021,.0088,rod_side=True)
  def endpt(d):return origin.location+V((0,0,d))
  if origin==fixed:
   elbow_tubes(J,fixed,moving,T,H,G,D)
  else:rod('Elbow drive shaft',endpt(.020),endpt(.115),.008,H)
 J=fore
 # The gauntlet, launcher and hand share a .303 authoring centerline.
 # Register their roots to the pivot once the hand hierarchy is complete.
 elbow_parts=set(fore.children)
 wrist_shift=elbow.x-s*.303
 gauntlet=loft('Gauntlet',W,[(.867,s*.303,-.082,.041,.046,-.014),(.997,s*.303,-.016,.051,.055,-.011),(1.033375,s*.303,0,.048,.048,-.006)],.006)
 carpal_socket()
 if side=='L':
  # The sled sits on the intact ceramic. Follow the taper with a molded
  # isolator and a machined saddle ending in a flat rail seat.
  shell=gauntlet.evaluated_get(b.context.evaluated_depsgraph_get())
  outline=[(-.088,.896),(-.054,.896),(.015,1.002),(.015,1.012),
           (.003,1.020),(-.026,1.020),(-.037,1.013),(-.093,.910)]
  perimeter=[]
  for (y,z),(ny,nz) in zip(outline,outline[1:]+outline[:1]):
   steps=max(1,m.ceil(m.hypot(ny-y,nz-z)/.005))
   for i in range(steps):
    perimeter.append((y+(ny-y)*i/steps,z+(nz-z)*i/steps))
  def skin(y,z):
   hit,pt,_,_=shell.ray_cast(V((.15,y,z))-shell.location,V((1,0,0)))
   if not hit:raise ValueError(('Saddle beyond ceramic',y,z))
   return pt.x+shell.location.x
  # Ring pairs form one uninterrupted compressed rubber lip around the foot.
  verts=[];faces=[];finishes=[];n=len(perimeter)
  for j,(scale,depth,ma) in enumerate([(1,-.0015,D),(1,.0012,rubber),(.985,.002,rubber),
                                      (.966,.002,G),(.966,None,G),(.93,None,T)]):
   for i,(y,z) in enumerate(perimeter):
    y=-.038+scale*(y+.038);z=.963+scale*(z-.963)
    x=skin(y,z)-depth if depth is not None else (.251 if j==4 else .250)
    verts.append((x,y,z))
    if j:
     u=(j-1)*n+i;v=(j-1)*n+(i+1)%n
     faces.append((u,u+n,v+n,v));finishes.append(ma)
  faces.extend([tuple(range(n)),tuple(reversed(range(5*n,6*n)))])
  saddle=mesh('Winch | Fitted saddle',verts,faces,G)
  saddle.data.materials.append(rubber);saddle.data.materials.append(T)
  for f,ma in zip(saddle.data.polygons,finishes):f.material_index=[G,rubber,T].index(ma)
  saddle.data.set_sharp_from_angle(angle=.55)
  # Project the wrist centerline onto the mounting plane. The drum sits
  # one winding radius off that line so the cable leaves tangentially.
  # Keep the cable, rail, barrel and pivot on one offset from the saddle.
  fixed_parts=set(fore.children)
  rail_shift=.005
  axis=V((0,1,3)).normalized()
  right=V((1,0,0));up=axis.cross(right)
  a=V((.209,-.094,.831))+axis*.035
  length=.089;c=a+axis*length
  # Keep the in-model braid legible and the feed tangent to the drum.
  cable_radius=.0012
  core_radius=.016
  layers,turns,steps=9,9,72
  pitch=.00248
  full_radius=core_radius+cable_radius+.00005+(layers-1)*pitch
  reel=a+axis*.166+up*full_radius
  def station(x,u,v):return a+right*(x-a.x)+axis*u+up*v
  # Narrow the rail to the two collar lands, widening under the hub.
  profile=[(.018,-.014),(.025,-.022),(.088,-.022),(.138,.002)]
  # Round the end of the carrier around the full bearing seat.
  for i in range(29):
   theta=m.radians(-79+198*i/28)
   profile.append((.166+.028*cos(theta),full_radius+.028*sin(theta)))
  profile.extend([(.080,.028),(.028,.026),(.018,.017)])
  plate('Winch | Carrier',G,[station(.245,u,v) for u,v in profile],(-.004,0,0),.0012)
  for u,v in [(.047,.019),(.104,.029)]:
   rod('Rail lock',station(.2415,u,v),station(.240,u,v),.0056,D,edge=.00035)
   socket_bolt('Rail',station(.240,u,v),-right,.68,H)
  def hub(x):return reel+right*(x-reel.x)
  # Fixed bearing boss, machined race and spindle into the rotating drum.
  rod('Winch | Shaft housing',hub(.2415),hub(.238),.024,G,.021,edge=.00045,N=48)
  rod('Winch | Bearing race',hub(.2383),hub(.2365),.020,H,edge=.00025,N=48)
  rod('Winch | Spindle',hub(.244),hub(.233),.016,D,edge=.00025,N=48)
  for x,w,r,ma in [(.235,.003,.039,G),(.232,.00435,.044,H),(.22765,.02565,core_radius,D),
                   (.202,.003,.044,H),(.199,.001,.026,A),(.198,.0015,.014,B)]:
   rod('Winch',hub(x),hub(x-w),r,ma)
  socket_bolt('Winch | Axle',hub(.1965),-right,1.18,H)
  tangent=up
  for u in (.034,length-.031):
   center=a+axis*u
   section=[(.019,-.009),(.03,-.012),(.033,-.012),(.033,.012),(.03,.012),(.019,.009)]
   plate('Barrel | Collar shoe',T,[center+V((x,0,0))+tangent*y-axis*.005 for x,y in section],axis*.010,.00065)
  # Revolve a closed wall section including the bore, lip and cable guide.
  liner=mat('Winch | Blackened steel',(.022,.029,.037),.74,.36)
  def turn(name,profile):
   verts=[];faces=[];mats=[]
   for i,(z,r,ma) in enumerate(profile):
    # Keep both end fittings full size, varying only the straight tube.
    if z>=83:z+=length*1000-120
    for k in range(48):
     t=k*pi/24
     verts.append(a+axis*(z*.001)+(right*cos(t)+up*sin(t))*(r*.001))
     u=i*48+k;v=i*48+(k+1)%48;N=48*len(profile)
     faces.append((u,v,(v+48)%N,(u+48)%N));mats.append(ma)
   part=mesh(name,verts,faces,profile[0][2],.00032)
   slots=list(dict.fromkeys(mats))
   for ma in slots[1:]:part.data.materials.append(ma)
   for f,ma in zip(part.data.polygons,mats):f.material_index=slots.index(ma)
  turn('Winch | Hollow liner',[(0,23,D),(1,24,D),(11,24,D),(12,21,G),
   (14,21,A),(14,23,A),(25,23,A),(25,21,G),(28,21,D),(28,24,D),(40,24,D),(40,21,G),(83,21,D),(83,24,D),(95,24,D),
   (95,21,G),(108,21,H),(108,24,H),(120,24,H),(120,4,G),(101,4,G),
   # Circular bore clears the folded tips (15.19 mm radius).
   (101,16.1,liner),(1.6,16.1,H),(.55,16.95,liner),(0,17.6,D)])
  muzzle=(fore,a+V((wrist_shift+rail_shift,0,0)),axis.copy())
  hook=joint('Grapple | Stowed',a+axis*.031,fore)
  rod('Grapple spindle',a+axis*.012,a+axis*.036,.0058,G,edge=.0005)
  rod('Locking band',a+axis*.017,a+axis*.022,.007,A,edge=.0004)
  rod('Pilot nose',a+axis*.003,a+axis*.014,.0018,H,.0065,edge=.0004,N=8)
  for k in range(3):
   angle=2*pi*k/3
   radial=right*cos(angle)+up*sin(angle);tangent=axis.cross(radial)
   def jaw(z,r):return a+axis*(z*.001)+radial*(r*.001)
   pin=jaw(29,8)
   rod('Fluke root',jaw(29,3),pin,.004,G,edge=.0004)
   plate('Folded fluke',A,[jaw(z,r)-tangent*.0024 for z,r in
     [(32,7),(29,11),(10,15),(5,13),(10,7),(11,11),(26,7)]],tangent*.0048,.00048)
   rod('Fluke axle',pin-tangent*.0039,pin+tangent*.0039,.0021,H,edge=.00025)
  J=fore
  # One continuous black winding peels off tangentially into a hollow guide.
  cable=mat('Winch | Black cable',(.006,.007,.009),.07,.39)
  path=[]
  # Wind inward from the exit, reversing traverse at each flange.
  # Cross to the next layer over 1/12 turn. Keep the crossover at the
  # outer edge of each row to leave a clear lane for the return pass.
  exit_x=(.22765+.202-turns*pitch)/2
  for i in range(layers*turns*steps,-1,-1):
   rev=i/steps
   t=-rev*2*pi
   travel=turns-abs(rev%(2*turns)-turns)
   k=min(layers-1,round(rev/turns))
   mix=max(0,min(1,.5+12*(rev-k*turns))) if k else 1
   depth=k-1+mix*mix*(3-2*mix)
   sink=max(0,1-(layers*turns-rev)*6)
   radius=full_radius-pitch*depth-.003*sink**2
   path.append(hub(exit_x+pitch*travel)-radius*(up*cos(t)+axis*sin(t)))
  wound=sum((q-p).length for p,q in zip(path,path[1:]))
  for i in range(1,33):
   t=i/32;shift=max(0,min(1,(t-.23)/.68))
   path.append(station(exit_x+(.209-exit_x)*shift*shift*(3-2*shift),.166-.057*t,0))
  entry=path[-1]
  exit_pt=c+axis*.009
  bend=[entry,exit_pt,c]
  path.extend([exit_pt,c,a+axis*.034])
  def sweep(name,points,outer,material,inner=None):
   verts=[];faces=[];n=16 if material==cable else 20
   for i,pt in enumerate(points):
    direction=(points[min(i+1,len(points)-1)]-points[max(i-1,0)]).normalized()
    normal=direction.cross(right).normalized()
    lateral=normal.cross(direction)
    for k in range(n):
     angle=2*pi*k/n
     verts.append(pt+outer*(lateral*cos(angle)+normal*sin(angle)))
    if i:
     for k in range(n):
      j=(i-1)*n+k;h=(i-1)*n+(k+1)%n
      faces.append((j,h,h+n,j+n))
   if inner:
    count=len(verts)
    verts.extend([points[i//n]+(v-points[i//n])*(inner/outer) for i,v in enumerate(verts)])
    faces.extend([tuple(j+count for j in reversed(f)) for f in faces])
    for k in range(n):
     h=(k+1)%n;j=count-n
     faces.extend([(h,k,k+count,h+count),(j+k,j+h,j+h+count,j+k+count)])
   else:
    faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
   part=mesh(name,verts,faces,material,.00025 if inner else 0)
   if material==cable:
    part['Cable diameter (mm)']=2000*cable_radius
    part['Wound metres']=wound
    part['Layers']=layers
    part['Turns per layer']=turns
    # Unwrap by arc length so the braid follows the reel and the straight run.
    uv=part.data.uv_layers.new(name='Jacket')
    distance=0
    for i in range(len(points)-1):
     end=distance+(points[i+1]-points[i]).length
     for k in range(n):
      for idx,u,v in zip(part.data.polygons[i*n+k].loop_indices,(k,k+1,k+1,k),(distance,distance,end,end)):
       uv.data[idx].uv=(u/n,v/(2*pi*outer))
     distance=end
    nodes=cable.node_tree.nodes;link=cable.node_tree.links.new
    xy=nodes.new('ShaderNodeSeparateXYZ')
    link(nodes.new('ShaderNodeTexCoord').outputs['UV'],xy.inputs[0])
    def op(kind,x,y=0):
     node=nodes.new('ShaderNodeMath');node.operation=kind
     link(x,node.inputs[0])
     if isinstance(y,(float,int)):node.inputs[1].default_value=y
     else:link(y,node.inputs[1])
     return node.outputs[0]
    u=op('MULTIPLY',xy.outputs[0],8*pi);v=op('MULTIPLY',xy.outputs[1],10*pi)
    def strand(t):
     return op('ABSOLUTE',op('SINE',t))
    weave=op('MULTIPLY',strand(op('ADD',u,v)),strand(op('SUBTRACT',u,v)))
    bump=nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value=cable_radius*.06;bump.inputs['Strength'].default_value=.65
    bs=nodes.get('Principled BSDF')
    link(weave,bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
    link(op('ADD',op('MULTIPLY',weave,.19),.29),bs.inputs['Roughness'])
  sweep('Grapple line',path,cable_radius,cable)
  sweep('Winch | Return tube',bend,.0047,H,.0033)
  sweep('Winch | Feed bell',[entry+axis*.009,entry],.0072,T,.00465)
  sweep('Winch | Feed lip',[entry+axis*.011,entry+axis*.009],.0077,H,.00465)
  sweep('Winch | Breech union',[exit_pt,c],.0078,T,.00465)

  for part in set(fore.children)-fixed_parts:
   part.location.x+=rail_shift

 hand=joint('Wrist.'+side,P(.303,-.094,.831),fore)
 loft('Wrist | Palm spindle',H,[(.803,s*.303,-.106,.011,.026,-.007),
      (.812,s*.303,-.101,.017,.026,-.0079),(.817,s*.303,-.09867,.021,.026,-.0079),
      (.820,s*.303,-.09767,.022,.026,-.0079)],.00055,.95)
 palm=palm_casting()
 dorsal_cover()
 for outline in palm_pads:
  plate('Palm grip',D,[P(.2903,y*.001,z*.001) for y,z in outline],(-s*.004,0,0),.00145)
 # Mirror the socket normal and the entire thumb chain together.
 thumb_frame=thumb_seat(s)
 def base(x):return V(P(seat_x,seat_y,seat_z))+thumb_frame@V((s*(x-.2895),0,0))

 rod('Thumb | Seal',base(.2857),base(.2837),.012,D,edge=.00022,N=48)
 rod('Thumb | Pivot',base(.286),base(.282),.008,H,edge=.00022,N=40)
 swivel=joint('Opposition.'+side,P(.284,-.155,.786),hand)
 swivel.empty_display_size=.009
 # Align the knuckle hinges as one bank. Keep each pin and its links in
 # the same local frame so their original flexion and grip axes survive.
 bank=joint('Knuckles.'+side,P(.303,-.12825,.741),hand)
 def digit(name,points,r,u):
  global J
  parent=swivel if name=='Thumb' else bank
  J=parent
  for j,(a,c) in enumerate(zip(points,points[1:])):
   last=j==len(points)-2
   w=r*(1-.075*j)
   f=V((c.x-a.x,0,c.z-a.z)).normalized()
   if j:
    back=V((points[j-1].x-a.x,0,points[j-1].z-a.z)).normalized()
    for e in (-1,1):
     lo,hi=sorted((e*.49,e*.91))
     finger_lug(name+' | Fork',a,u,back,w,lo,hi,1.33,T)
   elif name=='Thumb':
    palm_fork(palm,a,u,w,True)
   else:
    pivot_point=a+V((0,0,.012))
    normal=V((1,0,0))
    for sign in (-1,1):
     join_cheek(palm,pivot_point,normal,sign)
     socket_bolt('Knuckle',pivot_point+normal*(sign*.00985),normal*sign,.55)
    rod('Knuckle | Pin',pivot_point-normal*.0098,pivot_point+normal*.0098,.0027,H,edge=.00015)
    parent=joint(name+'Spread.'+side,pivot_point,bank)
    palm_fork(palm,a,u,w,False)
   finger_axle(name,a,u,w,j==0)
   parent=joint(name+'.'+str(j+1)+'.'+side,a,parent)
   finger_lug(name+' | Hinge eye',a,u,f,w,-.47,.47,1.30,D)
   finger_link(name,a,c,u,w,w-r*.075,j==0,last)
  J=hand
 for i,name in enumerate(('Index','Middle','Ring','Little')):
  points=[knuckle_pin(i)-V((0,0,.012))]
  for angle,length in zip((9+i*5,43+i*7,76+i*7),(.041,.029,.024)):
   t=m.radians(angle)
   points.append(points[-1]+V(P(-sin(t),0,-cos(t)))*length*(.97,1,.937,.79)[i])
  digit(name,points,(.0108,.011,.0104,.0094)[i],V((0,s,0)))
 digit('Thumb',[V(P(*p)) for p in [(.2705,-.155,.786),(.251,-.155,.763),(.239,-.155,.737),(.24,-.155,.713)]],.0107,V((0,-s,0)))
 # Offset the first hinge to keep a relaxed curl on the inclined seat.
 swivel.location=base(.284)
 swivel.rotation_euler=(thumb_frame@Matrix.Rotation(.135,3,'X')).to_euler()
 b.data.objects['Thumb.1.'+side].rotation_euler.y=-s*m.radians(18)
 bank.matrix_basis=knuckle_frame@bank.matrix_basis
 # Roll the fixed socket into the flat palm land. The last visible
 # ring meets the casting tangentially, clear of the edge chamfer.
 rings=[];walls=[];n=64
 profile=[(.2855,.0127),(.2859,.0131),(.2874,.0131)]
 for k in range(1,9):
  t=k*pi/16
  profile.append((.2874+.0021*sin(t),.0152-.0021*cos(t)))
 profile[-1]=(.28954,.0152)
 profile.append((.292,.013))
 for j,(x,r) in enumerate(profile):
  for i in range(n):
   angle=2*pi*i/n
   rings.append(base(x)+thumb_frame@V((0,r*cos(angle),s*r*sin(angle))))
   if j:
    a=(j-1)*n+i;c=(j-1)*n+(i+1)%n
    walls.append((a,c,c+n,a+n))
 walls.extend([tuple(reversed(range(n))),tuple(range(len(rings)-n,len(rings)))])
 form_part(palm,mesh('Thumb bearing casting',rings,walls,G),'UNION')
 # Merge coincident rim vertices at the flush fork roots before beveling.
 bm=bmesh.new();bm.from_mesh(palm.data)
 bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000005)
 bm.to_mesh(palm.data);bm.free();palm.data.update()
 bevel=palm.modifiers.new('Palm edge breaks','BEVEL')
 bevel.width=.00028;bevel.segments=3
 bm=bmesh.new();bm.from_mesh(palm.data)
 weights=bm.edges.layers.float.new('bevel_weight_edge')
 for edge in bm.edges:
  if edge.is_manifold and edge.calc_face_angle()>.38 and all((v.co+palm.location-base(.2895)).length>.016 for v in edge.verts):
   edge[weights]=1
 bm.to_mesh(palm.data);bm.free()
 bevel.limit_method="WEIGHT"
 palm.modifiers.new('Palm normals','WEIGHTED_NORMAL').weight=12
 # Restore the same rest transforms below the inclined spindle.
 moving_shell=[child for child in fore.children if child not in elbow_parts]+[core,rotating_seat]
 roll=joint('ForearmRoll.'+side,spindle,fore)
 roll.rotation_euler=roll_frame.to_euler()
 neutral=Matrix.Translation(spindle)@roll_frame.to_4x4()
 for child in moving_shell:
  if child not in (core,rotating_seat):child.location.x+=wrist_shift
  child.parent=roll
  child.matrix_parent_inverse=neutral.inverted()
 if s==1:photo_hand=hand
 C=collection('04 | Leg.'+side)
 leg=joint('Hip.'+side,P(.098,0,.965),root)
 spread=limb_drive('Hip drive',(.098,0,.965),root,leg)
 leg=joint('ThighRoll.'+side,P(.112,0,.899),spread)
 # Shared perimeter between the femoral casting, seal and ceramic face.
 # Each station specifies height, shell stand-off and material to the next row.
 # One band immediately outside each rolled seal, then a steel lip.
 # The lower band keeps the leg's orange ID. Start the ceramic flare
 # inside the seal so no sloping backing strip shows above or below it.
 thigh_low,thigh_high=.610,.888
 stations=[(.591,0,G),(.595,0,G),(.598,0,A),(thigh_low,0,W),
           (.630,.009,W),(.666,.015,W),(.722,.02,W),
           (.766,.019,W),(.823,.02,T),(.835,.02,W),(.858,.015,W),
           (.876,.006,W),(thigh_high,0,D),(.895,0,G),(.899,0,G)]
 def femur(z):
  low=z<=.766
  a,c=((.153,-.048,.051,.06),(.127,-.017,.076,.081)) if low else ((.127,-.017,.076,.081),(.099,.001,.064,.067))
  f=(z-.54)/.226 if low else (z-.766)/.179
  return [x+(y-x)*f for x,y in zip(a,c)]
 def contour(z,d,i):
  x,y,w,h=femur(z)
  # Relieve the rear casting above the rocker sweep.
  if i>32:
   h-=.017*max(0,(.722-z)/.127)
   # Ease the rear casting around the swept path of the folded cylinder.
   h-=.018*max(0,1-abs(z-.694)/.113)*max(0,1-((i-48)/13)**2)
  # Narrow the plating towards the knee and bevel its edges into the gasket.
  cut=.31*max(0,(.73-z)/.12)+.13*max(0,(z-.84)/.05)
  angle=(i-16)*pi/32-cut*sin(i*pi/32)
  def power(t):return m.copysign(abs(t)**.72,t)
  shell=V(P(x+(w+d)*power(sin(angle)),y-(h+d)*power(cos(angle)),z))
  # Ease the medial shoulder into the smaller hip race.
  t=max(0,min(1,(z-.766)/.133))
  shell.x+=s*.020*t*t*(3-2*t)*max(0,-sin(angle))**1.5
  scoop=max(0,1-((z-.85)/.060)**2)**2
  shell.x+=s*.010*scoop*min(1,max(0,(.100-s*shell.x)/.045))
  if z>=.622:return shell
  # Square off the base of the thigh over both uprights. Fade the extra
  # width out as the femur inclines inwards toward the hip.
  def seat(t):return m.copysign(abs(t)**.46,t) if abs(t)>1e-8 else 0
  a=(i-16)*pi/32
  foot=V(P(.153+(.060+d)*seat(sin(a)),-.048-(.051+d)*seat(cos(a)),z))
  return foot.lerp(shell,max(0,(z-.595)/.027))
 verts=[];faces=[];materials=[]
 for j,(z,d,face_mat) in enumerate(stations):
  for i in range(64):
   edge=min(i,32-i)
   verts.append(contour(z,d*min(1,max(0,edge)*.68),i))
   if j==len(stations)-1:continue
   q=j*64+i;r=j*64+(i+1)%64
   faces.append((q,r,r+64,q+64))
   border=min(i,31-i)
   ma=face_mat
   if thigh_low<=z<thigh_high:
    if border<=0:ma=G
    elif ma==T and 20<=i<25:ma=A
   materials.append(ma)
 faces.extend([tuple(reversed(range(64))),tuple(range(len(verts)-64,len(verts)))])
 materials.extend([G,G])
 panels=[j*64+i for j,(z,*_) in enumerate(stations) if thigh_low<=z<thigh_high for i in range(1,31)]
 def thigh_offset(i,p):
  x,y,w,h=femur(stations[i//64][0])
  return V((p.x-s*x,p.y-y,0)).normalized()
 raise_plating(verts,faces,materials,panels,thigh_offset,s,rolled=True)
 body=mesh('Femur | Inlaid thigh armor',verts,faces if s>0 else [f[::-1] for f in faces],G)
 body.data.set_sharp_from_angle(angle=.80)
 slots=[G,D,A,W,E,T,rubber]
 for ma in slots[1:]:body.data.materials.append(ma)
 for poly,ma in zip(body.data.polygons,materials):poly.material_index=slots.index(ma)
 knee_pin=P(.161,0.1,.411)
 # Keep the fork below the hip trim with its original 5 mm rake.
 thigh_pin=P(.118,0.094,.867)
 fork('Femur bracket',thigh_pin,P(.118,.035,thigh_pin[2]-.005),.021,body,(.010,.005))
 knee=V(P(.153,-.048,.544))
 # The femur carries a fork on either side of the tibial bearing.
 for e in (-1,1):
  # Fixed fork and floating cheek share the original 18 mm axial stack.
  # Carry the upright around the pin in one piece, inside the slip ring.
  profile=[(.043*cos(k*pi/24),.043*sin(k*pi/24)) for k in range(20,53)]
  profile.extend([(.037,.028),(.038,.041),(.033,.052),
                  (-.033,.052),(-.038,.041),(-.037,.028)])
  vertices=[];quads=[];n=len(profile)
  for x,bore in [(.039,False),(.047,False),(.047,True),(.039,True)]:
   for y,z in profile:
    scale=.0174/m.hypot(y,z) if bore else 1
    vertices.append(knee+V((e*x,y*scale,z*scale)))
  for k in range(4*n):
   q=k-k%n+(k+1)%n
   face=(k,q,(q+n)%(4*n),(k+n)%(4*n))
   quads.append(face if e>0 else face[::-1])
  mesh('Knee upright',vertices,quads,G,.00085)
  ring(knee,'Knee | Thrust washer',e*.048-.001,e*.048+.001,.041,D,.0174)
  ring(knee,'Knee washer',e*.037-.0015,e*.037+.0015,.039,H,.0174)
 # The axle, retainers and drum are rigid children of the shin.
 # The fork and its thrust washers remain on the femur.
 shin=joint('Knee.'+side,knee,leg)
 for e in (-1,1):
  ring(knee,'Knee seal',e*.0585-.0015,e*.0585+.0015,.035,D,.0174)
  rotary_face('Knee | Retainer',knee,e,.060,.030,.010)
 shaft=[]
 for k in range(48):
  a=k*pi/24
  y,z=knee_key(.017*cos(a),.017*sin(a),.017)
  shaft.append(knee+V((-.060,y,z)))
 plate('Knee | Double flat axle',H,shaft,(.120,0,0),.00032)
 # The guard bisects local knee flexion and inherits the thigh pose once.
 cap=joint('Patella.'+side,knee,leg)
 drive=cap.driver_add('rotation_euler',0).driver
 angle=drive.variables.new();angle.name='flexion';angle.type='TRANSFORMS'
 hinge=angle.targets[0];hinge.id=shin;hinge.transform_type='ROT_X'
 hinge.transform_space='LOCAL_SPACE';hinge.rotation_mode='XYZ'
 drive.expression='flexion * 0.5'
 knee_guard(knee)
 J=shin
 # Keep the bearing stack on the flat crown, slightly forward of its
 # center. The cast foot ends at the race, 8 mm above the shin.
 joint_casting('Tibial',knee,'knee')
 for label,lo,hi,r0,r1,ma in [('Seat',.4802,.4845,.0395,.037,T),
                              ('Wiper',.4845,.487,.035,.035,D),
                              ('Race',.487,.489,.0345,.0345,H)]:
  loft('Tibial | '+label,ma,[(h,s*.155,-.041,r,r)
                            for h,r in ((lo,r0),(hi,r1))],.0004,1,48)
 fixed=joint('Thigh pin.'+side,thigh_pin,leg)
 moving=joint('Shin pin.'+side,knee_pin,shin)
 # Keep the fork square on the axle as the piston follows the hip.
 def rocker(label,target,direction):
  pivot=joint(label+'.'+side,knee_pin,shin)
  track=pivot.constraints.new('LOCKED_TRACK')
  track.target=target;track.lock_axis='LOCK_X';track.track_axis=direction
  return pivot
 yoke=rocker('Knee rocker',fixed,'TRACK_Z')
 pin=V(knee_pin)
 hamstring_fork(pin)
 for e in (-1,1):
  ring(pin,'Hamstring | Bush',*sorted((e*.0117,e*.0192)),.0107,D,.0088)
  ring(pin,'Calf | Spacer',*sorted((e*.0103,e*.0117)),.013,H,.0088)
 seat=pin+V((0,0,.038))
 socket=joint('Knee rod seat.'+side,seat,yoke)
 # All five sliding interfaces share the travel between the barrel mouth
 # and the stud shoulder. The measured minimum span is 129 mm near 103?.
 def stage(index):
  # Revolve a hollow sleeve with a turned lip and inset wiper, in mm.
  r=18.5-1.5*index
  bore=r-1.35
  metal=T if index==0 else G
  start=31 if not index else 98+index*2.2-66
  end=98+index*2.2
  if index:
   # Match the waist's 4 mm carbon wipers. Only the last 1.9 mm
   # stands proud, leaving clearance inside each 2.2 mm nesting step.
   profile=[(start,r,G),(end-4,r,D),(end-1.9,r,D),
            (end-1.68,r+.40,D),(end-1.48,r+.50,D),
            (end-.42,r+.50,D),(end-.22,r+.40,D)]
  else:
   # Paired alloy glands at the mouth of the fixed blue barrel.
   profile=[(start,19.5,H),(32,20,H),(38,20,H),(39,r,T),
            (75.5,r,H),(76.25,20,H),(82.75,20,H),(83.5,r,T),
            (90,r,H),(91,20,H),(97,20,H),(end,19.3,H)]
  profile.extend([(end,r-.18,D),(end,r-.85,D),(end-.3,bore,metal),(start,bore,metal)])
  verts=[];faces=[];slots=[]
  n=48
  for j,(z,radius,ma) in enumerate(profile):
   for k in range(n):
    a=k*2*pi/n
    verts.append(fixed.location+V((radius*cos(a),radius*sin(a),z))*.001)
    u=j*n+k;v=j*n+(k+1)%n
    count=len(profile)*n
    faces.append((u,v,(v+n)%count,(u+n)%count));slots.append(ma)
  sleeve=mesh('Hamstring slide '+str(index) if index else 'Hamstring sleeve',verts,faces,metal)
  sleeve.data.set_sharp_from_angle(angle=.45)
  sleeve.data.materials.append(H);sleeve.data.materials.append(D)
  for poly,ma in zip(sleeve.data.polygons,slots):poly.material_index=[metal,H,D].index(ma)
  if index:
   driver=sleeve.driver_add('delta_location',2).driver
   span=driver.variables.new();span.name='span';span.type='LOC_DIFF'
   span.targets[0].id=fixed;span.targets[1].id=socket
   # 98 mm barrel + 19.5 mm shoulder + five 2.2 mm nesting steps.
   driver.expression=f'(span-.1285)*{index}/5'
 for origin,target in [(fixed,socket),(socket,fixed)]:
  J=joint('Knee drive.'+side,origin.location,origin)
  if origin==fixed:piston_eye('Femur bracket',J,target,.021,.033,.018)
  else:
   track=J.constraints.new('DAMPED_TRACK');track.target=target;track.track_axis='TRACK_Z'
  def endpt(d):return origin.location+V((0,0,d))
  if origin==fixed:
   for index in range(5):stage(index)
  else:
   # Turn the ball and tapered stem as one moving piece on the rod axis.
   stud=[(13*sin(k*pi/48),13*cos(k*pi/48),T) for k in range(-23,14)]
   stud.extend([(10.6,8.15,T),(11.2,8.1,T),(12,8.5,T),(15.5,12,T),
                (16,12.25,G),(19,12.25,G),(19.5,11.75,D),(19.5,10.85,D)])
   rod_end('Hamstring | Ball stud',seat,stud)
   rod('Hamstring shaft',endpt(.0195),endpt(.0925),.011,H,edge=.00035,N=48)
 J=shin
 def shin_finish(j,k):
  if j in (1,10):return D
  if k>=24 or j in (0,11):return G
  if k in (0,23):return G
  return W
 tibia=fitted_limb('Calf engine | Inlaid shin',[
  (.174,.194,0,.033,.037,.035),(.182,.193,0,.037,.055,.038),
  (.192,.192,0,.038,.057,.039),(.242,.185,.004,.041,.063,.047),
  (.282,.181,.004,.047,.069,.054),(.33,.176,.002,.055,.081,.065),
  (.366,.172,0,.060,.088,.072),(.378,.171,0,.061,.090,.074),
  (.382,.17,0,.0615,.091,.075),(.405,.168,0,.063,.095,.077),
  (.457,.162,-.018,.056,.086,.065),(.466,.16,-.02,.053,.077,.060),
  (.481,.155,-.038,.043,.052,.043)],shin_finish,vents=True)
 # The shin ends in a rotary collar. Toe-out turns the entire hinge,
 # while foot pitch rotates only the two cheeks around its through pin.
 ankle=V(P(.194,0,.123))
 heel_seat=V(P(.194,0.08,.099))
 local_heel=heel_seat+V((0,0,.055))
 # Both rod ends turn independently about the same transverse pin.
 fork('Calf trunnion',knee_pin,P(.161,.045,.411),.020,tibia)
 yaw=joint('Ankle collar.'+side,ankle,shin)
 yaw.rotation_euler.z=s*.13
 loft('Ankle race',H,[(.170,s*.194,0,.032,.037),(.174,s*.194,0,.032,.032)],.00055,1,56)
 loft('Ankle seal',D,[(z,s*.194,0,.029,.0355) for z in (.166,.170)],.00045,.82,56)
 bank=cross_drive('AnkleBank',ankle,ankle,yaw,True)
 axis=V((1,0,0))
 rod('Ankle through pin',ankle-axis*.044,ankle+axis*.044,.012,H,edge=.0006)
 for e in (-1,1):
  ring(ankle,'Ankle thrust washer',*sorted((e*.0232,e*.026)),.027,H,.0124)
  ring(ankle,'Ankle dust seal',*sorted((e*.041,e*.044)),.026,D,.0124)
  rotary_face('Ankle | Retainer',ankle,e,.044,.023,.009)
 foot=joint('Ankle.'+side,ankle,bank)
 for e in (-1,1):
  # A single bored upright runs from the instep to the pivot on each side.
  profile=[(-.047,-.055),(.037,-.055)]
  profile.extend((.0305*cos(k*pi/24),.0305*sin(k*pi/24)) for k in range(25))
  cheek=plate('Ankle fork',G,[ankle+V((e*.0265,y,z)) for y,z in profile],axis*(e*.01445),0)
  form_part(cheek,rod('Axle bore',ankle-axis*.06,ankle+axis*.06,.0125,G,edge=0,N=40))
  bevel=cheek.modifiers.new('Edge roll','BEVEL');bevel.width=.0015;bevel.segments=3
  cheek.modifiers.new('Forged normals','WEIGHTED_NORMAL')
 # Offset the instep casting above and below for the compression seals.
 def planar_stock(part):
  # Resolve the tapered quads before cutting so both mating surfaces
  # use the same diagonals even where the cut splits a face.
  part.modifiers.new('Socket facets','TRIANGULATE')
  return part
 def instep_stock(gap=0):
  # Carry the flat bearing seat back under both fork heels. Stretch
  # only the rear half of the upper rows, including the seal cutter.
  rows=[(.039-gap,-.053,.058,.115,0),(.065+gap,-.054,.056,.105,.008),
        (.078+gap,-.049,.053,.094,.013)]
  stock=loft('Instep',G,[(z,s*.194,y,w+gap,h+gap) for z,y,w,h,_ in rows],.004,.45)
  for vertex in stock.data.vertices:
   point=stock.location+vertex.co
   _,center,_,radius,extension=min(rows,key=lambda row:abs(row[0]-point.z))
   vertex.co.y+=extension*max(0,point.y-center)/(radius+gap)
  stock.data.update()
  return planar_stock(stock)
 def seat_on_instep(name,mat,rows,edge,p=.67):
  # The seal fills only the volume between the casting and its offset.
  gap=.0024
  part=loft(name,mat,rows,edge,p)
  if name=='Toe cap':
   # Bake once so the seal and tread share the same rolled lower edge.
   planar_stock(part)
   b.context.view_layer.objects.active=part
   for mod in list(part.modifiers):b.ops.object.modifier_apply(modifier=mod.name)
   seal=part.copy();seal.data=part.data.copy();C.objects.link(seal)
   z0,cx,cy,*_=rows[0]
   origin=V((cx,cy,z0))-seal.location
   for v in seal.data.vertices:
    d=v.co-origin
    t=max(0,min(1,(d.z-.0025)/.0016))
    v.co-=V((d.x*.042,d.y*.019,d.z*.02))*(t*t*(3-2*t))
   seal.data.update()
   for face in seal.data.polygons:face.material_index=1
   # Unite the rubber core with the ceramic before cutting the steel
   # seat. This leaves a single skin across the junction.
   part.data.materials.append(H)
   for cutter,operation in ((instep_stock(gap),'DIFFERENCE'),(seal,'UNION'),
                            (instep_stock(),'DIFFERENCE')):
    if operation!='UNION':
     for ma in part.data.materials[1:]:cutter.data.materials.append(ma)
     for face in cutter.data.polygons:face.material_index=3
    form_part(part,cutter,operation)
   for face in part.data.polygons:
    if face.material_index==3:
     face.use_smooth=False
     face.material_index=1 if face.center.z+part.location.z<z0+.0025 else 2
   part.data.materials.pop(index=3)
   bm=bmesh.new();bm.from_mesh(part.data)
   bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000005)
   bm.to_mesh(part.data);bm.free();part.data.update()
   return part
  # Round the entire brace before trimming. Use the same profile for
  # the gasket, keeping both seats flat and the shoulder tangent.
  # Recess the rubber under the orange lip without lifting the tread seat.
  inset=.0012
  seal=loft('Heel brace | Instep seal',rubber,
            [(z,cx,y,w-inset,h-inset) for z,cx,y,w,h in rows],edge,p)
  for shell,operation in ((part,'DIFFERENCE'),(seal,'INTERSECT')):
   shell.modifiers.remove(shell.modifiers['Surface normals'])
   shell.modifiers.new('Heel radius','SUBSURF').levels=1
   # Keep the cut walls out of the curved surface normals. At shallow
   # intersections an angle threshold can miss alternating triangles.
   shell.data.materials.append(H)
   planar_stock(shell)
   for offset,op in [(gap,operation)]+([(0,'DIFFERENCE')] if shell==seal else []):
    cutter=instep_stock(offset)
    cutter.data.materials.append(H)
    for face in cutter.data.polygons:face.material_index=1
    form_part(shell,cutter,op)
   for face in shell.data.polygons:face.use_smooth=face.material_index==0
   shell.data.materials.pop(index=1)
  # Weld slivers where the two seat cuts meet the rounded seal.
  bm=bmesh.new();bm.from_mesh(seal.data)
  bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000005)
  bm.to_mesh(seal.data);bm.free();seal.data.update()
  return part
 # The clevis carries the outside journals. The central drum turns
 # with both toe pads, leaving a radial gap around the fixed instep.
 arch=instep_stock()
 cross=V(P(.194,-.096,.058))
 def cut_front(part,y):
  tool=plate('Trim',G,[cross+V((-.11,d-y0,z)) for y0 in [cross.y] for d,z in
       [(-.30,-.1),(y,-.1),(y,.1),(-.30,.1)]],(.22,0,0),0)
  form_part(part,tool)
 cut_front(arch,-.077)
 def journal(name,x0,x1,direction,reach):
  outline=[(.017*cos(i*pi/32),.017*sin(i*pi/32)) for i in range(16,49)]
  outline.extend([(reach,-.017),(reach,.017)])
  lug=plate(name,G,[cross+V((x0,y*direction,z)) for y,z in outline],axis*(x1-x0),0)
  form_part(lug,rod('Toe bore',cross-axis*.09,cross+axis*.09,.0074,D,edge=0,N=48))
  bevel=lug.modifiers.new('Bearing edge','BEVEL')
  bevel.width=.00085;bevel.segments=3;bevel.angle_limit=.42
  lug.modifiers.new('Bearing faces','WEIGHTED_NORMAL')
  return lug
 for e in (-1,1):
  journal('Toe | Clevis',*sorted((e*.033,e*.050)),1,.027)
  ring(cross,'Toe | Seal',*sorted((e*.031,e*.033)),.015,D,.0073)
  ring(cross,'Toe | Retainer',*sorted((e*.050,e*.052)),.011,T,.0068)
  socket_bolt('Toe axle',cross+axis*(e*.052),axis*e,1.15)
 rod('Toe | Shared axle',cross-axis*.051,cross+axis*.051,.007,H,edge=.00032,N=48)
 # The heel tread stops below a single landing shared by the steel
 # bridge and orange clevis support. Roll its shoulders into the seat.
 hx,hy,hz=heel_seat
 heel_pad=loft('Heel brake',D,[(.009,hx,.046,.047,.047),(.031,hx,.05,.053,.058),
                      (.036,hx,.05,.052,.057)],.004,.54)
 # One opposed pair below the instep and one below the heel brace.
 for k in (-1,1):
  pad_bolts(heel_pad,hx,k,'Heel',(.022,.076),.023)
 loft('Heel | Compression seat',rubber,[(.036,hx,.05,.050,.055),
      (.037,hx,.05,.0505,.0555),(.039,hx,.05,.050,.055)],.0004,.54)
 toes=joint('Forefoot.'+side,cross,foot)
 carrier=journal('Toe | Carrier',-.03085,.03085,-1,.019)
 # Extend the seat cutters below the sole land. Stagger the three
 # boundaries so neither the rubber nor the steel shares a cut face.
 def toe_stock(gap=0):
  floor=.036 if gap else .0388
  back=.012 if gap>0 else .009 if gap<0 else 0
  blank=loft('Toe | Bridge',G,[(z,s*.194,y+(back-gap)*.5,w+gap,h+(gap+back)*.5) for z,y,w,h in
      [(floor,-.1385,.057,.0235),(.056,-.1375,.056,.0225),(.073+gap,-.1355,.052,.0205)]],.002,.45)
  if gap:
   blank.data.materials.append(rubber)
   for poly in blank.data.polygons:poly.material_index=1
  return blank
 toe_stock()
 for k in [-1,1]:
  x=s*.194+k*.034
  sole=loft('Split sole',D,[(.008,x,-.164,.031,.046),
       (.031,x,-.174,.033,.058),(.036,x,-.171,.032,.054)],.002)
  loft('Sole | Compression seat',rubber,[(.036,x,-.17,.030,.052),
       (.037,x,-.17,.0305,.0525),(.039,x,-.17,.030,.052)],.0004)
  pad_bolts(sole,x,k,'Toe',(-.192,-.139),.025)
  cap=loft('Toe cap',W,[(.039,x,-.172,.032,.057),(.061,x,-.170,.032,.054),
                     (.094,x,-.136,.026,.020)],.003,N=64)
  cap.modifiers.remove(cap.modifiers['Surface normals'])
  cap.modifiers.new('Ceramic roll','SUBSURF').levels=1
  seal=cap.copy();seal.data=cap.data.copy();C.objects.link(seal)
  seal.name='Toe | Inset seal'
  for v in seal.data.vertices:
   v.co.x-=.038*(v.co.x+seal.location.x-x)
   v.co.y-=.023*(v.co.y+seal.location.y+.153)
  seal.data.update()
  form_part(cap,toe_stock(.00235))
  form_part(seal,toe_stock(.0029),'INTERSECT')
  form_part(seal,toe_stock(-.0007))

  for part in (cap,seal):
   part.data.set_sharp_from_angle(angle=.62)
   bm=bmesh.new();bm.from_mesh(part.data)
   for e in bm.edges:
    if len({f.material_index for f in e.link_faces})>1:e.smooth=False
   bm.to_mesh(part.data);bm.free()
   part.data.update()
  for poly in seal.data.polygons:poly.material_index=1
 b.context.view_layer.update()
 J=foot
 # Wrap the brace around the rear of the bridge, keeping the flat
 # shoulder under the rocker and the pin centers fixed.
 brace=seat_on_instep('Heel spring',A,[(.039,hx,.071,.044,.033),(.066,hx,.075,.047,.038),
      (hz-.007,hx,hy,.037,.025),(hz,hx,hy,.037,.025)],.003,.46)
 for k in (-1,1):
  rear_fastener(brace,s*(.194+k*.0305))
 # Retain the heel footprint and the original piston travel.
 rocker_radius=.018
 rise=V((0,0,.0024))
 corner=.0036
 footprint=[]
 for j,(dx,dy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
  for k in range(7):
   angle=(j+k/6)*pi/2
   x=dx*(1.61*rocker_radius+.0009-corner)+corner*cos(angle)
   y=dy*(rocker_radius+.0008-corner)+corner*sin(angle)
   footprint.append(heel_seat+V((x,y,0)))
 plate('Heel rocker | Compression seal',rubber,footprint,rise,.0005)
 heel_socket(local_heel)
 # Track between the ball centres, independently of the knee rocker.
 lower_pin=joint('Achilles lower.'+side,local_heel,foot)
 ankle_rocker=rocker('Ankle rocker',lower_pin,'TRACK_Z')
 ring(pin,'Achilles | Bush',-.0103,.0103,.011,D,.0088)
 upper_pin=achilles_upper(pin,ankle_rocker,side)
 J=joint('Achilles drive.'+side,upper_pin.location,upper_pin)
 achilles_barrel(upper_pin.location,lower_pin)
 J=joint('Achilles drive.'+side,local_heel,lower_pin)
 heel_stud(local_heel,upper_pin)
 rod('Achilles shaft',local_heel+V((0,0,.023)),local_heel+V((0,0,.152)),.0095,H)
 arm.parent.rotation_euler.x=s*.095
 # Let the launcher clear the thigh in the relaxed pose.
 fore.rotation_euler.x=-.29 if side=='L' else -.09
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
sc.render.engine='CYCLES';sc.cycles.samples=7;sc.cycles.use_denoising=True
sc.render.resolution_x=1200;sc.render.resolution_y=1680;sc.render.resolution_percentage=100
sc.view_settings.look='AgX - Medium High Contrast'
for o in C.objects:o.hide_set(True)
for a in b.context.screen.areas:
 if a.type=='VIEW_3D':
  sp=a.spaces.active;sp.shading.color_type='MATERIAL';sp.overlay.show_overlays=False;sp.region_3d.view_location=(0,0,.91);sp.region_3d.view_distance=2.9;sp.region_3d.view_rotation=cam.rotation_euler.to_quaternion();sp.region_3d.view_perspective='ORTHO'
sc.render.filepath='//Previews/Kestrel.png'
b.context.preferences.filepaths.save_version=0
# Save pose controls in the main file. The batch camera studies below
# still set their test angles directly on the original mechanical pivots.
from pathlib import Path
import runpy
rig_links=runpy.run_path(str(Path(out)/'rig.py'))['install_rig'](Path(out))
b.context.view_layer.update()
runpy.run_path(str(Path(out)/'polish.py'))
def finish_lumbar(chest):
 # Use rest-space coordinates to keep the molded grain fixed during flexion.
 mesh=chest.data
 mask=mesh.attributes.new('Flexible backing','FLOAT','POINT')
 for v in mesh.vertices:
  z=v.co.z+chest.location.z
  fade=max(0,min(1,(1.228-z)/.018))
  mask.data[v.index].value=fade*fade*(3-2*fade)
 group=b.data.node_groups.new('Reinforced rubber | Fine grain','ShaderNodeTree')
 group.interface.new_socket(name='Rubber',in_out='OUTPUT',socket_type='NodeSocketShader')
 def make(kind,x,y):
  node=group.nodes.new(kind)
  node.location=(x,y)
  return node
 link=group.links.new
 uv=make('ShaderNodeTexCoord',-1150,100)
 scale=make('ShaderNodeVectorMath',-930,100)
 scale.operation='MULTIPLY'
 scale.inputs[1].default_value=(.356,.261,.431)
 link(uv.outputs['Generated'],scale.inputs[0])
 grain=make('ShaderNodeTexNoise',-680,340)
 grain.inputs['Scale'].default_value=1150
 grain.inputs['Detail'].default_value=2
 link(scale.outputs[0],grain.inputs['Vector'])
 # A shallow diagonal cross-grain beneath the stippled outer skin.
 weave=make('ShaderNodeMath',-245,-180)
 weave.operation='MULTIPLY'
 for i,sign in enumerate((-1,1)):
  axis=make('ShaderNodeVectorMath',-680,-100-i*205)
  axis.operation='DOT_PRODUCT'
  axis.inputs[1].default_value=(2900,900,sign*2900)
  link(scale.outputs[0],axis.inputs[0])
  wave=make('ShaderNodeMath',-460,-100-i*205)
  wave.operation='SINE'
  link(axis.outputs['Value'],wave.inputs[0])
  link(wave.outputs[0],weave.inputs[i])
 relief=make('ShaderNodeMath',-40,-80)
 relief.operation='MULTIPLY_ADD'
 relief.inputs[1].default_value=.043
 link(weave.outputs[0],relief.inputs[0])
 link(grain.outputs['Fac'],relief.inputs[2])
 bump=make('ShaderNodeBump',180,-80)
 bump.inputs['Strength'].default_value=.3
 bump.inputs['Distance'].default_value=.00016
 link(relief.outputs[0],bump.inputs['Height'])
 rough=make('ShaderNodeMapRange',-30,290)
 rough.inputs['To Min'].default_value=.49
 rough.inputs['To Max'].default_value=.68
 link(grain.outputs['Fac'],rough.inputs['Value'])
 rubber=make('ShaderNodeBsdfPrincipled',410,270)
 rubber.inputs['Base Color'].default_value=(.014,.018,.023,1)
 rubber.inputs['Metallic'].default_value=0
 rubber.inputs['Specular IOR Level'].default_value=.36
 link(rough.outputs[0],rubber.inputs['Roughness'])
 link(bump.outputs[0],rubber.inputs['Normal'])
 link(rubber.outputs[0],make('NodeGroupOutput',760,270).inputs[0])
 # Keep the original carbon on the upper housing and steel on the rib crests.
 body=mesh.materials[0].copy()
 body.name='Thorax | Reinforced rubber'
 mesh.materials[0]=body
 for mat in (body,):
  tree=mat.node_tree
  out=tree.nodes.get('Material Output')
  old=out.inputs['Surface'].links[0].from_socket
  attr=tree.nodes.new('ShaderNodeAttribute')
  attr.attribute_name=mask.name
  attr.location=(410,480)
  layer=tree.nodes.new('ShaderNodeGroup')
  layer.node_tree=group
  layer.location=(410,-180)
  mix=tree.nodes.new('ShaderNodeMixShader')
  mix.location=(690,200)
  out.location=(925,200)
  tree.links.new(attr.outputs['Fac'],mix.inputs[0])
  tree.links.new(old,mix.inputs[1])
  tree.links.new(layer.outputs[0],mix.inputs[2])
  tree.links.new(mix.outputs[0],out.inputs['Surface'])

finish_lumbar(b.data.objects['Rib cage | Fitted sternum'])

# One continuous flexible backing, with one constant blend per
# rigid abdominal scale. The helmet, shoulders, piston
# anchors and pack stay on the rigid upper assembly.
rig=b.data.objects['Kestrel Rig']
chain=['Hips','Spine','Chest','UpperChest']
for name in chain:rig.data.bones[name].use_deform=True
for piece in [chest]+[o for o in torso.children if o.name.startswith('Abdominal lamella')]:
 world=piece.matrix_world.copy()
 piece.parent=None
 piece.matrix_world=world
 groups=[piece.vertex_groups.new(name=n) for n in chain]
 # Equal dual-quaternion weights move every vertex of a plate as one solid.
 for vtx in piece.data.vertices:
  h=(world@vtx.co).z
  t=max(0,min(3,(h-1.059)/.05 if piece==chest else plate_follow[piece]))
  j=min(2,int(t))
  groups[j].add([vtx.index],1-(t-j),'REPLACE')
  groups[j+1].add([vtx.index],t-j,'REPLACE')
 skin=piece.modifiers.new('Lumbar flexion','ARMATURE')
 skin.object=rig
 skin.use_deform_preserve_volume=True
for sleeve,target in boots:
 anchor=b.data.objects[target]
 hook=sleeve.modifiers.new('Flex with '+target,'HOOK')
 hook.object=anchor
 hook.vertex_group='Moving cuff'
 hook.falloff_type='NONE'
 hook.matrix_inverse=anchor.matrix_world.inverted()@sleeve.matrix_world
def lower_back_ribs(chest):
 # Translate all five rows together. Blend the surrounding rubber
 # down to the waist and stop before the side piston lands.
 def ramp(x):
  t=min(1,max(0,x))
  return t*t*(3-2*t)
 for v in chest.data.vertices:
  x,y,z=chest.matrix_world@v.co
  if y<=0 or not 1.069<z<1.295:continue
  a=ramp((z-1.069)/.059)*ramp((1.295-z)/.028)*ramp((y-.012)/.035)
  v.co.y-=.0011*a
  v.co.z-=.0045*a
 chest.data.update()
lower_back_ribs(chest)

def smooth_rear_collar(chest):
 # Evaluate the two loft tangents independently of rib column spacing.
 import math
 me=chest.data
 normals=[n.vector.copy() for n in me.corner_normals]
 by_vertex={}
 for loop in me.loops:by_vertex.setdefault(loop.vertex_index,[]).append(loop.index)
 for vert in me.vertices:
  x,y,z=chest.matrix_world@vert.co
  if y<.052 or not 1.4439<=z<1.4798:continue
  t=(z-1.444)/.036
  for _ in range(5):
   u=min(.99999,abs(x)/(.180-.069*t))
   t=max(0,min(1,(z-1.444-.008*u**(1/.78))/(.036-.008*u**(1/.78))))
  if u>=.90:continue
  def surface(q):
   return V(((.180-.069*t)*q,(.101-.009*t)*(1-abs(q)**(2/.78))**.39,1.444+.036*t+.008*(1-t)*abs(q)**(1/.78)))
  tangent=surface(u+.001)-surface(u-.001)
  slope=V((-.069*u,-.009*(1-u**(2/.78))**.39,.036-.008*u**(1/.78)))
  n=slope.cross(tangent).normalized()
  if x<0:n.x=-n.x
  weight=min(1,(.90-u)/.14)
  for l in by_vertex.get(vert.index,()):
   if normals[l].dot(n)>.83:normals[l]=normals[l].lerp(n,weight).normalized()
 me.normals_split_custom_set(normals)
 me.update()
smooth_rear_collar(chest)
def smooth_shoulder_seats(chest):
 # Keep the machined wall independent of the shallow shoulder slope.
 me=chest.data
 normals=[n.vector.copy() for n in me.corner_normals]
 for face in me.polygons:
  for i in face.loop_indices:
   x,y,z=chest.matrix_world@me.vertices[me.loops[i].vertex_index].co
   if not (.101<abs(x)<.121 and abs(y)<.046 and 1.470<z<1.47985):continue
   side=1 if x>0 else -1
   if face.normal.z>.84:
    normals[i]=V((side*(.405+14*y*y),4.7*y,1)).normalized()
   elif abs(abs(x)-.119)<.00001 and abs(y)<.041 and side*face.normal.x>.99:
    normals[i]=V((side,0,0))
 me.normals_split_custom_set(normals)
 me.update()
smooth_shoulder_seats(chest)
def align_chest_corners(chest):
 # Match the isolated triangle corner to the other ceramic faces on the crease.
 me=chest.data
 normals=[n.vector.copy() for n in me.corner_normals]
 corners={}
 for f in me.polygons:
  if f.material_index!=2 or f.center.z+chest.location.z<1.457:continue
  for i in f.loop_indices:
   v=me.loops[i].vertex_index
   x,y,z=me.vertices[v].co+chest.location
   if .144<abs(x)<.146 and y<-.07 and 1.454<z<1.455:
    corners.setdefault(v,[]).append(i)
 for indices in corners.values():
  ref=min((normals[i] for i in indices),key=lambda n:sum((n-normals[j]).length for j in indices))
  for i in indices:normals[i]=ref.copy()
 me.normals_split_custom_set(normals)
 me.update()
align_chest_corners(chest)
def soften_lower_flanks(chest):
 # Average the rubber surface by physical distance so the dense seam
 # rows do not outweigh the broader spans below the chest.
 from mathutils.kdtree import KDTree
 from math import exp
 me=chest.data
 normals=[n.vector.copy() for n in me.corner_normals]
 surface=[]
 for f in me.polygons:
  x,y,z=f.center+chest.location
  if f.material_index or abs(x)<.053 or not -.108<y<.05 or not 1.15<z<1.31:continue
  if abs(f.normal.x)<.48 or f.normal.y>.42 or f.normal.z<-.73:continue
  surface.append(f)
 tree=KDTree(len(surface))
 for i,f in enumerate(surface):tree.insert(f.center,i)
 tree.balance()
 def ease(t):
  t=max(0,min(1,t))
  return t*t*(3-2*t)
 cache={}
 for f in me.polygons:
  if f.material_index:continue
  for i in f.loop_indices:
   v=me.loops[i].vertex_index
   p=me.vertices[v].co
   x,y,z=p+chest.location
   w=ease((abs(x)-.068)/.023)*ease((z-1.175)/.032)*ease((1.288-z)/.033)*ease((y+.092)/.035)*ease((.032-y)/.026)
   if not w:continue
   if v not in cache:
    total=V((0,0,0))
    for _,j,d in tree.find_range(p,.032):
     a=surface[j]
     total+=a.normal*(a.area*exp(-.5*(d/.011)**2))
    cache[v]=total.normalized()
   if cache[v].dot(f.normal)>.35:normals[i]=normals[i].lerp(cache[v],w).normalized()
 me.normals_split_custom_set(normals)
 me.update()
soften_lower_flanks(chest)
def fit_backpack():
 # Keep the seal profile and the 2 mm housing recesses intact. Flatten
 # only the high spot under the carrier to leave stock under its centre.
 objects=b.data.objects
 travel=.020
 def relief(y):
  return .88*max(0,y-.092)
 chest=objects['Rib cage | Fitted sternum']
 carrier=objects['Dorsal | Carrier']
 for obj in (chest,carrier):
  for vtx in obj.data.vertices:
   y=(obj.matrix_world@vtx.co).y
   if obj==carrier and y>.116:
    vtx.co.y-=travel
   else:
    vtx.co.y-=relief(y)
  obj.data.update()
 from mathutils.bvhtree import BVHTree
 hull=BVHTree.FromPolygons([v.co for v in chest.data.vertices],[f.vertices[:] for f in chest.data.polygons])
 # Seat the underside against the new surface even across long triangles.
 for vtx in carrier.data.vertices:
  p=carrier.matrix_world@vtx.co
  if p.y>.096:continue
  contact=hull.ray_cast(V((p.x,.2,p.z))-chest.location,V((0,-1,0)))[0]
  if contact is None:raise ValueError('Carrier missed the torso')
  vtx.co.y+=min(0,contact.y+chest.location.y-.0004-p.y)
 # Weld the near-coincident cut at the right radiator pocket.
 import bmesh
 bm=bmesh.new()
 bm.from_mesh(carrier.data)
 corner=[v for v in bm.verts if (carrier.matrix_world@v.co-V((.14201,.11928-travel,1.3425))).length<.00005]
 if len(corner)>1:
  bmesh.ops.remove_doubles(bm,verts=corner,dist=.000004)
  if any(not e.is_manifold for e in bm.edges):raise ValueError('Open carrier')
  bm.to_mesh(carrier.data)
 bm.free()
 carrier.data.update()
 seal=objects['Dorsal | Carrier seal']
 count=len(seal.data.vertices)//len(seal_profile)
 for vtx in seal.data.vertices:
  rise=seal_profile[vtx.index//count][1]
  point=seal.matrix_world@vtx.co
  contact,normal,_,_=hull.ray_cast(V((point.x,.2,point.z))-chest.location,V((0,-1,0)))
  if contact is None:raise ValueError('Seal missed the torso')
  # Retain the lower lip's existing extra clearance during spine flexion.
  blend=min(1,max(0,(point.z-1.203)/.028))
  target=contact.y+chest.location.y+.001*(-5 if rise<0 else rise)
  vtx.co.y+=blend*(target-point.y)+.00025
 seal.data.update()
 for obj in b.context.scene.objects:
  if obj.name.startswith(('Dorsal power spine','Scapular radiator','Coolant ')):
   obj.location.y-=travel
 b.context.view_layer.update()
fit_backpack()

def fair_shoulder_pockets(chest):
 from mathutils import Vector as V
 me=chest.data
 normals=[n.vector.copy() for n in me.corner_normals]
 saved={tuple(f.vertices):[normals[i] for i in f.loop_indices] for f in me.polygons}
 # Continue the vertical pocket walls to the top return. Limit the
 # change to the rubber between the hinge and the armor reveals.
 for v in me.vertices:
  x,y,z=(chest.matrix_world@v.co)*1000
  if abs(x)<118.9 or not 1435<z<1480:continue
  front=y<0
  shift=(8 if front else 2)*min((z-1435)/24,(1480-z)/21)
  r=abs(y)+shift
  fade=min(1,max(0,(r-33)/13),max(0,(64-r)/16))
  if front and 1459<z<1463 and abs(x)>130 and 38<-y<41:
   shift=48+y
   fade=1
  if not front and y>46 and abs(x)>160 and 1450<z<1452:
   shift+=min(1.6,max(0,y+(z-1435)/12-48)*1.45)
  v.co.y+=(-1 if front else 1)*shift*fade*.001
 me.update()
 import bmesh
 bm=bmesh.new()
 bm.from_mesh(me)
 bm.normal_update()
 # Merge the redundant split at the former wall bend.
 edges=[]
 for e in bm.edges:
  p,q=[(chest.matrix_world@v.co)*1000 for v in e.verts]
  if abs(p.x-q.x)>45 and all(abs(v.z-1435)<.01 and abs(abs(v.y)-48)<.01 for v in (p,q)):
   edges.append(e)
 if len(edges)!=4:raise ValueError('Unexpected shoulder pocket layout')
 bmesh.ops.dissolve_edges(bm,edges=edges,use_verts=False)
 bm.normal_update()
 caps=[f for f in bm.faces if len(f.verts)>4 and f.normal.z>.75 and (chest.matrix_world@f.calc_center_median()).z>1.45 and any(abs(abs((chest.matrix_world@v.co).y)-.048)<.00001 for v in f.verts)]
 bmesh.ops.triangulate(bm,faces=caps,ngon_method='BEAUTY')
 bm.to_mesh(me);bm.free()
 me.update()
 normals=[n.vector.copy() for n in me.corner_normals]
 for f in me.polygons:
  original=saved.get(tuple(f.vertices))
  if original:
   for i,n in zip(f.loop_indices,original):normals[i]=n
 pts=[(chest.matrix_world@v.co)*1000 for v in me.vertices]
 for f in me.polygons:
  x,y,z=(chest.matrix_world@f.center)*1000
  if f.material_index or abs(x)<115 or z<1270 or z>1476 or abs(y)>95:continue
  n=f.normal
  wall=abs(x)<120.01 and abs(y)<48.01 and z>=1348.9
  wall|=abs(y)<=48.01 and 1348.99<=z<1459 and (abs(n.y)>.87 or n.z>.95)
  if wall or (abs(y)<48.01 and z>=1459 and abs(n.y)>.8):
   for i in f.loop_indices:normals[i]=n.copy()
   continue
  if n.x*x<.45*abs(x) or n.z>.75:continue
  for i in f.loop_indices:
   a,h,l=pts[me.loops[i].vertex_index]
   if abs(a)<125 or abs(h)>89 or l<1309 or l>1452:continue
   side=1 if a>0 else -1
   if z<1404:
    slope=-.36 if l>1311 else -.43
   else:slope=.19
   q=V((side,(1 if h>0 else -1)*(.008 if h>0 else .006)*abs(h),slope)).normalized()
   weight=min(1,max(0,(89-abs(h))/24))
   if normals[i].dot(n)<.80:weight=1
   normals[i]=normals[i].lerp(q,weight).normalized()
 me.normals_split_custom_set(normals)
 me.update()
fair_shoulder_pockets(chest)
def round_socket(chest):
 from mathutils import Vector as V
 me=chest.data
 normals=[n.vector.copy() for n in me.corner_normals]
 coords=[chest.matrix_world@v.co*1000 for v in me.vertices]
 # Expand the existing 1 mm pocket fillets in world millimetres.
 # Keep the exterior normals at the rim and tighten the radius near the hinge.
 inner={}
 lip=set()
 for i,p in enumerate(coords):
  x,y,z=abs(p.x),abs(p.y),p.z
  if x<118.99 or y>48.01 or not 1348.99<=z<=1459.01:continue
  dx,dy,dz=x-119,48-y,z-1349
  if sum(t<1.01 for t in (dx,dy,dz))<2:continue
  if x>126 and not (156<x<160 and dz<1.01):continue
  if x<126 and dx>1.01:continue
  sx=1 if p.x>0 else -1
  sy=1 if p.y>0 else -1
  if x>156:lip.add(i)
  radius=4.5 if z<1436 else 3
  u,v,w=[max(0,1-a) for a in (dx,dy,dz)]
  n=V((sx*u,-sy*v,w)).normalized()
  shift=V((sx*dx if dx<1.01 else 0,-sy*dy if dy<1.01 else 0,dz if dz<1.01 else 0))*(radius-1)
  if i in lip:
   shift.x=sx*(.36*shift.z-.21*sy*shift.y)
  me.vertices[i].co+=shift*.001
  inner[i]=n
 if len(inner)!=94 or len(lip)!=16:raise ValueError('Unexpected shoulder fillet topology')
 me.update()
 for f in me.polygons:
  for j in f.loop_indices:
   i=me.loops[j].vertex_index
   if i in inner and (i not in lip or abs(f.normal.x)<.5):
    f.use_smooth=True
    normals[j]=inner[i]
 me.normals_split_custom_set(normals)
 me.update()
round_socket(chest)
def smooth_rear_shoulders(chest):
 from mathutils import Vector as V
 me=chest.data
 ns=[n.vector.copy() for n in me.corner_normals]
 points=[chest.matrix_world@v.co*1000 for v in me.vertices]
 # Follow the three bevel segments from the sloping crown to the side.
 down={}
 for e in me.edges:
  a,b=e.vertices
  if points[a].z<points[b].z:a,b=b,a
  d=points[a]-points[b]
  if .10<d.z<.32 and .04<abs(d.x)<.3 and abs(d.y)<.1:down[a]=b
 strip={}
 for i,p in enumerate(points):
  if not (113<abs(p.x)<171 and 48.1<p.y<88 and 1448<p.z<1452):continue
  chain=[i]
  for _ in range(3):
   if chain[-1] in down:chain.append(down[chain[-1]])
  if len(chain)==4:strip.update({k:j/3 for j,k in enumerate(chain)})
 def profile(y,rows):
  for (a,u),(b,v) in zip(rows,rows[1:]):
   if y<=b:return V(u).lerp(V(v),max(0,(y-a)/(b-a))).normalized()
  return V(rows[-1][1]).normalized()
 for f in me.polygons:
  for j in f.loop_indices:
   i=me.loops[j].vertex_index
   x,y,z=points[i]
   if abs(x)<92 or y<39 or z<1447 or y>88 or f.normal.z<.03:continue
   if abs(y-48)<.01 and 1450.95<z<1452 and abs(x)>169:
    t=0 if z>1451.55 else 1/3 if z>1451.35 else 2/3 if z>1451.1 else 1
   elif i in strip:t=strip[i]
   elif z>1452 and f.normal.z>.65 and z<1479.99:t=0
   else:continue
   # The crown flattens towards the neck. Match the rolled edge to both surfaces.
   outer=profile(y,[(48,(.37,.26,.89)),(58,(.35,.4,.85)),(71,(.34,.54,.77)),(82,(.29,.71,.64)),(88,(.25,.81,.53))])
   neck=profile(y,[(40,(.4,.13,.91)),(51,(.4,.23,.89)),(60,(.4,.33,.85)),(74,(.37,.53,.76))])
   top=outer.lerp(neck,min(1,max(0,(z-1452)/28)))
   side=profile(y,[(48,(.92,.35,.17)),(57,(.86,.48,.18)),(71,(.68,.71,.2)),(82,(.43,.87,.23)),(88,(.29,.94,.17))])
   q=top.lerp(side,t).normalized()
   if x<0:q.x=-q.x
   ns[j]=q
 me.normals_split_custom_set(ns)
 me.update()
smooth_rear_shoulders(chest)
def roll_shoulder_rims(o):
 import bmesh
 from mathutils import Vector as V
 me=o.data
 bm=bmesh.new()
 bm.from_mesh(me)
 bm.normal_update()
 def pos(v):return (o.matrix_world@v.co)*1000
 def rim(v):
  x,y,z=pos(v)
  return abs(x)>150 and 1348.99<=z<=1459.01 and abs(y)<48.01 and (abs(y)>47.99 or z<1349.01 or (abs(y)>43.4 and z<1353.6))
 edges=[e for e in bm.edges if all(rim(v) for v in e.verts) and e.calc_face_angle(0)>.45]
 walls={f for e in edges for f in e.link_faces if abs(f.normal.x)<.01}
 if len(walls)!=18:raise ValueError('Unexpected socket wall layout')
 # Preserve custom shading on both sides of the new strip.
 old=[n.vector.copy() for n in me.corner_normals]
 saved={f:{v:old[j] for v,j in zip(f.verts,me.polygons[f.index].loop_indices)} for f in bm.faces}
 rows={}
 normals={}
 # (depth, rise) in mm. Ease the roundover back into the flat recess.
 profile=[(0,0),(-.12,.55),(-.08,1.05),(.12,1.53),(.49,1.92),(.98,2.16),(1.55,2.24),(2.4,2.2),(4.5,1.78),(8,.77),(10.5,.2),(13,0)]
 for v in sorted({v for e in edges for v in e.verts},key=lambda v:v.index):
  x,y,z=pos(v)
  sx=1 if x>0 else -1
  inward=V((-sx,0,0))
  wall=V((0,-max(0,abs(y)-43.5)*(1 if y>0 else -1),max(0,1353.5-z))).normalized()
  end=sum(e in edges for e in v.link_edges)==1
  scale=0 if end else min(1,(1455.3-z)/12)
  rows[v]=[v]
  if end:
   rows[v]=[v]*len(profile)
   continue
  outside=next(saved[f][v] for f in v.link_faces if f not in walls and f in saved and any(e in edges for e in f.edges))
  for k,(depth,rise) in enumerate(profile[1:],1):
   w=bm.verts.new(v.co+(depth*inward+rise*wall)*(.001*scale),v)
   rows[v].append(w)
   a,h=profile[k-1]
   c,g=profile[min(k+1,len(profile)-1)]
   normals[w]=(wall*(c-a)+(outside-wall*outside.dot(wall))*(g-h)).normalized() if k<len(profile)-1 else wall
  normals[v]=outside
 strips=[]
 for e in edges:
  loop=next(l for l in e.link_loops if l.face in walls)
  p,q=loop.vert,loop.link_loop_next.vert
  for k in range(len(profile)-1):
   strips.append(list(dict.fromkeys([rows[p][k],rows[q][k],rows[q][k+1],rows[p][k+1]])))
 for f in sorted(walls,key=lambda f:f.index):
  ns={rows[v][-1] if v in rows else v:n for v,n in saved.pop(f).items()}
  face=bm.faces.new(list(ns))
  face.smooth=True
  saved[face]=ns
 for vs in strips:
  face=bm.faces.new(vs)
  face.smooth=True
  face.normal_update()
  saved[face]={v:normals.get(v,face.normal.copy()) for v in vs}
 bmesh.ops.delete(bm,geom=list(walls),context='FACES')
 bm.normal_update()
 if any(not e.is_manifold for e in bm.edges):raise ValueError('Open rim')
 ns=[saved[f][v] for f in bm.faces for v in f.verts]
 bm.to_mesh(me)
 bm.free()
 me.update()
 me.normals_split_custom_set(ns)
 me.update()
rim_start=len(chest.data.vertices)
roll_shoulder_rims(chest)
def fair_socket_returns(o):
 from mathutils import Vector as V
 me=o.data
 ns=[n.vector.copy() for n in me.corner_normals]
 pts=[(o.matrix_world@v.co)*1000 for v in me.vertices]
 # Project each bottom corner onto the neighboring panel. Carry the
 # correction across its entire rolled section to preserve the radius.
 links={}
 for e in me.edges:
  a,b=e.vertices
  links.setdefault(a,[]).append(b)
  links.setdefault(b,[]).append(a)
 count=0
 for f in me.polygons:
  if len(f.vertices) not in (8,9):continue
  panel=[pts[i] for i in f.vertices if abs(pts[i].x)>140 and (1309<pts[i].z<1312 or 1375<pts[i].z<1376)]
  if len(panel)!=3:continue
  a,b,c=panel
  n=(b-a).cross(c-a).normalized()
  for i in f.vertices:
   p=pts[i]
   if not (156<abs(p.x)<160 and 43.4<abs(p.y)<48.01 and 1348.99<p.z<1353.51):continue
   first,=[j for j in links[i] if abs((pts[j]-p).length-.563)<.005]
   assert abs((pts[first+10]-p).length-13)<.01
   shift=(a-p).dot(n)/n.x
   for k in [i,*range(first,first+11)]:me.vertices[k].co.x+=shift*.001
   count+=1
 if count!=16:raise ValueError('Unexpected lower shoulder topology')
 # Keep the tangent at the back wall inside the three millimetre arc.
 for v,p in zip(me.vertices,pts):
  if abs(abs(p.x)-119)<.01 and -47<p.y<-46.9 and 1458.6<p.z<1459:
   v.co.y+=(-45-p.y)*.001
   p.y=-45
 me.update()
 for f in me.polygons:
  x,y,z=(o.matrix_world@f.center)*1000
  if not (118.9<abs(x)<151 and 35<abs(y)<48.1 and 1435<z<1474 and abs(f.normal.y)>.1):continue
  upper=z>1459
  for j in f.loop_indices:
   p=pts[me.loops[j].vertex_index]
   if p.z<1458.6:continue
   r=1 if p.z>1470 else 3
   u=max(0,min(1,1-(abs(p.x)-119)/r))
   slope=(.73 if y<0 else .32) if upper else 0
   side=V((0,1 if y<0 else -1,-slope)).normalized()
   ns[j]=side*((1-u*u)**.5)+V((u if x>0 else -u,0,0))
 me.normals_split_custom_set(ns)
 me.update()
fair_socket_returns(chest)
def blend_shoulder_fold(o):
 from mathutils import Vector as V
 me=o.data
 pts=[(o.matrix_world@v.co)*1000 for v in me.vertices]
 ns=[n.vector.copy() for n in me.corner_normals]
 loops={}
 for j,l in enumerate(me.loops):loops.setdefault(l.vertex_index,[]).append(j)
 links={}
 for a,b in (e.vertices for e in me.edges):
  links.setdefault(a,[]).append(b)
  links.setdefault(b,[]).append(a)
 # Group the short bevel runs crossing the torso fold by lateral position.
 for sx in (-1,1):
  ids=sorted((i for i,(x,y,z) in enumerate(pts) if sx*x>150 and (abs(y)>49 or sx*x>175) and 1399<z<1405 and 47.99<=abs(y)<88),key=lambda i:pts[i].y)
  runs=[]
  for i in ids:
   if not runs or pts[i].y-pts[runs[-1][0]].y>.15:runs.append([])
   runs[-1].append(i)
  for run in runs:
   run.sort(key=lambda i:pts[i].z)
   low,high=run[0],run[-1]
   y=pts[low].y
   at_rim=abs(abs(y)-48)<.01
   assert len(run)==(7 if at_rim else 4)
   lo=min((ns[j] for j in loops[low]),key=lambda n:n.z)
   hi=max((ns[j] for j in loops[high]),key=lambda n:n.z)
   # Broaden the fold near the opening, fading out before the armor.
   width=2.0*min(1,max(0,(76-abs(y))/16))
   for i in run:
    t=(pts[i].z-pts[low].z)/(pts[high].z-pts[low].z)
    n=lo.lerp(hi,t).normalized()
    delta=V((sx*(-.18+.36*t-.275*t*t),0,t-.5))*width*.001
    me.vertices[i].co+=delta
    for j in loops[i]:ns[j]=n
    if not at_rim:continue
    # Continue the same fold through the rolled section, with a
    # common tangent at the shared edge and a flat inner wall.
    first,=[k for k in links[i] if abs((pts[k]-pts[i]).length-.563)<.005]
    wall=V((0,1 if y<0 else -1,0))
    for k in range(first,first+11):
     me.vertices[k].co+=delta
     old=ns[loops[k][0]]
     q=(wall*old.y*wall.y+V((n.x,0,n.z)).normalized()*max(0,1-old.y**2)**.5).normalized()
     for j in loops[k]:ns[j]=q
 me.update()
 me.normals_split_custom_set(ns)
 me.update()
blend_shoulder_fold(chest)
def soften_inner_walls(o,start):
 import bmesh
 from mathutils import Vector as V
 me=o.data
 bm=bmesh.new()
 bm.from_mesh(me)
 bm.normal_update()
 def point(v):return o.matrix_world@v.co*1000
 def seam(v):
  x,y,z=point(v)
  return 118.99<=abs(x)<153 and 44.9<abs(y)<48.01 and 1458.6<z<1459.1
 edges=[e for e in bm.edges if all(seam(v) for v in e.verts)]
 assert len(edges)==16
 old=[n.vector.copy() for n in me.corner_normals]
 # Beyond the crown of the rim, blend into the planar wall without
 # carrying the torso crease across the recessed side of the rubber.
 loops={}
 for j,l in enumerate(me.loops):loops.setdefault(l.vertex_index,[]).append(j)
 bm.verts.ensure_lookup_table()
 assert (len(me.vertices)-start)%11==0
 for first in range(start,len(me.vertices),11):
  x,y,z=point(bm.verts[first])
  if abs(abs(y)-47.45)>.01 and not (47.44<abs(y)<48 and z>1443):continue
  wall=V((0,-1 if y>0 else 1,0))
  for k in range(4,11):
   for j in loops[first+k]:
    old[j]=old[j].lerp(wall,.32 if k==4 else 1).normalized()
 saved={f:{v:old[j] for v,j in zip(f.verts,me.polygons[f.index].loop_indices)} for f in bm.faces}
 # Sweep a quadratic fillet across each return, fading it out at the rim.
 remove=[]
 back={}
 for sx in (-1,1):
  for sy in (-1,1):
   chain=sorted({v for e in edges for v in e.verts if point(v).x*sx>0 and point(v).y*sy>0},key=lambda v:abs(point(v).x))
   assert len(chain)==5
   tip=chain[-1]
   rows={}
   shade={}
   for v in chain[:-1]:
    p=point(v)
    bottom,=[e.other_vert(v) for e in v.link_edges if abs(point(e.other_vert(v)).z-1435)<.3]
    top,=[e.other_vert(v) for e in v.link_edges if point(e.other_vert(v)).z>1472]
    a=v.co.lerp(bottom.co,3.2/24)
    b=v.co.lerp(top.co,3.2/14.5)
    u=max(0,min(1,1-(abs(p.x)-119)/3))
    low=V((sx*u,-sy*(1-u*u)**.5,0))
    high=V((0,-sy,-(.73 if sy<0 else .32))).normalized()*(1-u*u)**.5+V((sx*u,0,0))
    rows[v]=[]
    for k in range(7):
     t=k/6
     w=bm.verts.new(a*(1-t)**2+v.co*(2*t*(1-t))+b*t*t,v)
     rows[v].append(w)
     shade[w]=low.lerp(high,t).normalized()
   rows[tip]=[tip]*7
   shade[tip]=V((0,-sy,0))
   def add(verts,norms):
    face=bm.faces.new(list(dict.fromkeys(verts)))
    face.smooth=True
    saved[face]=norms
   for v,w in zip(chain,chain[1:]):
    edge=bm.edges.get((v,w))
    for f in list(edge.link_faces):
     upper=point(max(f.verts,key=lambda a:point(a).z)).z>1460
     idx=-1 if upper else 0
     vs=[rows[a][idx] if a in rows else a for a in f.verts]
     add(vs,{q:shade[q] if q in shade else saved[f][a] for q,a in zip(vs,f.verts)})
     remove.append(f)
     if not upper:
      order=list(f.verts)
      reverse=order[(order.index(v)+1)%len(order)]==w
    for k in range(6):
     vs=[rows[v][k],rows[w][k],rows[w][k+1],rows[v][k+1]]
     add(vs[::-1] if reverse else vs,shade)
   # The inner end of each return meets the common flat back wall.
   for f in chain[0].link_faces:
    if f not in remove:
     back.setdefault(f,{})[chain[0]]=rows[chain[0]]
 for f,ends in back.items():
  vs=[]
  ns={}
  for loop in f.loops:
   v=loop.vert
   if v in ends:
    value=ends[v]
    seq=value if point(loop.link_loop_next.vert).z>1460 else value[::-1]
    vs.extend(seq)
    for q in seq:ns[q]=V((1 if point(q).x>0 else -1,0,0))
   else:
    vs.append(v)
    ns[v]=saved[f][v]
  add(vs,ns)
  remove.append(f)
 bmesh.ops.delete(bm,geom=remove,context='FACES')
 bm.normal_update()
 assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
 ns=[saved[f][v] for f in bm.faces for v in f.verts]
 bm.to_mesh(me)
 bm.free()
 me.update()
 me.normals_split_custom_set(ns)
 me.update()
soften_inner_walls(chest,rim_start)
def blend_sternum_sides(o):
 from mathutils import Vector as V
 me=o.data
 pts=[o.matrix_world@v.co*1000 for v in me.vertices]
 ns=[n.vector.copy() for n in me.corner_normals]
 # Trace the exposed rubber panel across the long triangles from
 # the chest reveal to the socket, excluding the seal's bevels.
 border=set()
 for e in me.edges:
  i,j=sorted(e.vertices,key=lambda k:pts[k].y)
  a,h=pts[i],pts[j]
  if (-88<a.y<-77 and -56<h.y<-48 and 1374<a.z<1401.6 and
      1375<h.z<1402 and abs(a.x)>155 and abs(h.x)>165):
   border.add(i)
   border.add(j)
 for j,l in enumerate(me.loops):
  if l.vertex_index not in border:continue
  x,y,z=pts[l.vertex_index]
  field=V((1 if x>0 else -1,.005*y-.048,-.36)).normalized()
  if ns[j].dot(field)>.965:ns[j]=field
 me.normals_split_custom_set(ns)
 me.update()
blend_sternum_sides(chest)
runpy.run_path(str(Path(out)/'finishes.py'))
runpy.run_path(str(Path(out)/'Studies'/'RibSealStudy'/'seals.py'))
runpy.run_path(str(Path(out)/'Studies'/'ThenarStudy'/'build.py'))
runpy.run_path(str(Path(out)/'Studies'/'FingerRollStudy'/'build.py'))
runpy.run_path(str(Path(out)/'Studies'/'HipPlateStudy'/'Open'/'build.py'))
b.ops.wm.save_as_mainfile(filepath=out+'/Kestrel.blend',compress=True)
b.ops.object.mode_set(mode='OBJECT')
for link in rig_links:link.mute=True
b.context.view_layer.update()
focus=photo_hand.matrix_world@V((-.014,-.04,-.086))
face=head.matrix_world
knuckles=photo_hand.matrix_world@V((0,-.044,-.099))
carpus=photo_hand.matrix_world.translation
chin=face@V((.048,-.092,.014))
dome=face@V((0,-.004,.195))
nape=face@V((0,.115,.100))
jaw=face@V((.099,-.053,.049))
brow=face@V((-.035,-.157,.139))
mount,lip,bore=muzzle
lip=mount.matrix_world@(lip-mount.location)
bore=mount.matrix_world.to_3x3()@bore
fill=b.data.lights.new('Bore inspection','AREA');fill.size=.23
aim(obj('Bore inspection',fill,lip-bore*.32+V((-.08,0,0)),None),lip)
pivot_view=photo_hand.parent.matrix_world.translation
seal_view=mount.matrix_world@(V((.251,-.083,.866))-mount.location)
rail=mount.matrix_world@(V((.23,-.062,.926))-mount.location)
drum=mount.matrix_world@(reel+V((wrist_shift+rail_shift,0,0))-mount.location)
feed=mount.matrix_world@(V((.193,-.049,.976))-mount.location)
elbow_mount=photo_hand.parent
wrist_view=elbow_mount.matrix_world@(V((.316,-.064,.945))-elbow_mount.location)
rocker_view=photo_hand.parent.matrix_world@V((0,.063,.018))
right_view=b.data.objects['Elbow.R'].matrix_world@V((-.052,-.071,-.154))
temple=face@V((.097,-.057,.145))
hem=mount.matrix_world@V((.032,-.102,-.219))
seat_view=mount.matrix_world@V((0,-.024,-.064625))
hand_axis=mount.matrix_world@V((0,-.13,-.246))
for name,pos,target,width in [('KneeWear',(.04,-2,.635),(0,-.11,.533),.478),('KneeBridge',(-.88,.22,.64),(-.203,-.103,.547),.116),('ThumbRoot',photo_hand.matrix_world@V((-.49,-1,.08)),photo_hand.matrix_world@V((-.021,-.061,-.045)),.072),('ThumbPivot',focus+photo_hand.matrix_world.to_3x3()@V((-.74,-1,.29)),photo_hand.matrix_world@V((-.038,-.06,-.05)),.121),('DrumSeat',drum+V((.31,1,.32)),drum,.142),('DrumWrap',drum+mount.matrix_world.to_3x3()@up-.64*bore,drum,.065),('InlineArm',(1.6,.04,.88),(.28,-.088,.87),.59),('GrappleMount',(-.72,-.2,.95),(.227,-.072,.965),.285),('GrappleAxis',(.37,-1.12,.96),(.24,-.112,.945),.335),('GrappleRail',(-.18,.46,.68),(.228,-.068,.962),.275),('KneeUnder',(.36,-.56,.123),(.155,-.123,.502),.137),('KneeTop',(-.32,-.82,1.0),(.155,-.129,.589),.115),('KneeLip',(.97,-.49,.575),(.175,-.122,.548),.148),('KneeShell',(.61,-1.25,.61),(.155,-.118,.545),.203),('RibUnder',(-.75,.44,.47),(-.132,.0,1.239),.085),('PadRear',(.87,.96,1.49),(.255,.068,1.406),.168),('ShinProfile',(-.35,-1.3,.349),(.177,-.06,.326),.3),('ToeReturn',(.96,.08,.045),(.265,-.088,.043),.044),('HeelFitDetail',(-.96,.32,.144),(-.223,.065,.065),.078),('ToeLip',(.96,.105,.112),(.254,-.118,.062),.083),('AbScreens',(.09,-1,1.124),(0,-.08,1.131),.157),('PelvicLight',(.086,-1,1.1),(0,-.108,1.017),.15),('WaistRim',(.51,-.94,.925),(.029,-.059,1.061),.149),('AbProfile',(1,-.075,1.123),(0,-.063,1.126),.236),('AbDetail',(.75,-.85,1.122),(0,-.065,1.125),.239),('HeelPad',(.98,.28,.095),(.19,.047,.044),.177),('ThighRoot',(.95,.54,1.027),(.108,.079,.862),.152),('RibMount',(.51,-1.15,1.10),(.142,0,1.254),.149),('ArmRoot',(.77,.76,1.398),(.245,.092,1.31),.148),('RockerSeal',(.72,.92,.56),(.182,.094,.107),.121),('AnkleSeat',(.88,.49,.345),(.225,.022,.088),.139),('SealFork',face@V((1,-.23,.12)),face@V((.098,-.068,.111)),.082),('EarJoin',face@V((1,-.2,.097)),face@V((.098,-.033,.099)),.195),('JawJoin',face@V((1,-.32,-.42)),face@V((.082,-.095,.061)),.069),('HeadVents',face@V((.92,-.62,-.19)),face@V((.074,-.091,.037)),.145),('JawSeal',face@V((-.62,-.93,.12)),face@V((-.075,-.112,.083)),.145),('RearSeal',nape+face.to_3x3()@V((1,.45,.15)),nape,.208),('ChestVents',(.335,-1,1.97),(.10,-.106,1.425),.125),('PackSide',(.98,.49,1.35),(.118,.133,1.386),.176),('BrowDetail',(.49,-1.03,1.58),(.03,-.153,1.69),.152),('FrontStudy',(.86,-1.65,1.64),(0,0,1.54),.798),('RearStudy',(.91,1.62,1.67),(0,0,1.51),.81),('PackSeal',(.86,.98,1.57),(.108,.136,1.39),.212),('HelmetSeal',(.74,-1.2,1.61),(0,-.045,1.665),.345),('PadSeal',(.79,-.76,1.26),(.241,0,1.41),.264),('ShinDetail',(.095,-1.2,.39),(.17,-.075,.327),.215),('HandAxis',hand_axis+mount.matrix_world.to_3x3()@V((1,0,0)),hand_axis,.49),('ElbowSeat',seat_view+V((.69,-.86,.42)),seat_view,.176),('WristLip',hem+V((.85,-.5,-.25)),hem,.132),('BrowSeat',temple+face.to_3x3()@V((1,-.46,-.14)),temple,.11),('FootSeat',(.98,-.09,.186),(.201,-.058,.07),.385),('HeelJoint',(.95,.52,.185),(.192,.056,.056),.175),('HipSeal',(.72,-.68,1.29),(.128,-.057,1.007),.12),('ToeSeat',(.99,.27,.32),(.219,-.092,.068),.131),('ScreenEnd',(.55,-1.1,1.55),(.128,-.106,1.38),.147),('RightInlay',right_view+V((-1,-.48,.24)),right_view,.213),('CalfMount',(.92,.64,.494),(.17,.074,.404),.208),('EarSeat',jaw+face.to_3x3()@V((.51,.93,.12)),face@V((.094,-.003,.098)),.213),('BicepBase',pivot_view+V((.78,-.62,.34)),pivot_view+V((0,0,.05)),.157),('ElbowSeat',pivot_view+V((.94,-.42,-.24)),pivot_view+V((0,0,.039)),.172),('Intake',(.51,-1.1,1.03),(.305,-.107,.948),.15),('PatellaSeat',(.93,.24,.602),(.194,-.095,.545),.155),('BicepSeal',(-1.06,.16,1.30),(-.294,.008,1.243),.218),('ShinSeat',(.98,.58,.62),(.16,.054,.465),.213),('CuffSeat',seal_view+V((-.96,.25,-.35)),seal_view,.102),('Clavicle',(.73,-.82,1.793),(.022,-.033,1.489),.213),('AbRegister',(.43,-1.1,1.185),(0,-.092,1.157),.098),('HipLink',(-.28,-1,.87),(.103,0,1.035),.144),('HipSeat',(.34,-1,1.37),(.105,-.008,1.046),.188),('HipRear',(.53,1,1.46),(.105,.012,1.045),.21),('Mandible',jaw+face.to_3x3()@V((.91,-.72,-.19)),face@V((.074,-.097,.038)),.176),('PlateFit',(.84,.56,1.196),(.302,.003,1.251),.149),('ShinLip',(.88,.39,.48),(.23,.002,.37),.164),('ThighLip',(.66,.39,.57),(.203,-.063,.661),.174),('ArmEdge',(.83,.33,1.15),(.265,.016,1.247),.212),('ChestLip',(.47,-.28,1.071),(.10,-.096,1.26),.187),('ChestEdge',(.74,-.52,1.12),(.119,-.071,1.307),.30),('CalfEdge',(.96,-.38,.446),(.202,0,.336),.356),('ThighEdge',(.88,-.32,.69),(.18,-.04,.74),.372),('ThumbSeat',knuckles+V((.24,-.89,-.26)),knuckles+V((-.012,-.023,.032)),.132),('PalmSeat',knuckles+V((-.75,-.36,-.45)),knuckles+V((0,0,.017)),.165),('Lumbar',(.37,1.18,.99),(0,.08,1.195),.353),('LumbarBare',(.42,1.18,1.15),(0,.08,1.195),.365),('LowerBack',(0,1.4,1.17),(0,.08,1.196),.45),('Knuckles',knuckles+V((.75,-.55,-.27)),knuckles,.154),('Wrist',carpus+V((.74,-.6,-.3)),carpus,.17),('LegProfile',(-1.6,0,.48),(0,0,.48),1.02),('JawUnder',chin+face.to_3x3()@V((.95,-.41,-.59)),chin,.159),('Chin',chin+face.to_3x3()@V((.21,-1,-.36)),face@V((0,-.091,.022)),.264),('Neck',(.84,.74,1.64),(0,0,1.524),.189),('NeckSide',(.95,-.2,1.54),(0,-.016,1.523),.219),('Crown',dome+face.to_3x3()@V((.77,.94,.57)),dome,.332),('Temple',dome+face.to_3x3()@V((1,-.48,.18)),dome,.383),('Nape',nape+face.to_3x3()@V((.52,1,.09)),nape,.206),('HelmetRear',nape+face.to_3x3()@V((0,1,.09)),nape,.346),('ToeSide',(.96,-.46,.144),(.219,-.145,.043),.213),('Toes',(.36,-1.22,.27),(0,-.138,.055),.61),('Ankle',(.89,-.53,.307),(.194,0,.122),.199),('AnkleRear',(.74,.84,.29),(.19,.035,.126),.232),('AnkleFlex',(.88,.32,.17),(.194,-.018,.136),.32),('Harness',(.72,.91,.73),(.174,.041,.748),.303),('UpperPort',(.93,.34,.91),(.162,.052,.852),.108),('LowerPort',(.54,.94,.718),(.202,.003,.639),.113),('KneeSeat',(.94,-.58,.685),(.161,-.048,.573),.21),('KneePair',(0,-1.3,.43),(0,-.04,.573),.498),('Shins',(0,-1.3,.52),(0,-.085,.414),.556),('Guard',(.57,-1.1,.608),(.157,-.092,.441),.363),('HeelSeat',(.74,.94,.49),(.182,.09,.106),.173),('Heels',(0,1.2,.31),(0,.08,.126),.536),('Bicep',(.97,-.79,1.24),(.274,-.04,1.24),.224),('ArmTrim',(.98,-.79,1.15),(.292,-.04,1.102),.5),('Midriff',(0,-1.18,1.088),(0,-.07,1.081),.319),('Buckle',(-.69,-.95,1.17),(0,-.08,1.067),.301),('RibSeat',(.69,-.62,1.16),(.15,-.012,1.255),.153),('RibReverse',(-.85,.44,1.15),(-.15,-.012,1.255),.156),('Rocker',rocker_view+V((1,.1,-.48)),rocker_view,.151),('RockerRear',rocker_view+V((.5,.82,-.34)),rocker_view,.164),('BackMount',(.39,1,1.49),(0,.10,1.32),.407),('PackSeat',(.52,.58,1.75),(.092,.114,1.43),.21),('Back',(0,1.2,1.35),(0,.11,1.327),.424),('BackSide',(.68,1,1.16),(0,.118,1.337),.397),('RibMount',(.82,-.46,1.13),(.145,-.012,1.218),.16),('BicepSeat',(.68,.77,1.58),(.245,.07,1.311),.138),('ArmPiston',(.88,.91,1.21),(.26,.095,1.216),.303),('LegPiston',(.64,.97,.69),(.133,.11,.68),.531),('HeelPiston',(.81,.84,.23),(.18,.114,.258),.39),('Clevis',(.61,-.94,1.39),(.13,-.012,1.07),.149),('ClevisFrame',(.84,-.65,1.32),(.118,-.012,1.055),.184),('Forearm',wrist_view+V((.85,-.8,-.19)),wrist_view,.224),('Inlay',wrist_view+V((1,.25,.52)),wrist_view,.21),('ShoulderGap',(-.17,-.66,1.89),(.17,0,1.433),.192),('ShoulderSeat',(.35,-.96,1.31),(.228,0,1.352),.178),('ShoulderFace',(1.2,-.42,1.52),(.278,0,1.401),.216),('Shoulder',(-.18,-.85,1.13),(.212,0,1.369),.263),('Pelvis',(.42,-1,.83),(.034,0,.96),.418),('ShoulderDrive',(.82,-.84,1.22),(.217,0,1.384),.222),('HipCasting',(.58,-1,.986),(.107,0,.93),.145),('HipDrive',(.72,-.73,.85),(.098,0,.95),.209),('Ear',jaw+V((1,-.33,.12)),jaw+V((.01,-.002,.006)),.175),('Chest',(.0,-1.2,1.65),(0,-.10,1.354),.53),('Sternum',(-.61,-.84,1.72),(0,-.10,1.36),.396),('Braid',feed+V((-.36,.52,.91)),feed+V((0,.012,.005)),.069),('Feed',feed+V((-.36,.52,.91)),feed,.138),('LeftGrip',mount.matrix_world.translation+V((-.39,-.93,-.28)),mount.matrix_world@V((-.051,-.14,-.247)),.51),('GrappleSeat',mount.matrix_world.translation+V((-.56,-.78,.32)),mount.matrix_world@V((-.018,-.005,-.064)),.153),('Carrier',rail+V((-.34,-1,.07)),rail,.265),('Rail',rail+V((-.54,.88,.08)),rail,.264),('KneeCollar',(.85,-.54,.627),(.153,-.042,.497),.17),('Knee',(.83,-.44,.606),(.153,-.04,.55),.31),('Bend',(.89,.42,.585),(.153,-.018,.55),.39),('ArmAxis',(.287,1.1,.964),(.287,0,.964),.44),('ElbowCollar',pivot_view+V((.9,-.77,.26)),pivot_view+V((0,-.012,-.052)),.156),('Elbow',pivot_view+V((.6,-.55,.19)),pivot_view,.27),('Flex',pivot_view+V((.8,.44,.05)),pivot_view,.34),('Pinch',focus+V((-.07,-.6,.03)),focus,.217),('HandLine',focus+V((.8,0,0)),focus,.26),('Palm',focus+V((.03,-.6,.03)),focus,.217),('Armor',(.95,.37,1.14),(.18,0,1.04),.97),('ThighSeat',(.63,.86,1.04),(.108,.08,.868),.18),('Thigh',(.47,.354,.838),(.15,-.006,.755),.43),('Grapple',lip-bore*.6+V((-.07,0,0)),lip,.078),('Launcher',lip-bore*.6+V((-.36,0,0)),lip+bore*.03,.145),('Brow',brow+face.to_3x3()@V((-.56,-1,-.23)),brow,.165),('Cheek',jaw+face.to_3x3()@V((1,-.23,-.2)),jaw,.116),('Visor',(.17,-1.3,1.65),(.018,-.136,1.642),.25),('VisorSide',(.95,-.64,1.7),(.04,-.11,1.64),.26),('Hand',focus+V((.8,-.44,-.31)),focus,.209),('Grip',focus+V((-.24,-.225,-.14)),focus,.212),('LegDrive',(.97,1.8,.75),(0,.03,.5),1.08),('Stride',(-1.3,-2,.83),(0,-.01,.515),1.14),('Drive',(1.4,1.32,1.24),(.225,.04,1.205),.5),('Waist',(.62,-1.6,1.18),(.07,0,1.15),.48), ('Hero',(-1.8,-3,1.8),(0,-.02,1.3),1.31),('Kestrel',(-2.8,-5,2),(0,0,.91),2.04),('Rear',(2.9,5,2),(0,0,.91),2.04),('Sensor',(.95,-1.6,1.89),(0,-.025,1.5),.79),('Winch',(-.18,-1,1.43),(.21,-.08,.97),.44),('Coolant',(-1,2,1.97),(0,.08,1.32),.8)]:
 if name not in os.environ.get('K_VIEWS',name).split():continue
 isolated=[]
 for piece in b.context.scene.objects:
  if name in ('DrumWrap','DrumSeat','GrappleMount','GrappleRail','Launcher','Grapple','Feed','Braid') and piece.type in ('MESH','CURVE','FONT') and not piece.users_collection[0].name.startswith(('03 | Arm.L','05 | Studio')):
   if not piece.hide_render:isolated.append(piece)
   piece.hide_render=True
   continue
  if piece.type in ('MESH','CURVE') and piece.users_collection[0].name.startswith('03 | Arm.'):
   piece.hide_render=name in ('AbProfile','AbDetail','RibUnder','RibSeat','RibReverse','ThighEdge','ThighLip') or (name=='ShoulderDrive' and piece.name.startswith('Shoulder cap'))
  elif piece.name.startswith(('Dorsal power spine','Scapular radiator','Coolant')):
   piece.hide_render=name=='BackMount' or (name=='LumbarBare' and not piece.name.startswith('Scapular'))
  elif piece.name.startswith('Dorsal | Carrier'):
   piece.hide_render=name=='LumbarBare'
  elif piece.name.startswith('Hip cowl'):
   piece.hide_render=name in ('HipDrive','ShoulderDrive','ClevisFrame')
 fill.energy=2.4 if name in ('Grapple','Launcher') else 0
 # Render the opposition study without changing the saved resting pose.
 for suffix,sign in [('L',1),('R',-1)]:
  b.data.objects['Ankle.'+suffix].rotation_euler.x=-.32 if name=='AnkleFlex' else 0
  b.data.objects['Opposition.'+suffix].rotation_euler.x=-.14 if name=='Pinch' else .135
  for key,angle in [('Thumb.1',-.19),('Thumb.3',.64),('Index.1',.320)]:
   b.data.objects[key+'.'+suffix].rotation_euler.y=sign*angle if name=='Pinch' else 0
 photo_hand.parent.rotation_euler.x=-.72 if name=='Flex' else -.29
 shin.rotation_euler.x=m.radians(75) if name=='Bend' else 0
 cam.location=pos;aim(cam,target);cam.data.ortho_scale=width
 sc.render.filepath='//Previews/'+name+'.png'
 sc.render.resolution_y=1200 if width<2 else 1680
 b.ops.render.render(write_still=True)
 for piece in isolated:piece.hide_render=False
