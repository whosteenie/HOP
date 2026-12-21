"""Draw a metre-scaled layout from the frozen Unity snapshot using Python 3."""
from pathlib import Path
import csv
import gzip
import json

folder = Path(__file__).resolve().parent
with gzip.open(folder / "scene.json.gz", "rt", encoding="utf8") as stream:
    objects = json.load(stream)["objects"]
with (folder / "colliders.csv").open(encoding="utf8") as stream:
    rows = list(csv.DictReader(stream))
origin = next(o["position"] for o in objects if o["path"] == "Terrain/Buildings")
by_id = {o["id"]: o for o in objects}
svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 824" font-family="Arial,sans-serif">',
       '<rect width="1120" height="824" fill="#101922"/>',
       '<text x="60" y="46" fill="white" font-size="25" font-weight="bold">HOMAGE   /   PLAYABLE FOOTPRINT</text>',
       '<text x="1060" y="46" fill="#bdd0df" font-size="16" text-anchor="end">Unity +Z ↑   /   Grid 20 m</text>',
       '<g transform="translate(560 670) scale(5 -5)">']
bound = next(r for r in rows if r["tag"] == "OOB")
lo = float(bound["y"]) - float(bound["depth"])/2
hi = lo + float(bound["depth"])
svg.append(f'<rect x="-100" y="{lo}" width="200" height="{hi-lo}" fill="#1b2934" stroke="#9aafbf" stroke-width=".3"/>')
for x in range(-80,100,20):
    svg.append(f'<path d="M{x} {lo} V{hi}" stroke="#354553" stroke-width=".14"/>')
for y in range(0,118,20):
    svg.append(f'<path d="M-100 {y} H100" stroke="#354553" stroke-width=".14"/>')


def hull(points):
    def chain(seq):
        out = []
        for p in seq:
            while len(out)>1:
                a,b = out[-2:]
                if (b[0]-a[0])*(p[1]-a[1]) > (b[1]-a[1])*(p[0]-a[0]):
                    break
                out.pop()
            out.append(p)
        return out[:-1]
    pts = sorted(set(points))
    return chain(pts)+chain(pts[::-1])


def polygon(points, color):
    coords = " ".join(f"{x:.2f},{y:.2f}" for x,y in points)
    svg.append(f'<polygon points="{coords}" fill="{color}"/>')


palette = {"Buildings":"#657e91","Cars":"#bc8254","Silos":"#435866",
           "Ramps":"#e9b679","Connex":"#329caa"}
for obj in objects:
    path = obj["path"].split("/")
    if len(path)<2 or path[1] not in palette or obj["tag"] != "Untagged":
        continue
    m = obj["matrix"]
    for c in obj["colliders"]:
        if c["type"] == "BoxCollider":
            verts = [[a+b*s/2 for a,b,s in zip(c["center"],c["size"],(i,j,k))]
                     for i in (-1,1) for j in (-1,1) for k in (-1,1)]
        else:
            verts = c["vertices"]
        points = [(m[0]*x+m[1]*y+m[2]*z+m[3]-origin[0],m[8]*x+m[9]*y+m[10]*z+m[11]-origin[2])
                  for x,y,z in verts]
        if obj["path"] == "Terrain/Buildings/b2":
            indices = c["triangles"]
            for tri in zip(*[iter(indices)]*3):
                polygon([points[i] for i in tri],palette[path[1]])
        else:
            polygon(hull(points),palette[path[1]])
for r in rows:
    x,y = float(r["x"]),float(r["y"])
    if by_id[r["unity_id"]]["wallRun"]:
        svg.append(f'<circle cx="{x}" cy="{y}" r="{float(r["width"])/2}" fill="#263642" stroke="#b1cfda" stroke-width=".35"/>')
    if r["tag"] in ("JumpPad","MegaPad"):
        color = "#63ec94" if r["tag"]=="JumpPad" else "#c68aff"
        svg.append(f'<circle cx="{x}" cy="{y}" r="{float(r["width"])/2}" fill="{color}" stroke="#111922" stroke-width=".2"/>')
for obj in objects:
    if obj["spawn"]:
        x,_,y = [a-b for a,b in zip(obj["position"],origin)]
        svg.append(f'<path d="M{x-1.1} {y}h2.2 M{x} {y-1.1}v2.2" stroke="white" stroke-width=".46"/>')
svg.append('</g>')
for x,y,text in [(4,-3,"01"),(-5,51,"07"),(0,107,"03")]:
    svg.append(f'<text x="{560+x*5}" y="{675-y*5}" text-anchor="middle" font-size="15" fill="white">{text}</text>')
for x,color,text in [(60,"#63ec94","13 normal pads"),(245,"#c68aff","5 mega pads"),
                     (420,"white","+  12 spawns"),(596,"#329caa","Containers"),
                     (756,"#bc8254","Vehicles"),(916,"#e9b679","Ramps")]:
    svg.append(f'<text x="{x}" y="770" fill="{color}" font-size="17">{text}</text>')
svg.append('<text x="60" y="802" fill="#9aafbf" font-size="14">Top-down collider footprints · Heights omitted · Use the Blender reference for clearances</text></svg>')
(folder/"overview.svg").write_text("\n".join(svg),encoding="utf8")
