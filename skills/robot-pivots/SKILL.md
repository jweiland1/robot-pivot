---
name: robot-pivots
description: Set pivot points and joints on robot 3D models (Blender .blend, .fbx, .glb, .obj, or a VRS/Fusion URDF + STL folder) so wheels, arms, lifts, turrets and rollers rotate or slide correctly when exported to Unity. Use when someone asks to add pivots, fix pivot points, set origins at hinges, or add joints to robots, e.g. for VRS / Virtual FTC robot sims.
---

# Robot pivots and joints

Goal: every moving part gets its origin **on its joint axis** and is **parented in joint order**
(chassis → lift stage → arm → claw), so rotating or sliding it in Blender or Unity moves it correctly.
Output is a new `.blend` plus a Unity-ready `.fbx`. Never overwrite the user's source files.

Uses parented pivots (empties / mesh origins), not armatures, because Unity robot importers expect
a GameObject per moving part. Offer a bone rig only if the user asks for one.

## Requirements

Blender 4.x. Find it with `where blender`, or on Windows `C:\Program Files\Blender Foundation\Blender 4.*\blender.exe`,
on macOS `/Applications/Blender.app/Contents/MacOS/Blender`. The scripts use Blender's bundled Python and numpy.

Scripts live in this skill's `scripts/` folder. Call them by absolute path.

## Steps

1. **Find the robots.** In the folder the user names, list `.blend`, `.fbx`, `.glb`, `.obj` files, and
   folders or `.zip`s holding a `robotfile.urdf` plus `.stl` files. Extract zips to a new work folder.
   Ignore `.blend1` backups. Put outputs in a new `pivoted/` folder next to the sources.

2. **URDF + STL folders** (VRS / Fusion "Unity exporter" format): the joints are already in the URDF.
   ```
   blender --background --python scripts/pivots.py -- urdf "<robot folder>" "<out folder>/<name> pivoted.blend"
   ```

