"""Run in background Blender to regenerate the cable comparisons without saving pose changes."""
import bpy as b
from pathlib import Path
from mathutils import Vector as V
b.ops.wm.open_mainfile(filepath=str(Path(__file__).with_name('Kestrel.blend')))
sc=b.context.scene
cam=sc.camera
sc.render.resolution_percentage=100
b.data.objects['Shoulder.L'].rotation_euler.x=-1.1
b.data.objects['Elbow.L'].rotation_euler.x=-.149
b.context.view_layer.update()
arm=b.data.objects['Elbow.L']
lip=arm.matrix_world@V((-.094,-.106932,-.233796))
axis=(arm.matrix_world.to_3x3()@V((0,-1,-3))).normalized()
b.data.objects['Stage'].hide_render=True
for o in sc.objects:
 if o.name.startswith(('Grapple spindle','Pilot nose','Folded fluke','Fluke','Locking band')):o.hide_render=True
b.ops.mesh.primitive_cylinder_add(vertices=32,radius=.5,depth=3,location=lip+axis*1.5)
line=b.context.object
line.rotation_euler=axis.to_track_quat('Z','Y').to_euler()
line.data.materials.append(b.data.materials['Winch | Black cable'])
target=lip+axis*.52
cam.location=target+V((4,.16,-2.4))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.ortho_scale=2.7
sc.render.resolution_x=1440
sc.render.resolution_y=320
sc.cycles.samples=32
sc.cycles.use_denoising=False
b.ops.object.text_add()
label=b.context.object
label.parent=cam
label.location=(-1.29,.17,-1)
label.data.size=.078
ink=b.data.materials.new('Label');ink.use_nodes=True;ink.node_tree.nodes.get('Principled BSDF').inputs[0].default_value=(.004,.007,.01,1);label.data.materials.append(ink)
for mm in [1.2,4.36,10,20,40]:
 line.scale=(mm/1000,mm/1000,1)
 label.data.body=str(mm)+' mm'
 sc.render.filepath='//Line'+str(mm)+'mm.png'
 b.ops.render.render(write_still=True)
import numpy as np
def sheet(name,files,vertical):
 images=[b.data.images.load(b.path.abspath('//'+f+'.png')) for f in files]
 pixels=[]
 for im in images:
  w,h=im.size
  buf=np.empty(w*h*4,dtype=np.float32)
  im.pixels.foreach_get(buf)
  pixels.append(buf.reshape(h,w,4))
 data=np.concatenate(pixels[::-1] if vertical else pixels,axis=0 if vertical else 1)
 board=b.data.images.new(name,width=data.shape[1],height=data.shape[0],float_buffer=False)
 board.pixels.foreach_set(data.ravel())
 board.file_format='PNG'
 board.filepath_raw=b.path.abspath('//'+name+'.png')
 board.save()
sheet('Deployed',['Line'+str(i)+'mm' for i in [1.2,4.36,10,20,40]],True)
sheet('Spools',['../../History/Previews/DrumWrap','DrumWrap'],False)


