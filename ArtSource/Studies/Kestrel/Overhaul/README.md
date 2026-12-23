# Kestrel

[Current Blender file](Kestrel.blend) · [Front](Previews/Kestrel.png) · [Rear](Previews/Rear.png) · [Material script](finishes.py)

The current model pairs satin ceramic armor with blue metal castings, polished piston rods and dark rubber seals. The build script applies the finishes after assembling the rig. The Blender file includes the materials.

[Studies](Studies/) · [Posing](Posing.md) · [Geometry audit](Audit/README.md) · [Material comparisons](Review/Materials/) · [Action shots](Showcase/Series02/README.md)

Open Kestrel.blend in this folder for the current master. Run generators in a scratch copy since they overwrite scene files and may predate hand edits. Keep new variants in Studies, loose inspection renders in Previews and local checkpoints in History. Keep curated comparison images with their studies.

## Removable hip plates

[Front](Studies/HipPlateStudy/Open/Front.png) · [Rear](Studies/HipPlateStudy/Open/Rear.png) · [Released](Studies/HipPlateStudy/Open/Released.png) · [Overall](Studies/HipPlateStudy/Open/Overall.png)

In Pose Mode, lift the arm clear. Switch to Object Mode and select `Hip plate.L` or `Hip plate.R`. Under Object Properties → Custom Properties, slide `Release` from 0 to 1 to compress the gasket and lift the plate off the steel mount. Reset to 0 to refit it.

The main build uses [the open plate](Studies/HipPlateStudy/Open/build.py). The [full-coverage study](Studies/HipPlateStudy/Kestrel.blend) remains separate.

## Hands and wrists

Main includes the recessed thumb bearings, aligned wrists and three raised palm pads from the [thumb study](Studies/ThenarStudy/Kestrel.blend). The [posing guide](Posing.md) covers five hand poses and the extended right arm.

[Palm detail](Studies/ThenarStudy/PalmPads.png) · [Profile](Studies/ThenarStudy/PalmEdge.png) · [Extended arm](Studies/ThenarStudy/Extended.png)

The main build depends on scripts in the RibSealStudy, ThenarStudy, FingerRollStudy and HipPlateStudy folders under Studies. To rebuild just the study from a local checkpoint, open `History/Checkpoints/BeforeThenarStudy/Kestrel.blend` and run `Studies/ThenarStudy/build.py` in Blender.

## Piston mount comparison

The main model uses compact mounts. Keep [StandardMountBackup](Studies/StandardMountBackup/) as the original full-size mount reference, with its matching build scripts and posing guide. The comparison images below use the earlier materials.

| [Standard backup](Studies/StandardMountBackup/Kestrel.blend) | [Main model with compact mounts](Kestrel.blend) |
| --- | --- |
| ![Standard rear view](Studies/CompactMountStudy/MainRear.png) | ![Compact rear view](Studies/CompactMountStudy/CompactRear.png) |
| ![Standard arm](Studies/CompactMountStudy/MainArm.png) | ![Compact arm](Studies/CompactMountStudy/CompactArm.png) |
| ![Standard leg](Studies/CompactMountStudy/MainLeg.png) | ![Compact leg](Studies/CompactMountStudy/CompactLeg.png) |
| ![Standard waist](Studies/CompactMountStudy/MainWaist.png) | ![Compact waist](Studies/CompactMountStudy/CompactWaist.png) |

[Posing guide](Posing.md) · [Original compact study](Studies/CompactMountStudy/Kestrel.blend)

## Showcase

These action poses predate the compact mounts.

[Crossguard](Showcase/Crossguard.png) · [Deadeye](Showcase/Deadeye.png) · [Intercept](Showcase/Intercept.png) · [Overdrive](Showcase/Overdrive.png) · [Skyhook](Showcase/Skyhook.png)

## Earlier studies

[Original concept](Studies/Original/) · [Palm telemetry options](Studies/PalmStudy/) · [Plating variants](Studies/PlatingStudy/) · [Upper side mounts](Studies/SideMountStudy/README.md)

- [Field](Studies/Field/) · [Hydraulics](Studies/HydraulicLines/) · [Grapple cable](Studies/CableStudy/)
- [Seals](Studies/SealStudy/) · [Shoulder](Studies/ShoulderStudy/) · [Hinges](Studies/HingeStudy/)
- [Articulation](Studies/ArticulationStudy/) · [Thumb](Studies/ThumbStudy/) · [Bellows](Studies/BellowsStudy/) · [Torso](Studies/TorsoStudy/)

## Action and articulation

[Ten action shots](Showcase/Series02/README.md) · [Curl and release](Studies/ReleaseStudy/Release.mp4) · [Animation source](Studies/ReleaseStudy/Kestrel.blend)

[Finger roll](Studies/FingerRollStudy/Kestrel.blend) · [Grip tests](Studies/FingerRollStudy/PoseTests) · [Rib seals](Studies/RibSealStudy/Kestrel.blend)

## Exposed systems

[Blender study](Studies/ExposedStudy/Kestrel.blend) · [Front](Studies/ExposedStudy/Front.png) · [Rear](Studies/ExposedStudy/Rear.png) · [Sensors](Studies/ExposedStudy/Sensors.png) · [Drives](Studies/ExposedStudy/Drives.png)
