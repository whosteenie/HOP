# Kestrel

[Current Blender file](Kestrel.blend) · [Front](Kestrel.png) · [Rear](Rear.png) · [Material script](finishes.py)

The current model pairs satin ceramic armor with blue metal castings, polished piston rods and dark rubber seals. The build script applies the finishes after assembling the rig. The Blender file includes the materials.

## Removable hip plates

[Front](HipPlateStudy/Open/Front.png) · [Rear](HipPlateStudy/Open/Rear.png) · [Released](HipPlateStudy/Open/Released.png) · [Overall](HipPlateStudy/Open/Overall.png)

In Pose Mode, lift the arm clear. Switch to Object Mode and select `Hip plate.L` or `Hip plate.R`. Under Object Properties → Custom Properties, slide `Release` from 0 to 1 to compress the gasket and lift the plate off the steel mount. Reset to 0 to refit it.

The main build uses [the open plate](HipPlateStudy/Open/build.py). The [full-coverage study](HipPlateStudy/Kestrel.blend) remains separate.

## Hands and wrists

Main includes the recessed thumb bearings, aligned wrists and three raised palm pads from the [thumb study](ThenarStudy/Kestrel.blend). The [posing guide](Posing.md) covers five hand poses and the extended right arm.

[Palm detail](ThenarStudy/PalmPads.png) · [Profile](ThenarStudy/PalmEdge.png) · [Extended arm](ThenarStudy/Extended.png) · [Previous main](BeforeThenarStudy/Kestrel.blend)

The main build runs `RibSealStudy/seals.py` and `ThenarStudy/build.py` before saving. To rebuild just the study, open `BeforeThenarStudy/Kestrel.blend` and run `ThenarStudy/build.py` in Blender.

## Piston mount comparison

The main model uses compact mounts. Keep [StandardMountBackup](StandardMountBackup/) as the original full-size mount reference, with its matching build scripts and posing guide. The comparison images below use the earlier materials.

| [Standard backup](StandardMountBackup/Kestrel.blend) | [Main model with compact mounts](Kestrel.blend) |
| --- | --- |
| ![Standard rear view](CompactMountStudy/MainRear.png) | ![Compact rear view](CompactMountStudy/CompactRear.png) |
| ![Standard arm](CompactMountStudy/MainArm.png) | ![Compact arm](CompactMountStudy/CompactArm.png) |
| ![Standard leg](CompactMountStudy/MainLeg.png) | ![Compact leg](CompactMountStudy/CompactLeg.png) |
| ![Standard waist](CompactMountStudy/MainWaist.png) | ![Compact waist](CompactMountStudy/CompactWaist.png) |

[Posing guide](Posing.md) · [Original compact study](CompactMountStudy/Kestrel.blend) · [Spool attachment](SpoolSeat0.png) · [Backpack seal](PackSealUnder.png)

## Showcase

These action poses predate the compact mounts.

[Crossguard](Showcase/Crossguard.png) · [Deadeye](Showcase/Deadeye.png) · [Intercept](Showcase/Intercept.png) · [Overdrive](Showcase/Overdrive.png) · [Skyhook](Showcase/Skyhook.png)

## Earlier studies

Each folder contains its own Blender scene and source scripts.

- [Field](../Field/) · [Hydraulics](../HydraulicLines/) · [Grapple cable](../CableStudy/)
- [Seals](SealStudy/) · [Shoulder](ShoulderStudy/) · [Hinges](HingeStudy/)
- [Articulation](ArticulationStudy/) · [Thumb](ThumbStudy/) · [Bellows](BellowsStudy/) · [Torso](TorsoStudy/)

## Action and articulation

[Ten action shots](Showcase/Series02/README.md) · [Curl and release](ReleaseStudy/Release.mp4) · [Animation source](ReleaseStudy/Kestrel.blend)

[Finger roll](FingerRollStudy/Kestrel.blend) · [Grip tests](FingerRollStudy/PoseTests) · [Rib seals](RibSealStudy/Kestrel.blend)

## Exposed systems

[Blender study](ExposedStudy/Kestrel.blend) · [Front](ExposedStudy/Front.png) · [Rear](ExposedStudy/Rear.png) · [Sensors](ExposedStudy/Sensors.png) · [Drives](ExposedStudy/Drives.png)
