"""Run in the Works study to flag possible obstructions above Unity pads."""
import csv
import math
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector

folder = Path(__file__).resolve().parent
scene = bpy.context.scene
assert scene.objects.get('Windblown service roads'), 'Open HomageWorks.blend first'
deps = bpy.context.evaluated_depsgraph_get()
results = []
with (folder/'colliders.csv').open(encoding='utf8') as stream:
    for row in csv.DictReader(stream):
        if row['tag'] not in ('JumpPad','MegaPad'):
            continue
        x,y,z,width,height = (float(row[k]) for k in ('x','y','z','width','height'))
        top = z + height/2
        hits = Counter()
        highest = 0
        for i in range(49):
            angle = math.tau*i/16
            radius = width*(.155*(1+i//16) if i<48 else 0)
            start = Vector((x+radius*math.cos(angle), y+radius*math.sin(angle), top+4))
            ok,point,_,_,obj,_ = scene.ray_cast(deps,start,Vector((0,0,-1)),distance=3.99)
            if ok:
                hits[obj.name] += 1
                highest = max(highest,point.z-top)
        results.append([row['path'],row['tag'],sum(hits.values()),round(highest,3),
                        ' | '.join(f'{name} ({n})' for name,n in hits.most_common())])
assert len(results)==18
with (folder/'pad_clearance.csv').open('w',newline='',encoding='utf8') as out:
    writer = csv.writer(out,lineterminator='\n')
    writer.writerow(['path','tag','hits_of_49','max_metres_above_contact','study_objects'])
    writer.writerows(results)
print('Samples with overhead geometry by pad',Counter(row[2] for row in results))
