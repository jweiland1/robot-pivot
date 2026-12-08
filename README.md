# robot-pivots

A Claude skill (packaged as a Claude Code plugin) that prepares robot 3D models for Unity robot simulators such as VRS / Virtual FTC:

- **Pivot points and joints.** Every moving part (wheels, rollers, flywheels, turrets, lifts, arms, claws) gets its origin on its hinge or slide axis. Parts are parented in joint order: chassis → lift → arm → claw.
- **Colliders.** Convex `UCX_` collider meshes are attached to each moving part. Openings such as intakes and U-shaped frames stay open.
- **VRS / Virtual FTC export.** It converts any pivoted robot into a `robotfile.urdf` + `unitycomp_N.stl` folder with drive and mechanism motors, ready for the VRS robot importer (for example BioBuzz). `vrs_motors.py` adds motors to a VRS folder that has none.
- **Unity-ready output.** You get a new `.blend` and a `.fbx` (Apply Transform, Y up). Your source files are never modified.

Ask Claude something like *"add pivots, joints and colliders to the robots in D:\robots"*.

## Install

You need [Claude Code](https://claude.com/claude-code) and **Blender 4.x** (free, from blender.org). Blender does not have to be on your PATH; Claude finds it in the default install folder.

In Claude Code:

```
/plugin marketplace add jweiland1/robot-pivot
/plugin install robot-pivots@robot-pivots
```

To use it without the plugin system, copy `skills/robot-pivots/` into `~/.claude/skills/`.

### Unity

Copy `unity/RobotColliderPostprocessor.cs` into your project's `Assets/Editor/` folder. When you import a robot `.fbx`, every `UCX_*` object becomes a convex MeshCollider with no renderer.

## What it handles

| Input | How joints are found |
|---|---|
| Folder (or zip) with `robotfile.urdf` + `unitycomp_N.stl` (VRS / Fusion 360 "Unity exporter") | Read from the URDF |
| `.blend`, `.fbx`, `.glb`, `.obj` | Claude inspects the model and writes a small `spec.json` (examples in `skills/robot-pivots/examples/`) |

Every run also writes previews you can check: `_rest.png`, a `_posed.png` with every joint turned 35° or slid 5 cm, `_colliders.png`, and a `_pivots.txt` report. In the report, wheels and rollers should read "centre moved 0.0 mm".

## Running the scripts yourself

```
blender --background --python skills/robot-pivots/scripts/inspect_model.py -- "robot.fbx"
blender --background --python skills/robot-pivots/scripts/pivots.py -- urdf "robot folder" "out/robot pivoted.blend"
blender --background --python skills/robot-pivots/scripts/pivots.py -- spec "robot.fbx" "spec.json" "out/robot pivoted.blend"
blender --background --python skills/robot-pivots/scripts/colliders.py -- "out/robot pivoted.blend"
blender --background --python skills/robot-pivots/scripts/to_vrs.py -- "out/robot pivoted.blend" "out/vrs/robot" --name "robot"
python skills/robot-pivots/scripts/vrs_motors.py "existing VRS folder"
```

See [`skills/robot-pivots/SKILL.md`](skills/robot-pivots/SKILL.md) for the spec format.

## Conventions

- Blender output: Z up, metres, front = -Y.
- Each pivot carries the custom properties `joint`, `joint_type` (`revolute`, `wheel`, `prismatic`), `axis`, `limit_lower` and `limit_upper`. These come through to Unity as FBX user properties.
- These are parented pivots, not an armature. A Unity robot importer expects one GameObject per moving part.
