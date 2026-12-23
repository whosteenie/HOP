# Kestrel · Blender pose guide

The file opens in Pose Mode with Spine selected. L and R are Kestrel's sides. In front view, his left is on your right. The controls rotate rigid assemblies around the visible bearings. This is a Blender FK rig, so the hands and feet move with their parents.

## Torso study

Expand Kestrel Rig > Pose > Hips in the Outliner. Select Spine, Chest and UpperChest one at a time. In N > Item > Transform, set the same local rotations on each for a continuous curve. Try X 5, Y -3, Z 9 degrees per bone for a forward lean with a turn. For a steadier pelvis, leave Hips alone. For a smaller aim correction, turn UpperChest alone.

Each segment allows X from -10 to +15 degrees for extension and flexion, Y from -8.33 to +8.33 for side bend and Z from -15 to +15 for twist. The limits apply per bone. To test 45 degrees of forward bend, set X to 15 on all three bones. For 25 degrees of side bend, reset X and set Y to 8.33 on all three. Move the arms clear of the hips for larger turns. Select the three bones and press Alt+R over the viewport to reset them.

Only the backing flexes across the abdomen. Each of the three plates follows the spine as a rigid unit. The breastplate, backpack and shoulder mounts follow UpperChest. The side cylinders track their anchors and telescope automatically. The study uses Blender's Preserve Volume skinning and drivers. Check the export and retargeting separately before using this in Unity.

## First leg test

1. Hover over the 3D view. Select HipSpread.L in the Outliner, then press N and expand Item > Transform. Type -20 in Rotation Y and press Enter. The left leg swings out.
2. Click the green diamond at the left ankle. Set Rotation Y to 15 to bank the foot. The heel piston follows automatically.
3. Press A, then Alt+R to reset visible rotations. Alt+G clears translation on Hips. If you posed fingers, show their collection before resetting everything.

Use the N panel for precise local angles. For a shortcut with the default Global orientation, press R, then the axis letter twice, type the angle and press Enter. For example, R Y Y -30 lifts the left shoulder 30 degrees when ShoulderLift.L is selected. Esc cancels a move. Select a wire edge, not the middle of a ring. The active control turns white.

## Controls

| Control | Local rotation | Example from the saved stance |
| --- | --- | --- |
| ShoulderLift | Y · green diamond | L -45°, R +45° lifts outward |
| Shoulder | X · orange circle | -30° swings forward |
| BicepRoll | Z · violet oval | 15° twists the upper arm |
| Elbow | X | -35° bends further |
| Wrist | XYZ · blue | Small rotations for hand placement |
| Hip | X | -30° steps forward |
| HipSpread | Y | L -20°, R +20° spreads the legs |
| ThighRoll | Z | 10° twists the thigh |
| Knee | X | +45° bends back |
| Ankle collar | Z | Turns the toes |
| AnkleBank | Y | L +10°, R -10° counters a wide stance |
| Ankle | X | +10° lifts the toes |
| Hips | XYZ and translation | G Z moves the whole character vertically |
| Spine, Chest, UpperChest and Head | XYZ | Z turns, X nods |
| Opposition | X | Turns the recessed palm bearing |
| Thumb and fingers | Y | Try 10° per link and reverse for the other hand |

## Navigation and reset

- If needed, select Kestrel Rig in the Outliner and switch to Pose Mode with Ctrl+Tab. Expand its pose hierarchy to select overlapping controls by name.
- Armature Data Properties > Bone Collections toggles Body, Arms, Legs and Fingers. Fingers start visible. Select a finger and use Numpad . to frame it.
- Numpad 1 gives a front view and Numpad 3 a side view. Middle mouse orbits. Use the two overlapping circles in the viewport header to hide or restore the control wires.
- Auto Keying is off. Use Save As for pose experiments. To key a pose, select the controls and press I in the viewport.

## Travel checks

All 80 articulated controls have local stops on every unlocked rotation axis. Hips is the free root for moving and rotating the entire character. Angles are offsets from the saved stance. The checkbox shows the nominal range. For the current evaluated range, open Bone Constraints > Limit Rotation.

| Control | Local angles in degrees |
| --- | --- |
| Head | X −29 to +17, Y ±15, Z ±65 |
| Shoulder | X left −165 to +50, right −155 to +60 |
| BicepRoll | Z ±80 |
| Wrist | X ±30, Y ±40, Z ±15. Use ForearmRoll for larger twists. |
| Ankle collar | Z ±20 |

Two stops follow other joints. Beyond 25° of ShoulderLift, the forward swing shortens by 0.8° per degree of lift for helmet clearance. At full lift the forward stops are −113° left and −103° right. For maximum overhead reach, swing forward with less lift. Turning the toes outward while banking the foot can bring the heel cylinder against the shin. The positive Ankle X limit decreases from 20° to as little as 10.75° for clearance. Return the collar and bank to zero to recover full pitch.

