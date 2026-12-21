# Homage · Tank 07

[Tank study](Tank07.png) · [In Homage](InSitu.png) · [Blender scene](Homage07.blend)

Built with [Bob 0.1.10](https://github.com/Bndrwe/bob/releases/tag/v0.1.10) in Ubuntu WSL and Blender 5.3.1 on Windows. From this directory, with Bob on the Linux PATH, run

```sh
bob eval --scene Tank07.pipe --out Tank07.glb --render Tank07.png
```

Keep `--scene` to export all 21 meshes. From this directory in PowerShell, rebuild the comparison with

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' --background --factory-startup -t 6 --python-exit-code 1 --python scene.py
```

The script opens the original Homage study, hides its first rooftop tank, checks the imported dimensions and saves a separate scene. The GLB includes a camera and light that the Blender script discards. The model has 18,252 triangles and overlapping trim. For gameplay, use a separate smooth cylinder collider and budget the trim before placing repeated copies.
