# Homage | From the DIH study to a playable map

**Phase 0 complete** - [Collision reference, fit checks and open items](Studies/Homage/Baseline/README.md). The two pad studies from Phase 2 are ready for review. Unity integration has not started. Check each item only after its verification step and link the results here.

The goal is to make the existing `gt_homage` feel like an abandoned red-sand processing plant at full player speed. A player who knows the map should still be able to hit the same routes, see opponents against the scenery and trust what counts as cover.

**First decision** - Build one playable route in Unity. Compare it with the current map on the same machine before investing in the rest of the compound. If the art, traversal or frame time falls short, revise that route first.

![DIH processing works from the air](Studies/Homage/Works/Airborne.png)

## What carries over

Keep the layout and general landmark positions. Adjust building dimensions, window spacing, props and ramp widths where the composition or traversal needs room. When moving playable surfaces in Unity, update their collision and check the affected routes and spawns.

**Blender review** - [East landing with mega pad](Studies/Homage/Works/Ramps.png), [west ramp](Studies/Homage/Works/WestRamp.png), [closed bays](Studies/Homage/Works/Shutters.png) and [DIH wreck](Studies/Homage/Works/Semi.png). The Phase 0 clearance report predates these changes.

| Source | Use it for |
| --- | --- |
| [Unity scene](../Assets/Maps/gt_homage/gt_homage.unity) | Layout reference for walkable ground, wall surfaces, openings, ramps, jump pads, vehicle cover, spawns, bounds and podium |
| [Map definition](../Assets/Maps/gt_homage/gt_homage.asset) | Keep the same scene name, map ID, rotation entry, trigger-based out-of-bounds handling, Deathmatch and Gun Tag |
| [Blender study](Studies/Homage/Works/HomageWorks.blend) and [generator](Studies/Homage/Works/build.py) | Art direction, modular shapes, placement intent and material recipes. The dimensions are approximate |
| [Tank 07 source](Studies/Homage/Bob/README.md) | Rebuild the imported tank details if needed. Keep the GLB dependency with the generator |
| [PC render pipeline](../Assets/Rendering/URP/PC_RPAsset.asset) | Start with HOP's existing Unity 6000.7.1f1 and URP 17.7 setup. Keep lighting and volume changes local to Homage |

At Phase 0 the study contained 8,336 mesh objects, 111 text objects, 61 curves and roughly 2.89 million base triangles. The basin accounts for about 2.52 million. None of the mesh objects had UV layers at inspection. These are Blender measurements before export, modifiers and runtime culling. They explain why the first deliverable is a reusable export workflow. Keep the working blend, cameras and reference renders outside Unity's import tree.

## Phase 0 - Record the playable baseline

