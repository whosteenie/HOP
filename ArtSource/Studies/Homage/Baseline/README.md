# Homage | Phase 0 evidence

[Integration checklist](../../../Homage-Integration.md) · [Collision reference](HomageCollision.blend) · [Collider table](colliders.csv) · [Frozen snapshot](scene.json.gz)

Captured on 2026-12-20 with Unity 6000.7.1f1 on `art/homage-integration`. The scene was unchanged from `4fc6f859c61a3bc5edb38187ea7271abcac06c7d`. The capture tool is editor-only. No art has been placed in the game.

![Homage collision layout](overview.svg)

The overview projects individual collider footprints, using convex outlines for most objects. It omits elevation, terrain relief and distant mountains. Use the blend for contact geometry and the JSON for transforms, tags and collider settings. Repeated names exist. Match objects by Unity global ID and preserve the original parent chain.

## What was verified

- Unity opened the actual map including prefab instances. The snapshot has 257 unique object IDs, 182 mesh colliders, 5 boxes and 1 terrain collider. No missing components were reported by the component scan.
- Blender reconstructed all 188 shapes. Each world bounding-box centre matched the source geometry after conversion within 1 mm. The terrain is a sampled grid at 1 m intervals over Unity X 428–640 and Z 455–597. The original TerrainCollider remains authoritative for surface contact.
- The 15 vehicle roots account for 119 colliders. Keep each vehicle selectable as a unit. Independent bollards from the study need their own roots even when they share a mesh. The Blender reference preserves parent relationships and pivot positions, with rotation and scale baked into geometry. Read the row-major matrices in the snapshot for original orientations and scales.
- All 12 spawn anchors, three podium anchors, post-match camera, door pivots and 11 curved wall-run surfaces are present. The active OOB trigger is a 200 × 128 m box in plan, centred at (0, 53.94) in art space. The separate BoundsMarker collider is disabled.
- Mountains, bounds, rendering volumes and managers are hidden in the reference by default. Enable their collections when checking them. The terrain and collider meshes are guides only.

## Alignment and corrections

The Buildings and Connex groups share Unity world origin (533.9, 35.4, 472.4). In metres, Blender XYZ is (Unity X − 533.9, Unity Z − 472.4, Unity Y − 35.4). The conversion uses each object's full world matrix, including groups with different origins. The Blender study already uses this approximate frame.

| Landmark | Unity collider XY centre in art space | Study XY centre | Fit check |
| --- | --- | --- | --- |
| Building 01 | 4.630, −2.823 | 4.65, −2.80 | 21.26 × 13.65 m collision footprint vs 21.30 × 13.60 m shell |
| Building 03 | −0.316, 106.804 | −0.30, 106.80 | 38.26 × 20.30 m vs 38.20 × 20.30 m |
| Elevated tank 07 | −18.15, 62.40 | −18.15, 62.40 | Both 12 m across. Collision base Z 20.12, painted shell Z 20.28 |
| Elevated tank 08 | 6.98, 50.54 | 6.98, 50.54 | Both 12 m across. Collision base Z 20.12, shell Z 20.18 |

**Resolve before placement**

- Tank 12 at (−26, 30) is 5.68 m from the nearest intended silo, sl3 at (−21.27, 26.86). Tank 16 is about 5.4 m from sl4 (2). Fit these to Unity, including pedestals. Check the nearby pump lines after moving visuals.
- The first container collider spans 27.16 × 4.95 × 4.95 m. The study uses a 26 m body with a 6.8 m deck. Fit the interior, threshold and partly open doors to the original passage before testing.
- Resolve roof conflicts before placing hardware. Building 01's proposed transformer overlaps JP H (9) at (−4.00, 1.95). Building 07's transfer lines run through the area of JP H (8) at (−25.31, 42.55). Relocate or reroute the art. Check the gap above every pad from launch to landing.

## Pad inventory

Filter the collider table by tag. The reference uses green and purple on existing collision meshes as positioning guides. The [separate deck study](LaunchDecks.blend) opens on a studio comparison. Switch scenes to **Homage | Pad placement** for the two linked meshes at all 18 original positions. Each placement is a child of the corresponding Unity reference root. These are Blender prototypes. Terrain burial, visibility, launch behaviour and performance still need testing in Unity.

![Green normal and purple mega pad prototypes](LaunchDecks.png)

| Tag | Count | Footprint | Placement |
| --- | ---: | --- | --- |
| JumpPad | 13 | 3 m | Green. Includes roof pads (7), (8), (9) and (10) |
| MegaPad | 5 | 6 m | Purple. Four under Jumppads and one under Buildings/b3 |

The original pad colliders are about 8 cm thick. Preserve their contact planes, tags and layers. [GrappleController](../../../../Assets/Scripts/Game/Player/Movement/GrappleController.cs) also handles pad contact. Test the model at the edge and with a grapple as well as from above.

### Study clearance scan

[Results by pad](pad_clearance.csv) · [Blender check](pad_clearance.py)

All 18 prototype bounds match the collider extents within 1 mm. Separately, a ray test against the **unmodified art study** found scenery above all 49 samples on 12 pads, above some samples on 3 pads and above none on 3 pads. Each test casts down from 4 m above contact to 1 cm above contact at the centre and three rings of 16 points. It checks potential visual overlaps. It cannot establish player capsule or full-flight clearance.

| Conflict | Examples | Correction |
| --- | --- | --- |
| Sand and loose aggregate | Up to 53 cm above MJP H (3) | Match the playable terrain and exclude debris at pad edges |
| Deck material | Building 03's mega pad lies 20 cm below the study roof | Cut a recess for the deck and keep the original contact height |
| Equipment | Up to 2.44 m above JP H (8) and 2.75 m above JP H (9) | Reroute utilities and check the space at launch and descent |