Finger hinge ranges below are local Y on the left. Negate both endpoints on the right. The first endpoint opens the finger to the saved wide pose. The second curls it toward the pads.

| Digit | Base (.1) | Middle (.2) | Tip (.3) |
| --- | --- | --- | --- |
| Index | −9 to 68 | −34 to 65 | −33 to 64 |
| Middle | −14 to 62 | −36 to 63 | −33 to 64 |
| Ring | −19 to 61 | −38 to 61 | −33 to 64 |
| Little | −24 to 52 | −40 to 58 | −33 to 63 |

These are posing ranges. They use sampled mesh clearances, bellows folding, saved grips and practical limits for bearings with extra travel. The two moving stops approximate clearance in the saved stance. Check for contact again when turning the head toward a raised arm, crossing limbs or combining finger spread and roll.

Select a pose bone and open N > Item > Custom Properties. Each limited joint has a checkbox showing its local axis and range in degrees. Uncheck to bypass that stop. Controls without a checkbox have no travel limits. The elbow stops allow 107 degrees of travel. Straighten Elbow.R to +34.16° or Elbow.L to +45.62° on local X. The intermediate sleeve slides automatically. Thigh roll is provisionally limited to 15 degrees either way. Use Alt+R to reset rotation before re-enabling a stop if you moved beyond it. There is no automatic collision prevention or foot planting. Test one hinge at a time, then combine rotations. Shoulder lift was sampled to 90°, hip spread to 40°, ankle bank to ±15° and ankle pitch to ±20°. Hip pitch was sampled from -90° forward to +40° back. For a raised knee, lift the arm clear, set Hip.L X to -90° and Knee.L X to +90°. Keep HipSpread.L Y at 0° initially. Treat -90° as the forward limit, since the fork contacts the hip cover beyond it. Stay around 90° or less at the knee for clearance. Check hand, grapple and thigh clearance separately when posing a wide stance.

The original mechanical helpers are driven by the pose bones. Leave them alone. The rig is for Blender posing and does not include a Unity Humanoid Avatar or a baked export skeleton.

## Forearms, fingers and toes
ForearmRoll Z turns the gauntlet and hand together. Forefoot X lifts both toes with negative angles. Try IndexSpread X -10, MiddleSpread X -3, RingSpread X 4 and LittleSpread X 12 together. Spread before curling. These are trial ranges. Check nearby parts when combining rotations.

Set ShoulderLift.L Y to -3 degrees before rolling the left forearm. That cleared the hip and thigh at 10 degree intervals from -80 to +80 degrees of roll in the default stance. With the arm hanging down the barrel can touch the thigh and the spool can touch the hip. Try ForearmRoll.L Z -60 or +60. The wrist and grapple travel together. The elbow rocker stays on the upper bearing. Use Forefoot.L X -30 for a toe lift. The ankle and heel stay still. For toe-off, also pose the ankle and hips to keep the pads planted. These are manual controls.

## Finger roll

Select IndexRoll, MiddleRoll, RingRoll or LittleRoll on either hand. Adjust local Z in the Item sidebar or press R Z Z. Alt R resets the selected control. The purple rings roll the finger after the base hinge. Limits mirror across the hands.

| Finger | Left Z | Right Z |
|---|---|---|
| Index | −8° to 12° | −12° to 8° |
| Middle | −4° to 2° | −2° to 4° |
| Ring | −2° to 6° | −6° to 2° |
| Little | −3° to 15° | −15° to 3° |

Compare Finger roll | Parallel and Finger roll | Converging with all bones deselected. Older hand poses leave roll unchanged. Reset roll before applying them to reproduce their original grips.

## Thumb study

In Pose Mode, use the Asset Shelf or the Asset Browser with Current File.
Deselect all bones first to apply a Hands pose to both hands.
Rest resets the hands. Wide opens the thumb. Pinch brings the index and
thumb together. Grip closes the hand. Reach folds the thumb across the palm.

Opposition X sweeps the base toward the fingers. Thumb.1 Y lifts the padded
section off the palm. Thumb.2 and Thumb.3 Y curl the two outer links.
Try the grip manually on the right with X 28 degrees and Y 24, 23 and 18.
Reverse only Y on the left. Ranges are relative to the saved rest position.
Stops limit individual joints. They do not prevent contact with other fingers.

## Forearm alignment

The wrist controls share the forearm roll axis. Apply Arm | Extended.R from
Current File to check the right arm in side view. Wrist rotation stays at zero.
With no other pose edits, A then Alt R restores the neutral stance.