- [x] Branch `art/homage-integration` from `4fc6f859c61a3bc5edb38187ea7271abcac06c7d`.
- [x] Check local study, generator, Tank 07 source and GLB availability.
- [x] Capture [resolved Unity colliders](Studies/Homage/Baseline/colliders.csv), transforms, terrain samples, layers, triggers, spawns, pads, door pivots, bounds and post-match anchors in the [snapshot](Studies/Homage/Baseline/scene.json.gz).
- [x] Export [Blender collision reference](Studies/Homage/Baseline/HomageCollision.blend) and verify all 188 collider centres, including disabled and trigger geometry.
- [x] Verify scale, axes and origin against buildings 01 and 03 and elevated tanks 07 and 08. Apply corrections to the art per object during integration.
- [x] Locate all 13 green normal pads and 5 purple mega pads by tag, including the one outside the jump pad group.
- [x] [Sample all pad footprints against the Works study](Studies/Homage/Baseline/pad_clearance.csv). Fifteen locations need review before importing scenery.
- [x] Build the original map in a [separate Windows player](Studies/Homage/Baseline/README.md#standalone-build) and verify inclusion in the build report.
- [x] Launch the standalone player and [record 90 seconds of continuous movement](Studies/Homage/Baseline/README.md#live-traversal) in the original Homage.

**Accepted baseline** ? The collision reference, standalone build and one 90-second traversal are sufficient. The project owner waived a clean checkout of study inputs, matched repeat runs, screenshots, a clip and a second-player visibility capture for Phase 0.

## Phase 1 - Prove the export with one silo

- [ ] Create an isolated local test copy of the scene outside rotation and production build scenes. Keep gameplay objects unchanged. Give scenery a removable parent and attach replacement visuals to the individual gameplay roots they follow. Hide only replaced renderers and retain the existing colliders and scripts.
- [ ] Build one numbered silo against the reference radius, base and top. Keep the wallrun band continuous. Put seams and paint in the material. Simplify the upper rail, hatch and fittings at distance.
- [ ] Export a named FBX from Blender in metres. Convert required curves and text to meshes or decals, apply evaluated modifiers, check normals and pivots, and omit cameras, lights and fog volumes. Assign UVs for decals and baked detail. Use world-space mapping where it reduces seams.
- [ ] Put runtime models, materials and prefabs under a proposed `Assets/Maps/gt_homage/Art/` folder. Keep import settings and Unity material bindings stable. Disable automatic mesh colliders. Re-export once and verify that prefab overrides and references survive.

**Exit when** a player can circle the silo both ways and leave it at speed. Compare hit normals and contact distance with the original using the same probes. The [wallrun controller](../Assets/Scripts/Game/Player/Movement/WallRunController.cs) queries physics layers, so decorative trim must stay out of those queries.

## Phase 2 - Build the first playable route

- [x] Model [two low-profile DIH launch decks](Studies/Homage/Baseline/LaunchDecks.blend) and [render them side by side](Studies/Homage/Baseline/LaunchDecks.png). Green 3 m normal pads use one chevron and purple 6 m mega pads use two. The Blender placement study matches the 18 existing collider positions and contact heights.
- [ ] Review silhouette, colour-independent identification, surface visibility and launch clearance in the candidate scene.
- [ ] Recess roof panels and conform sand around the existing pad edges. Reroute pipes at JP H (8) and move the transformer at JP H (9). Repeat the clearance scan on the fitted art and resolve any hits before live tests. Preserve gameplay elevations.
- [ ] Test one of each as a visual child of its existing tagged collider. Compare normal, edge and grapple launches before and after. Preserve the tags, transforms, layer and contact height. Test visibility from above and at speed.

Dress the nearest connected section of the existing map that contains the following actions. Confirm the route in Phase 0 and record its exact start and end. Use one representative corner of 07 before finishing the entire building.

| Action | Art to prove | Failure to look for |
| --- | --- | --- |
| Sprint from a wreck across the haul road | [Red sand and worn tracks](Studies/Homage/Works/Tracks.png), buried vehicle | Floating wheels, texture shimmer, an opponent disappearing against the sand |
| Hop through a container | [Partly open doors](Studies/Homage/Works/Through.png), corrugated steel, DIH markings | Door blocks the old line, bullets hit empty air or pass through apparent cover |
| Chain a ramp or jump into a silo wallrun | [Silo paint and skyline](Studies/Homage/Works/Approach.png) | Snagging, a broken transition, cables across the flight path or a distracting LOD switch |
| Land by 07 and round the inner corner | [Connected facade](Studies/Homage/Works/Courtyard.png), shutters, windows, vents and pipes | Fake openings read as routes, trim clips the camera or a sign hides a player |

### Material and lighting work for this route

- [ ] **Ground.** Keep the playable elevation and TerrainCollider together. Transfer the generator's haul road, compaction and chalk masks into aligned texture channels. Recreate broken wind ripples, grain and colour variation in URP. Suppress ripple normals in tyre tracks. Check mask orientation and blending at the terrain boundary.
- [ ] **Buildings.** Start with shared concrete, painted metal, oxidized steel and dark glazing. Bake reusable colour, normal and surface maps or author tileable equivalents. Pack smoothness correctly for the chosen URP shader. Use an atlas for DIH markings, numbers, warnings and wear. Verify lettering and depth stability at grazing angles.
- [ ] **Distance.** Use simplified [layered mesas](Studies/Homage/Works/Mesa.png) and [outer ranges](Studies/Homage/Works/Divide.png). Preserve silhouettes from the launch apex. Exclude distant scenery from collision and compare the cost of receiving and casting shadows separately.
- [ ] **Lighting.** Match the warm sun, cool shade and dusty distance with a directional light, sky, fog and probes. Check the existing volume and reflection probe before adding more. Compare bright sand, shaded doorways and backlit players with HOP's HUD active.

**Decision before expansion** - Review a short full-speed run in the candidate and compare its performance with the recorded baseline. Proceed only if the route feels unchanged, opponents remain readable and the measured cost leaves room for the rest of the map. Record any intended gameplay change separately. If the half-open doors conflict with the existing opening, adjust the art first.

## Phase 3 - Finish the compound in reviewable groups

### Unity editing rules

- [ ] Group by area and purpose. Keep one independently selectable prefab root per vehicle, bollard, drum, pad, pole and container. Use stable descriptive names such as `WestYard/Vehicles/Truck_03`. Preserve the existing gameplay hierarchy where dependencies require it.
- [ ] Use ground-contact pivots for new freestanding props and hinge pivots for doors. Preserve existing gameplay pivots with a child art offset. Keep renderers, LODs, attached details and any existing collision under their owning root. Leave loose debris independent. Use shared mesh instances across props. Restrict mesh combining to parts that always move together.
- [ ] In a test scene move and rotate a car and one bollard separately. Check selection, collider alignment, decals, shadows and neighbouring props. Undo and reimport. Confirm placement and prefab overrides survive. Recheck baked lighting and occlusion after final layout edits.
- [ ] Fit both pad variants at all 18 existing locations. Check [pad conflicts](Studies/Homage/Baseline/README.md) before placing roof detail. Verify the final tag counts and launch paths.

| Order | Scope | Acceptance check |
| --- | --- | --- |
| 1 | Complete the L-shaped 07 building, silos, roofs and ramps | Continuous roof and corner, clean wallruns, clear launch and landing lanes |
| 2 | Buildings 01 and 03, [fans](Studies/Homage/Works/Vents.png), [pumps](Studies/Homage/Works/Transfer.png), [power distribution](Studies/Homage/Works/Feeder.png) | Distinct roof layouts, maintenance clearance, connected pipes and wires, clear garage approaches |
| 3 | Remaining containers, wrecks, knocked-over drums, gravel and signs | No false cover, repeating prop rows, floating debris or blocked spawns |
| 4 | Full basin, sand transitions, horizon and sparse warnings | No terrain seam, visible backdrop edge or radial mesa shading from reachable heights |

Place warning signs against the existing trigger boundary. The circular perimeter discussed during the study remains a separate design decision. Preserve the current kill behaviour for this release.

After each group, rerun the route and profile the worst view. Replace distant fan guards, cables and small fittings with simpler geometry or remove them at distance. Keep a source and licence record for any external assets. Review art provenance before shipping.

## Phase 4 - Validate the whole map

### Performance sheet

Use the same hardware, resolution, quality settings, field of view, frame cap, build type and route for each comparison. Record CPU, GPU, RAM, VRAM and build revision. Warm up shaders, then run three passes including the highest reachable view and the busiest courtyard. Compare standalone builds. Use the Unity Profiler and Frame Debugger to investigate regressions separately.

| Metric | Original | First route | Full map |
| --- | --- | --- | --- |
| Median and 95th percentile frame time (ms) | 6.959 / 7.758 | - | - |
| GPU busy median and 95th percentile (ms) | 2.578 / 3.022 | - | - |
| CPU main thread and render thread (ms) | - | - | - |
| Peak sampled process working set | 1,475.5 MiB | - | - |
| VRAM and retained memory after leaving | - | - | - |
| Visible triangles, batches and SetPass calls at apex | - | - | - |
| Longest frame interval | 164.371 ms | - | - |
| Cold and repeat load | - | - | - |

Original values come from [one continuous 1440p DX12 run](Studies/Homage/Baseline/timings.csv) at a 144 FPS target with approximately maximum graphics settings. The three 30-second windows are descriptive splits of one session. Confirm matched routes and settings before drawing conclusions about the cost of the new visuals.

HOP's design targets are 60 FPS minimum and 144+ FPS competitive, equivalent to 16.67 ms and 6.94 ms per frame. Record the reference machine and quality tier for each target in Phase 0. Set allowable memory and frame-time changes from those measurements before expanding. If the original misses a target, document the shortfall and agree on a budget before calling the new map ready. The headless runner cannot measure visual performance.

### Overlapping gameplay checks

- [ ] **Offline.** Compare the Phase 0 snapshot against the candidate. Check collision layers, trigger state, missing materials, duplicate renderers, shader errors, spawn clearance and bounds. Repeat both silo directions and the container pass at speed. Check the view from the roof and beyond the playable edge.
- [ ] **Two-player Deathmatch.** Run the route while the other player fires past a door edge and a wreck. Swap roles after a kill. Verify hit cover, respawn visibility, boundary death, podium framing and return to lobby.
- [ ] **Gun Tag in the same session.** Check player identity, tag markers and transfer against sunlight and shade. With three players, have the host leave and transfer again between survivors. Finish the round, check podium placement and load another map to catch leaked lighting or retained assets.
- [ ] Use [headless multiplayer QA](../Tools/MultiplayerQA.md) for shared-state regressions if integration touched scripts. It does not move players through this map. Do the visual and movement checks in a rendered client. On a memory-limited machine, split live clients across PCs where available.

**Exit when** both supported modes pass, no unapproved collision or gameplay changes remain, and the comparison sheet includes full-map measurements and known trade-offs.

## Phase 5 - Promote and keep a rollback

- [ ] Apply the approved visual parent, lighting and terrain material to the original scene on the branch. Preserve the scene GUID, map definition, network objects and build entry. Keep test copies out of the build.
- [ ] Remove redundant renderers only after checking dependencies. Verify a fresh checkout can import the assets with their `.meta` files and build without Blender installed. Update the map preview from the actual game.
- [ ] Run the route and a private match through normal map selection in the release candidate. Attach the build revision, before/after captures, profiler sheet and unresolved issues to the review.
- [ ] Keep the production scene switch in a separate commit. If collision, visibility, load or performance regresses, revert that switch and verify the original map loads. Leave source art and reusable assets available for revision.

**First work session** - Capture the original route and frame times, export the collision reference, then get one numbered silo into Unity. Stop there for a movement comparison before building the full material library.
