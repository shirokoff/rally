# Apex Rally – Mountain Stages

![Driving the Ridge Climb stage in the Unreal version](docs/images/hero.jpg)

One gravel rally stage at golden hour, built twice: first in **Unreal Engine 5.8**, then ported to **Godot 4.8** to see how close it could get.

- **The stage:** SS07 Ridge Climb, 6.42 km with 35 corners and 4 jumps, against four rival times
- **The driving:** sim-cade handling with weight, slides and different grip on each surface
- **The damage:** panels dent and tear off, and every hit hurts the part it lands on
- **The rest:** spoken co-driver calls, four cameras with mouse look, keyboard and gamepad, and an engine sound generated live in code

## From reference to game

The game was built to match a set of reference images, all in [`references/`](references). The car, livery, sponsors and drivers in the game are fictional.

| Reference | In the game (Unreal) |
|---|---|
| ![Reference: menu](docs/images/ref_menu.jpg) | ![Unreal: menu](docs/images/unreal_menu.jpg) |
| ![Reference: chase camera](docs/images/ref_chase.jpg) | ![Unreal: chase camera](docs/images/unreal_drive2.jpg) |
| ![Reference: cockpit](docs/images/ref_cockpit.jpg) | ![Unreal: cockpit](docs/images/unreal_cockpit.jpg) |
| ![Reference: high camera](docs/images/ref_high.jpg) | ![Unreal: high camera](docs/images/unreal_high.jpg) |
| ![Reference: car](docs/images/ref_car.jpg) | ![Unreal: car](docs/images/unreal_side.jpg) |

<details>
<summary>More reference views</summary>

![Reference sheet with six more views](docs/images/ref_sheet.jpg)

</details>

## Unreal and Godot side by side

| Unreal Engine 5.8 | Godot 4.8 |
|---|---|
| ![Unreal: menu](docs/images/unreal_menu.jpg) | ![Godot: menu](docs/images/godot_menu.jpg) |
| ![Unreal: chase camera](docs/images/unreal_drive2.jpg) | ![Godot: chase camera](docs/images/godot_drive2.jpg) |
| ![Unreal: high camera](docs/images/unreal_high.jpg) | ![Godot: high camera](docs/images/godot_high.jpg) |
| ![Unreal: cockpit](docs/images/unreal_cockpit.jpg) | ![Godot: cockpit](docs/images/godot_cockpit.jpg) |
| ![Unreal: puddle reflections](docs/images/unreal_puddle.jpg) | ![Godot: puddle reflections](docs/images/godot_puddle.jpg) |

### How they compare

Release builds on an Apple M5 Pro Mac at 2560×1440, measured on 25 December 2026.

|  | Unreal Engine 5.8 | Godot 4.8 |
|---|---|---|
| **App size** | 931 MB | **477 MB** |
| **Memory in use** | 7.7–10 GB | **4.1–4.4 GB** |
| **Start to menu** (after the first launch) | 3.2 s | 3.3 s |
| **Ultra**, chase camera, parked | 40–41 fps | **50–51 fps** |
| **Ultra**, cockpit, parked | 42 fps | 43 fps |
| **Ultra**, driving on autopilot | 40 fps | 40 fps |
| **Balanced**, parked | 59–62 fps | about 65–67 fps ¹ |
| **Fast**, parked | 79–84 fps | about 103–109 fps ¹ |
| **Handheld**, parked | 80–84 fps | about 98–104 fps ¹ |
| **Autopilot stage time** | 247.08 s | 246.93 s |

¹ Godot stayed locked to the display's 60 fps, so these come from drawing frames without showing them. That skips some work and flatters Godot a little.

| How it works | Unreal Engine 5.8 | Godot 4.8 |
|---|---|---|
| **Distant detail** | Nanite, plus baked flat cards for far trees | Hand-made detail levels and the same flat cards |
| **Bounced light** | Lumen on Ultra and Balanced | Baked sky and bounce light maps, plus ambient occlusion |
| **Shadows** | Virtual shadow maps | Cascaded shadow map up to 4096 px, baked shade far away |
| **Upscaling** | TSR | FSR 2 |
| **Physics** | The same car model in C++, 120 steps a second | The car model ported to GDScript |
| **Where it wins** | Lighting and foliage | Size, memory, and speed when the view is simple |
| **Where it falls short** | Large builds, high memory use | Bluer puddles, a brighter cockpit, flatter forest shade |

## Controls

| | Keyboard | Gamepad |
|---|---|---|
| Throttle / brake (reverse when stopped) | W / S or arrows | RT / LT |
| Steer | A / D or arrows | left stick |
| Handbrake | Space | B |
| Camera (chase, high, cockpit, bonnet) | C | Y |
| Back on the road (+5 s) | R | View |
| Auto / manual gears, shift | T, Q / E | LB / RB |
| Look around (glides back once you drive) | mouse, wheel zooms | right stick |
| Look back / hide HUD / pause | B / H / Esc | press right stick / - / Menu |

**Damage:** hits dent panels and tear off bumpers, doors, bonnet, wing and mirrors, and hurt the part they land on: radiator (then the engine cooks), steering, suspension, gearbox, brakes, tyres. Only a huge impact ends the run. Fences, signs and tape posts fly.

## Getting it running

This repository holds the code, build scripts, settings and reference images. The art (about 5 GB with its sources) is **not included**, so a fresh copy won't run until it has been rebuilt. The scripts were written on one Mac, and a full rebuild from a fresh copy hasn't been tested.

1. Install Unreal Engine 5.8, Blender, Python 3 and, for the port, Godot 4.8.
2. Run `Tools/fetch_assets.py` to download the Poly Haven scans, and copy the fonts from `Content/StageData/Fonts` to `SourceAssets/fonts`.
3. Run the content scripts in the order given in the [development notes](docs/DEVELOPMENT.md), ending with `Tools/world.sh`.
4. Open `ApexRally.uproject` and press Play, or run `Tools/package.sh` to build `Dist/Shipping/ApexRally.app`.
5. For Godot, run `godot/tools/prep.py` after step 3, then see the [Godot notes](godot/README.md).

## What's where

| Folder | Contents |
|---|---|
| `Source/` | Unreal game code: car, physics, damage, stage, effects, sound, HUD |
| `Tools/` | Scripts that make the stage, car, trees and textures, and build, test and film the game |
| `godot/` | The Godot port |
| `Art/` | The hand-placed mud flaps |
| `references/` | The images the game was built to match |
| [`PROMPT.md`](PROMPT.md) | A prompt for having an AI agent build a similar game |
| [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md) | Tuning, rebuilding, packaging, trailers and Steam Deck |

## Credits

Plants, rocks, ground textures and skies come from [Poly Haven](https://polyhaven.com) (CC0). The font is Barlow (SIL Open Font License). Built with [Claude Code](https://claude.com/claude-code).