## Standalone build

Unity reported success on 2026-12-20. Local output is `Builds/HomageBaseline-4fc6f85/HOP.exe` with build GUID `7d0f05b4273d414c8158e8ea8850905e`. Keep the entire directory together. The build report lists the original Homage scene. The existing February build was left in place. The player launched and completed a live timing capture.

The first build failed with CS0234. The successful build includes a local `UNITY_EDITOR` guard around the two editor imports in [PlayerMannequinConfig.cs](../../../../Assets/Scripts/Game/Player/Visual/PlayerMannequinConfig.cs). Runtime logic is unchanged. Unity reported four persistent allocations on editor shutdown. No player memory measurements are available yet.

### Build cost and workflow for subsequent maps

The local log at `Logs/Homage/20261220-032744/unity.log` records a 2,705 s player build. The scene step took 3 s, asset writing including shader work took 2,610 s, and postprocessing took 68 s. The logged compilation passes report 13,022 compiled variants and 2,452 local hits across both graphics APIs. URP Lit and Complex Lit together account for 68% of reported shader CPU seconds. This is cumulative work across workers. The batch launch used two job workers to limit memory pressure.

Keep the original player for comparisons. Iterate in the editor with the existing URP settings and shared materials. Keep the local Library cache between iterations. Build a separate candidate at the playable-route and release gates and reuse its output directory for incremental builds. Compare elapsed time, shader hits and compiled counts at the first candidate build. A warm build has not been timed. Investigate variant stripping only if the cost repeats and test both graphics APIs before changing shipping settings.

## Live traversal

On 2026-12-20 the player confirmed continuous movement around Homage for the full 90 seconds. One HOP swap chain produced 12,918 frame intervals at a 2560 × 1440 client size on DX12 with an i7-13700K and RTX 4070 Ti. Intel PresentMon 2.6.1 recorded only the baseline process, with input tracking disabled and an eight-second lead-in. Timing data cannot establish the route, precise camera positions or internal render scale.

[Frame summary](timings.csv) · [Repeatable analysis](timings.py)

The player confirmed a **144 FPS target and approximately maximum graphics settings**. Use the same cap for the comparison. Exact per-setting values and FOV were not recorded. The cap limits what this run tells us about additional rendering capacity.

| Measurement | Original |
| --- | ---: |
| Average presentation rate | 143.56 FPS |
| Median / p95 / p99 present intervals | 6.959 / 7.758 / 8.123 ms |
| Median / p95 GPU busy | 2.578 / 3.022 ms |
| Peak sampled working set / private bytes | 1,475.5 / 3,303.1 MiB |

The only intervals exceeding 16.67 ms were 33.07, 164.37 and 17.14 ms at approximately 50.8, 51.2 and 54.6 seconds. GPU busy on the longest frame was 2.64 ms. Capture a CPU timeline if the hitch recurs. The trace cannot attribute it to a specific subsystem. Memory samples are once per second and exclude VRAM. The three 30-second windows in the CSV are parts of this single run.

Raw logs stay local in `Logs/Homage/Homage-48884.csv` and `Logs/Homage/memory-48884.csv`. To repeat, target the current HOP process with PresentMon 2.6.1 using `--process_id <PID> --no_track_input --delay 8 --timed 90 --terminate_after_timed --output_file <new-file.csv>`. Run `python ArtSource/Studies/Homage/Baseline/timings.py <new-file.csv>` from the project root. Preserve the original results when comparing the candidate.

## Proposed capture route

Use a private Deathmatch on Homage. Coordinates below use the overview grid. Scout the transitions before treating this as a timed route. A spawn is a landmark, not a guaranteed start.

1. Start beside the truck near sp6 at (−49, 17). Face east and take the first container from west to east along Y 18. Capture the doorway with another player at the far end.
2. Turn northeast to the purple pad near (33, 28) on the east ramp. Capture the apex facing the works. Test the paired silos to the north and record which approach allows a consistent wallrun.
3. Return toward the inner corner of 07, use the green pad at (−9, 83) and finish by the west bays. Capture a second player crossing shade into sunlight. Repeat with a less contrasting material.

Log any necessary detours and the final endpoints here. Run three warm passes using the [performance sheet](../../../Homage-Integration.md). No live traversal, visibility or frame-rate result can be inferred from this static reference.

Record quality, cap, FOV, driver and target tier alongside the matched runs. A frame rate near 144 alone cannot establish uncapped performance.

## Reproduce

1. With the editor closed, run the matching Unity editor from the project root with `-batchmode -nographics -quit -job-worker-count 2 -projectPath "<absolute project path>" -executeMethod HomageBaseline.Export -logFile "<absolute log path>"`. The local exporter (`Assets/Scripts/Editor/Tools/HomageBaseline.cs`, separate from this Blender snapshot) opens the scene without saving and writes `Logs/Homage/scene.json`. Keep that fresh file separate from the frozen snapshot when comparing revisions.
2. To rebuild the reference from the frozen snapshot, run Blender 5.3 with `--background --factory-startup --python-exit-code 1 --python ArtSource/Studies/Homage/Baseline/reference.py`. This replaces the generated blend and CSV beside the script. Use a copy for layout edits.
3. Run `python ArtSource/Studies/Homage/Baseline/overview.py` to regenerate the diagram from the snapshot and CSV.
4. Run Blender as in step 2 with [pads.py](pads.py) to rebuild the separate deck study and comparison render. The collision blend stays unchanged.
5. To refresh the coverage report, run `blender --background --factory-startup ArtSource/Studies/Homage/Works/HomageWorks.blend --python-exit-code 1 --python ArtSource/Studies/Homage/Baseline/pad_clearance.py` from the project root.
