"""Rebuild the Unity collision reference from the frozen editor export."""
import csv
import gzip
import json
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

folder = Path(__file__).resolve().parent
with gzip.open(folder / "scene.json.gz", "rt", encoding="utf8") as stream:
    objects = json.load(stream)["objects"]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
origin = Vector(next(o["position"] for o in objects if o["path"] == "Terrain/Buildings"))


def to_art(world):
    x, y, z = Vector(world) - origin
    return Vector((x, z, y))


def shape(c, matrix):
    if c["type"] == "TerrainCollider":
        x, z = c["gridXZ"]
        grid = c["heights"]
        width = len(grid[0])
        points = [to_art((x+i, h, z+j)) for j, row in enumerate(grid) for i, h in enumerate(row)]
        return points, [(i,i+1,i+1+width,i+width) for i in range(len(points)-width) if (i+1)%width]
    if c["type"] == "BoxCollider":
        center = Vector(c["center"])
        a,b,d = Vector(c["size"]) / 2
        verts = [center + Vector((x,y,z)) for z in (-d,d) for x,y in [(-a,-b),(a,-b),(a,b),(-a,b)]]
        faces = [(0,3,2,1),(4,5,6,7)] + [(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)]
    else:
        assert c["type"] == "MeshCollider" and not c["convex"]
        verts = c["vertices"]
        indices = c["triangles"]
        faces = list(zip(*[iter(indices)]*3))
        # Compensate for the Y/Z reflection unless an instance is already mirrored.
        if matrix.to_3x3().determinant() > 0:
            faces = [f[::-1] for f in faces]
    return [to_art(matrix @ Vector(v)) for v in verts], faces


groups = {}
stack = []
rows = []
checks = {}
pad_colors = {"JumpPad": (.06,.91,.15,1), "MegaPad": (.55,.06,.97,1)}
for data in objects:
    path = data["path"]
    names = path.split("/")
    category = names[1] if names[0] == "Terrain" and len(names)>1 else names[0]
    if category not in groups:
        group = bpy.data.collections.new(category)
        scene.collection.children.link(group)
        groups[category] = group
    group = groups[category]
    # Unity GetComponentsInChildren walks depth first. Duplicate sibling names
    # make a dictionary keyed by the hierarchy path ambiguous.
    del stack[len(names)-1:]
    assert len(stack) == len(names)-1
    root = bpy.data.objects.new(names[-1], None)
    group.objects.link(root)
    world = to_art(data["position"])
    if stack:
        parent, offset = stack[-1]
        assert parent["path"] == path.rsplit("/",1)[0]
        root.parent = parent
        root.location = world - offset
    else:
        root.location = world
    stack.append((root,world))
    root["path"] = path
    root["unity_id"] = data["id"]
    root.empty_display_size = .6 if data["spawn"] or "podium" in path else .05
    if data["spawn"]:
        root.empty_display_type = "SPHERE"
    mat = data["matrix"]
    matrix = Matrix([mat[i:i+4] for i in range(0,16,4)])
    for c in data["colliders"]:
        verts, faces = shape(c,matrix)
        mesh = bpy.data.meshes.new(c["type"])
        mesh.from_pydata([v-world for v in verts], [], faces)
        mesh.update()
        child = bpy.data.objects.new(names[-1]+" | "+c["type"],mesh)
        group.objects.link(child)
        child.parent = root
        child["layer"] = data["layerName"]
        child["tag"] = data["tag"]
        child.color = pad_colors.get(data["tag"], (.49,.52,.55,1))
        child["trigger"] = c["trigger"]
        child.hide_render = c["trigger"] or not (data["active"] and c["enabled"])
        if child.hide_render:
            child.display_type = "WIRE"
        low = Vector(tuple(map(min,zip(*verts))))
        high = Vector(tuple(map(max,zip(*verts))))
        center = (low+high)/2
        checks[child] = center
        rows.append([path,data["id"],c["type"],data["tag"],data["layerName"],
                     data["active"] and c["enabled"],c["trigger"],
                     *[round(v,4) for v in (*center,*(high-low))]])

bpy.context.view_layer.update()
for obj,center in checks.items():
    measured = sum((obj.matrix_world @ Vector(v) for v in obj.bound_box),Vector()) / 8
    assert (measured-center).length < .001, obj.name
for category in ("Mountains","Bounds","BoundsMarker","RENDERING","MANAGERS"):
    groups[category].hide_viewport = True
with (folder/"colliders.csv").open("w",newline="",encoding="utf8") as stream:
    writer = csv.writer(stream,lineterminator="\n")
    writer.writerow("path unity_id type tag layer active trigger x y z width depth height".split())
    writer.writerows(rows)
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        view = area.spaces.active
        view.region_3d.view_location = (0,54,7)
        view.region_3d.view_distance = 155
        view.overlay.show_extras = True
        view.shading.color_type = "OBJECT"
        view.overlay.show_relationship_lines = False
        view.shading.show_cavity = True
print("Verified collider centres",len(checks))
bpy.ops.wm.save_as_mainfile(filepath=str(folder/"HomageCollision.blend"),compress=True)