3. **Any other model**: write a `spec.json`, then run it.
   1. Inspect it:
      ```
      blender --background --python scripts/inspect_model.py -- "<model>" 4
      ```
      This prints the object tree with each group's bounding-box `centre`, `size` and `thin` axis.
   2. Work out **up** and **front**. Drive wheels sit lowest along the up axis. Fusion 360 exports often
      have up = `-Y`. Front is the intake side.
   3. Classify the parts:
      - **Wheels, rollers, flywheels, gears** are discs. They spin about their thin axis, and the bbox centre is on the axle.
        Use `"at": "center"` (the default). Drive wheels get `"type": "wheel"`, with the axis pointing inward
        (+X on the robot's left).
      - **Turrets and turntables** spin about the up axis at the centre of their bearing or big gear.
      - **Lifts and slides** are `"type": "prismatic"` along the slide direction. The position matters less.
      - **Arms and claws** hinge at one end. Use `"end": "-Y"` (the end at the low side of that axis) plus an
        `"inset"` of about half the bar width, or put the pivot where two parts overlap with
        `"at": ["objA", "objB", "objB"]` (each entry is a number or an object whose centre supplies that coordinate).
      - Anything without joint data whose pivot you had to guess gets `"estimated": true`. Tell the user about it.
   4. Write the spec. See `examples/turret-bot.json` (explicit coordinates) and `examples/ug-robot.json`
      (centres, ends, overlaps). Field reference:
      - `root`: top object of the robot (it is the chassis)
      - `up`, `front`: axes in the model's own frame, like `"-Y"`
      - `center_on`: the drive wheels. The robot is centred on them, with the ground at their lowest point.
      - `joints[]`, in parent-before-child order. Each joint has:
        - `name`
        - `objects`: the objects that move together
        - `parent`: an earlier joint name, or `chassis`
        - `type`: `revolute`, `wheel` or `prismatic`
        - `axis`: in the model's frame
        - `at`, `end`, `inset`, `limits` (`["lo","hi"]`, in radians or cm; leave empty for free spin), and `estimated`
   5. Run it:
      ```
      blender --background --python scripts/pivots.py -- spec "<model>" "<spec.json>" "<out folder>/<name> pivoted.blend"
      ```
      Add `--no-fbx` to skip the FBX, for example while iterating on a very large model.

4. **Verify.** Each run writes `<out>_pivots.txt` and two renders. Look at both PNGs.
   - In `_pivots.txt`, every wheel, roller and flywheel must say **centre moved ~0 mm** when spun 35°.
     If not, its pivot is off the axle; fix the spec.
   - In `_posed.png`, arms and claws should swing about their joints with no parts flying off.
   - In `_rest.png`, the robot should be upright with its wheels on the ground. If it is on its side, fix `up`.

5. **Colliders** (do this unless the user says not to). Run on each pivoted `.blend`:
   ```
   blender --background --python scripts/colliders.py -- "<out folder>/<name> pivoted.blend"
   ```
   This adds convex `UCX_<part>_NN` collider meshes under each pivot, so they move with their part, then re-saves
   the `.blend` and `.fbx`. Look at `<name> pivoted_colliders.png`: openings such as intakes and U-frames should
   stay open. If the colliders are too coarse, re-run with a higher `--res` (64 to 96). If there are too many, use
   `--min-size 0.03`. In Unity, copy `unity/RobotColliderPostprocessor.cs` from this plugin's repo into
   `Assets/Editor/`. It turns `UCX_` objects into convex MeshColliders on import.

6. **VRS / Virtual FTC folder** (when the robot goes into a VRS sim such as BioBuzz, which imports
   `robotfile.urdf` + `unitycomp_N.stl`, not FBX):
   ```
   blender --background --python scripts/to_vrs.py -- "<name> pivoted.blend" "<out>/vrs/<name>" --name "<name>" [--exclude "obj;PIVOT branch"]
   ```
   This writes one STL per moving body (mm), joint origins in cm (Y up, front +Z), wheel joints with no STL (the
   importer spawns its own wheels), drive motors frontLeft/backLeft/frontRight/backRight (index 0-3), a motor for each
   free joint and a servo for each limited one. Use `--exclude` for game pieces and for sub-assemblies that aren't
   mounted on the robot. To check it, run `pivots.py -- urdf` on the new folder and look at the render.
   For a VRS folder that has joints but no motors, run `python scripts/vrs_motors.py "<folder>"`.
   Rules the BioBuzz importer needs (both scripts follow them, so the folder loads and drives with no hand edits):
   - Drive motor indices: 0 front-left, 1 back-left, 2 front-right, 3 back-right, placed by joint origin
     (+Z is front, +X is the robot's left). Other motors get index 4 and up, 7 motors at most.
   - Right-side drive wheels are powered `"<joint> - 1"`, left-side `"<joint> + 1"`. Otherwise the sides fight
     and the robot only twitches.
   - `ratio` is a plain integer (`"20"`, not `"20:1"`): the importer parses it with int.TryParse.
   - A `<wheel>` never has an empty `type`; unknown wheels get `type="2:0" offset="+/0"` (mecanum).
   - Don't upload `unitycomp_NcmM.stl` colour meshes to the web importer: they make parseURDF throw a
     NullReferenceException. `to_vrs.py` never writes them; `vrs_motors.py` warns when a folder has them.

7. **Report**: list the files, the joints for each robot, and which pivots are estimated. Mention any closed-loop
   joints (a URDF link with two parents): the script keeps the first joint and stores the other in an `extra_joint`
   property on the part.

## Output conventions

- Blender: Z up, metres, front = -Y.
- Every pivot has custom properties `joint`, `joint_type`, `axis` (Blender frame), `limit_lower` and `limit_upper`.
  These export to Unity as FBX user properties.
- FBX: Apply Transform, Y up, -Z forward, so objects come into Unity without the -90° X rotation.
