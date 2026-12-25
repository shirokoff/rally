# Apex Rally, Godot 4.8 port

Open this folder in Godot 4.8 and press Play, or run
`/Applications/Godot.app/Contents/MacOS/Godot --path godot` from the project root.

- `scripts/` game code, `shaders/` materials and image processing, `data/` stage data converted from the Unreal project
- `tools/check.sh` finds script errors, `tools/refs.sh` takes the comparison shots, `tools/cmp.py` puts them beside the Unreal ones
- `tools/simtest.gd` drives the stage without graphics and prints the time
- `tools/comparison.jpg` Unreal on the left, Godot on the right

Puddles (`shaders/puddles.gdshader`) trace reflections on Ultra and Balanced; Fast and Handheld reflect only the sky.
