# Kestrel · Blender pose guide

The file opens in Pose Mode with HipSpread.L selected. L and R are Kestrel's sides. In front view, his left is on your right. The controls rotate rigid assemblies around the visible bearings. This is a Blender FK rig, so the hands and feet move with their parents.

## First test

1. Hover over the 3D view. With HipSpread.L selected, press N and expand Item > Transform. Type -20 in Rotation Y and press Enter. The left leg swings out.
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
| Spine and Head | XYZ | Z turns, X nods |
| Opposition | X | Swivels the thumb around the angled palm bearing |
| Thumb and fingers | Y | Try 10° per link and reverse for the other hand |

## Navigation and reset

- If needed, select Kestrel Rig in the Outliner and switch to Pose Mode with Ctrl+Tab. Expand its pose hierarchy to select overlapping controls by name.
- Armature Data Properties > Bone Collections toggles Body, Arms, Legs and Fingers. Fingers start visible. Select a finger and use Numpad . to frame it.
- Numpad 1 gives a front view and Numpad 3 a side view. Middle mouse orbits. Use the two overlapping circles in the viewport header to hide or restore the control wires.
- Auto Keying is off. Use Save As for pose experiments. To key a pose, select the controls and press I in the viewport.

## Travel checks

Select a pose bone and open N > Item > Custom Properties. Each limited joint has a checkbox showing its local axis and range in degrees. Uncheck to bypass that stop. Controls without a checkbox have no travel limits. The elbow stops allow 78 degrees total bend including the initial pose. Thigh roll is provisionally limited to 15 degrees either way. Use Alt+R to reset rotation before re-enabling a stop if you moved beyond it. There is no automatic collision prevention or foot planting. Test one hinge at a time, then combine rotations. Shoulder lift was sampled to 90°, hip spread to 40°, ankle bank to ±15° and ankle pitch to ±20°. Hip pitch was sampled from -90° forward to +40° back. For a raised knee, lift the arm clear, set Hip.L X to -90° and Knee.L X to +90°. Keep HipSpread.L Y at 0° initially. Treat -90° as the forward limit, since the fork contacts the hip cover beyond it. The elbow rod can touch the forearm near 80° total bend, including the bend already in the default stance. Stay around 90° or less at the knee for clearance. Check hand, grapple and thigh clearance separately when posing a wide stance.

The original mechanical helpers are driven by the pose bones. Leave them alone. The rig is for Blender posing and does not include a Unity Humanoid Avatar or a baked export skeleton.

## Forearms, fingers and toes
ForearmRoll Z turns the gauntlet and hand together. Forefoot X lifts both toes with negative angles. Try IndexSpread X -10, MiddleSpread X -3, RingSpread X 4 and LittleSpread X 12 together. Spread before curling. These are trial ranges. Check nearby parts when combining rotations.

Set ShoulderLift.L Y to -3 degrees before rolling the left forearm. That cleared the hip and thigh at 10 degree intervals from -80 to +80 degrees of roll in the default stance. With the arm hanging down the barrel can touch the thigh and the spool can touch the hip. Try ForearmRoll.L Z -60 or +60. The wrist and grapple travel together. The elbow rocker stays on the upper bearing. Use Forefoot.L X -30 for a toe lift. The ankle and heel stay still. For toe-off, also pose the ankle and hips to keep the pads planted. These are manual controls.

## Thumb opposition

For the grip preview, start from rest. Set Opposition.L X to 43 degrees and Thumb.1.L through Thumb.3.L Y to -5, -12 and -19 degrees respectively. Curl each finger at 24, 33 and 12 degrees on Y. For the right hand, keep the same X angle and reverse all Y angles. These values are a starting pose for fitting a handle.
