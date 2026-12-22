# Kestrel · Main model audit

**21 December 2026** · [Kestrel.blend](../Kestrel.blend) at [c32ba002](https://github.com/whosteenie/HOP/commit/c32ba0022047368ff98245cf50ad71e060ff1126) · Blender 5.3.1 · Inspection only

**First priority for the game model** is a dedicated export mesh. The current character evaluates to **1,798,614 triangles**. The grapple line and small beveled parts alone cost **590,924**. Preserve the helmet, fingers and moving joints while going after those two groups first. The clearest shading fault is a thin slash across the rubber behind each shoulder.

[LOD0 budget](#third-person-lod0) · [Surface inspection](#surface-inspection) · [Geometry](#geometry) · [Where the triangles go](#where-the-triangles-go) · [Unity handoff](#unity-handoff) · [Measurements](#measurements)

Front three-quarter | Rear gameplay-scale reference
---|---
![Front](evidence/player.png) | ![Rear](evidence/game.png)

Click a render to enlarge it. All views show the existing model. Close-ups isolate parts where the assembled character hides the surface. Wireframes, normal colors and red markers are diagnostic views.

## Third-person LOD0

**Aim for roughly 350,000 triangles for the first visual match.** My planning range is **320,000–452,000** for the fully equipped player, both hands and the winch included. That would remove about 75–82% of the current triangles. This is an estimate for a purpose-built mesh, before any distance LODs. It is neither a measured minimum nor a guarantee that the frame budget will accommodate it.

**What “without tradeoffs” means here.** Assume a 1080p third-person view with Kestrel roughly 900 pixels tall, about 2 mm per pixel across the body. The rear image above approximates this scale. Preserve the outline, gaps, visible hardware, reflections, moving parts and range of motion. Aim for less than half a pixel of silhouette drift and no discernible shading change while moving. A close shoulder camera, photo mode, 4K, first-person hands or removable armor exposing the internals would warrant separate tests. Even a subpixel bevel can produce a visible glint.

For *literal* geometric equivalence, the only immediate count I can isolate is **3,425 zero-area triangles**. If all are safely omitted from the triangle index stream, **1,795,189** remain. Other reductions need visibility, deformation or shading checks. There is no defensible exact lossless floor from a static inspection.

### How the estimate adds up

Each object appears once. Proposed counts are allocations in thousands of triangles. The ranges assume custom normals, selective baking and local retopology, with the Blender master retained for reference.

Group | Current | Proposed (k) | What earns the reduction
---|---:|---:|---
Grapple line | 187,772 | 18–26 | Model exposed wraps, edges and free lead. Replace buried layers with a core.
372 small beveled pieces | 403,152 | 55–80 | Size radial segments to screen coverage. Keep pins, seats, gaps and moving links.
277 larger beveled pieces | 413,478 | 85–120 | Keep rounded silhouettes. Bake tiny interior highlights and simplify flat lands.
Both hip plates and cowls | 99,328 | 25–32 | Concentrate loops on the waist contour, cutout and returns.
Both palm chassis | 45,306 | 12–18 | Retain thumb socket and finger foundations. Simplify pad recess interiors.
Neck and wrist bellows | 50,484 | 12–18 | Preserve every fold and deformation row. Reduce circumferential sampling.
11 other dense parts | 199,408 | 48–66 | Helmet, sternum, visor seal, yokes, shins, Achilles eyes and two back seals. Spend loops on reflected curves.
Remaining 149 pieces | 399,686 | 65–92 | Rebuild repeated seal profiles, toe shells, sockets and small transitions selectively.
**Total** | **1,798,614** | **320–452** | **Full third-person player**

The lower end assumes the assembly stays intact during normal play. Destruction or cable unwinding that exposes hidden geometry needs replacement surfaces or a separate damage state. Reusing an identical mesh saves asset memory but still draws its triangles at every visible instance.

### What going lower costs

These are alternative budgets for the closest third-person model. They do not rely on switching LODs.

Target | What would change next | Where you would see it first
---|---|---
250–300k | Bake recessed fasteners, simplify inner forks and use a relief texture between modeled outer cable turns. | Weaker parallax across the spool and shallower sockets in over-the-shoulder close-ups.
160–220k | Simplify individual finger links, reduce bellows cross-sections and replace more gasket returns with normals. | Reflections step during wrist rotation. Finger gaps and flexed rubber look flatter in reloads.
90–140k | Combine static detail into shells, represent most winding and small hardware in textures, coarsen rounded limb profiles. | Flatter rear machinery, less distinct edge glints and more faceting in close orbit shots. Exposed interiors need bespoke damage meshes.

I would keep thumb opposition, independent fingers, piston travel and the visor silhouette at every tier. Test a rear sprint, raised arm, fist, weapon grip, full torso twist and banked foot against the original with identical framing and moving hard light. Compare silhouettes, highlights and depth gaps, then profile the intended player count, shadows and gameplay camera on target hardware.

## Surface inspection

### 1 · Rear shoulder rubber — confirmed shading discontinuity

Isolated upper rear shoulder | Same view with shading normals encoded as color
---|---
![Dark diagonal on the rubber](evidence/shoulder.png) | ![Abrupt magenta band](evidence/normals.png)

Follow the narrow double line running up from the lower center. The magenta sliver in the right view shows a sudden change in lighting direction. On **Rib cage | Fitted sternum**, adjacent geometric faces at the rear ridge differ by less than 1°, yet corner normals jump **116.7°** at one end of a 16.55 mm edge. This repeats on both sides near world X ±112 mm, Y +43 mm, Z 1477 mm. Evaluated edges 33759 and 33745 identify the pair.

**Why it matters** — A flat patch responds to light as if it folded under itself. The cap hides much of it at rest, but lifting the arm or moving a highlight can reveal the stripe. Inspect the split normals on the narrow triangles before reshaping the casing. Preserve the intended rounded opening.

### 2 · Chest vents and front shoulder — localized shading suspects

Chest vent returns | Front roof beside the white plate
---|---
![Triangular highlights at the vent ends](evidence/front.png) | ![Narrow wedge beside plate](evidence/ridge.png)

Look at the bright triangular patches inside the upper ends of the slots and the dark wedge where the white border meets the shoulder roof. Several corners here point more than 90° away from their geometric face normal. On the front roof the corresponding near-planar edge jump is only **6.4°**. The actual corner changes direction too, so part of this contrast may be intentional. Lower priority than the rear stripe. Check under a moving light before flattening any hard edge.

### 3 · Rear leg lugs — inspect with the pins out

Thigh mount | Shin mount
---|---
![Thigh hinge roots](evidence/thigh.png) | ![Shin hinge roots](evidence/shin.png)

The inner cheeks of **Femur | Inlaid thigh armor** and **Calf engine | Inlaid shin** each have one flagged polygon per side (2608 and 5798 on the unsuffixed meshes). A corner normal crosses behind the face plane. Look where the ears blend into the cylinder. A pin normally masks the inner wall. A grazing reflection may turn dark or pinch there. These views establish the location, not a visible in-game failure. The same scan found a single tiny 0.04 mm² face on **Visor | Perimeter seal**. Its size makes it a low priority.

## Geometry

### 4 · Collapsed bevel strips — confirmed in evaluated geometry

Shoulder race wireframe at 5 mm view width | Red follows the zero-area strip
---|---
![Thin bearing edge](evidence/race.png) | ![Collapsed strip marked in red](evidence/collapsed.png)

On **Lift | Race.002** the ring is 1 mm thick. The requested 0.8 mm bevel has overlap clamping enabled. Opposing rounds meet at the midplane, leaving 80 collapsed quads, or **160 zero-area triangles**. The paired race shows the same pattern. The line drawn in red has been thickened for visibility.

**Why an invisible strip is defective** — Its vertices define a line with no surface area. The triangle cannot supply a geometric normal or a stable tangent basis. It still occupies indices until filtered. Welds, mesh simplifiers or exporters can treat those edges differently, potentially introducing shading seams. No visible hole was established. Inspect the center loops on the export copy and preserve the outer radius.

Evaluated zero-area triangles | Count
---|---:
20 seals, races, retainers and calf spacers × 160 | 3,200
Four winch pieces × 48 | 192
Two knuckle swivels, one thenar swivel, one palm chassis and one shoulder cap | 33
**29 affected objects** | **3,425**

An additional **2,978** evaluated triangles have positive area below 0.000001 mm². These are tolerance-sensitive candidates, not automatic deletions. The only self-overlap candidates from a non-neighbor polygon BVH scan were two pairs on each of **Lift | Race.002** and **.005**. Recheck after accounting for the collapsed strips before calling them penetrations.

### 5 · Base triangulation — distinguish it from the modifier result

Shoulder cap near the crown | Inside a toe bolt socket
---|---
![Base triangle spans on the cap](evidence/cap.png) | ![Base triangle span inside the socket](evidence/bolt.png)

Red marks the longest edge of a zero-area **base** triangle, projected in place on the evaluated model. Blender's base tessellation produced 16 across eight meshes (four on Shoulder cap, twelve on seven toe and heel bolts). Some disappear after modifiers. **Do not add these to the evaluated total.** Collinear corners can produce unstable diagonal choices when another tool triangulates a polygon. Check the actual exported index buffer first. The bolt example is a source warning, not proof of a damaged socket in game.

### What passed

All 814 character mesh objects had closed, consistently connected edges in the evaluated pass. No negative object determinants were found. Open boundaries occurred on the converted serial lettering and four coolant curves. Lettering can intentionally be a single surface, and hose ends can terminate inside ferrules. Only exposed ends would warrant caps. Connectivity alone cannot detect collapsed strips or bad corner normals.

## Where the triangles go

### Winch · 10.4% of the entire character

Installed wrap | Isolated winding and buried layers | [Wire close-up](evidence/coil.png)
---|---|---
![Winch in place](evidence/hinge.png) | ![Winding behind flanges](evidence/spool.png) | ![Dense tube](evidence/coil.png)

**Grapple line** is a continuous tube with 5,868 rings of 16 vertices. Even at the reference scale its 2.4 mm diameter projects to only about 1.2 pixels. The winding extends from roughly 14 to 37 mm radius. Most inner turns sit behind later turns and flanges. The detail is real and is useful for the Blender master. Its cost is disproportionate in an assembled player.

For a first estimate, nine exposed turns × 128 samples × eight sides × two triangles gives **18,432** triangles before the core and lead. Preserve the exit angle, the silhouette between the flanges and real gaps at either end. A tighter path tolerance alone has limited payoff. A chord test at 0.1 mm deviation still needed 4,934 centerline segments with a recursive split at the largest deviation. Removing buried layers matters more.

### Small hardware and hands · repeated bevels

Only the 372 small beveled parts | Complete hand | Palm chassis wire
---|---|---
![Isolated hardware](evidence/hardware.png) | ![Palmar side](evidence/hand.png) | ![Palm pocket triangulation](evidence/palm.png)

The left image isolates pieces whose largest local bounding dimension is under 25 mm, with a bevel modifier. They total **403,152** triangles, up from **77,252** before modifiers. The two palm chassis separately grow from **10,114 to 45,306**. Notice how many triangles converge along pad pockets. Keep the dark reveal, rounded pad shoulders, finger sockets and thumb travel. Straight pocket walls and hidden contact faces are safer places to economize. The long diagonal fans alone do not establish bad shading.

Across **all 651 beveled objects**, the count rises from **198,388 to 861,936**. This overlaps the budget rows above. 636 use three segments, 14 use four and one uses two. Choose a bevel by projected width and highlight behavior. A single segment plus baked normals can suit a tiny recessed washer. The same treatment on a bright outer rim may shimmer.

### Hip and helmet · preserve the curves

Hip assembly | Plate and cowl triangulation | Helmet reflections
---|---|---
![Open hip plate](evidence/hip.png) | ![Dense hip subdivision](evidence/hips.png) | ![Helmet outline and visor](evidence/face.png)

The four hip pieces go from **6,208 to 99,328** triangles at subdivision level two. One subdivision step on these quad surfaces implies about **24,832** triangles. That is a useful starting point for a custom export cage. Check the cutout, the seal along the waist and the front outside curve where lumps were previously visible. Keep support loops there. The **47,984** triangle helmet and **19,798** triangle visor seal are highly reflective. Protect the silhouette, visor break and reflections before chasing savings on the dome.

## Unity handoff

1. **Materials and UVs.** Only the grapple line, lettering and four coolant curves have an evaluated UV layer. **1,607,058 triangles** have none. Smooth materials can work with generated coordinates. The issue arises when transferring procedural wear, roughness, rubber grain and baked edge normals to a UV-based player shader. Plan UVs and texel density before baking. Compare the helmet and hip highlights above under matched lighting. The file has no image texture assets, so a mesh transfer alone cannot reproduce this finish.
2. **Renderer count.** There are 819 geometry objects, 819 distinct source data blocks, 26 used materials and **1,371 occupied object/material combinations**. This is fragmentation, not a measured draw-call count. Consolidate by motion, opaque versus transparent surface, and detachability. Share repeated hardware where possible. Keep emission and material variation through masks. Measure passes and shadow cost in Unity.
3. **Motion.** 799 of the 814 meshes are parented to empties. Fifteen meshes have armature modifiers. There are 81 pose bones, 53 rotation constraints, 81 object transform copies, 16 locked tracks and 12 damped tracks. A static render can look perfect while a piston stops tracking after export. Map rigid groups to bones or explicit transforms, preserve flex weights, and compare runtime anchors through twists and ankle banks. Validate hooks on the bellows and coolant paths. Avoid welding across pivots.
4. **Vertex cost.** 900,412 evaluated vertices become roughly 998,059 unique vertex-index and corner-normal combinations with normals rounded to four decimals. UV seams, tangent splits and material handling can change the final buffer. Check imported vertices, skinning time, rendering passes, memory and frame time with several players. A triangle target alone cannot certify performance.

## Measurements

Collection | Evaluated triangles
---|---:
Chassis | 337,576
Sensor helmet | 87,672
Left arm including winch | 553,882
Right arm | 338,954
Left leg | 240,304
Right leg | 240,226
**Total** | **1,798,614**

Blender dependency graph at the saved pose, viewport modifier settings, mesh loop triangles, four converted curves and one converted font. Studio geometry excluded. The 814 base meshes alone total 1,038,162 triangles. One Blender unit equals one meter. Face IDs refer to this evaluation and can change with topology. Zero means Blender reported exactly zero triangle area at its working precision.

The shading scan checked corner normals against face normals on polygons above 0.01 mm², plus exposed edges longer than 3 mm between near-coplanar faces. Images use Cycles, with isolated geometry and diagnostic shaders only in temporary sessions. The inspection did not run a Unity import, full animation collision sweep, exhaustive inter-object overlap test or reduced-mesh A/B comparison. The side-mount experiments are excluded. No geometry, materials, rig settings or animation were saved to the source file.
