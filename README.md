# Apex Rally – Mountain Stages

One gravel stage, SS07 Ridge Climb (6.42 km, 35 corners, 4 jumps), built for Unreal Engine 5.8.

**Play:** open `Dist/Shipping/ApexRally.app`, or run `Tools/play.sh`, or open `ApexRally.uproject` and press Play.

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

**Tuning:** all handling numbers are in `FRallyTune` (`Source/ApexRally/RallySim.h`), keyboard feel in `FRallyKeys` (`RallyDriver.h`). `Tools/simtest.sh` drives the whole stage offline in seconds, with the autopilot and with on/off keys.

**Rebuilding content:** `Tools/gen_stage.py` (road, terrain, scatter; rerun `make_voice.py` and `simtest.sh` after changing the route), `make_car.py` + `make_livery.py`, `make_cockpit_tex.py`, `make_props.py`, `make_trees.py` (spruces), `prep_nature.py`, `pack_textures.py`, then `Tools/world.sh`.
**Automated runs:** `Tools/shots.sh "wait 8;shot menu;demo 0.95;go 400 25;wait 4;shot chase;quit"` saves to `Saved/Shots`.

Assets: Poly Haven (CC0), Barlow font (OFL). Car, livery, brands and driver names are original or fictional.

**Packaging:** `Tools/package.sh` rebuilds `Dist/Shipping/ApexRally.app` as a Shipping build (`Tools/package.sh Development Dist/Dev` for one with a log). Scripted runs write their results to `Saved/run.txt`.

**Mud flaps:** move them in `Art/mudflaps.blend` (left side; the right mirrors), then run `make_car.py` and `Tools/world.sh mesh,mat,level`.

**Judging the picture:** `Tools/gshots.sh out.png` takes a fixed set of shots, `Tools/fps.sh "gfx 1;"` benchmarks four stretches at 1440p (gfx 0 fast, 1 balanced, 2 ultra).

## Fir detail levels
Trees beside the road: detailed model, middle model from about 22-28 m, flat card from about 55-93 m. Other trees: light model, then card. All switches are dithered (`fade()` in `Tools/ue_build.py`, distances in `MID0/FAR0`). Cards are baked by `Tools/make_impostors.py`; run it after `Tools/make_trees.py`, then `Tools/world.sh tex,mesh,mat,level`. `RALLY_INSTANT=1` builds without the near fade, to measure what it costs.

## Road textures
`Tools/make_road_tex.py` builds the packed gravel from the rocky_trail scan.

## Trailer
`Tools/.venv/bin/python Tools/trailer.py record`, then `sound`, then `cut` (about 20 minutes and 21 GB of temporary frames in `Saved/Movie`). The result is in `Saved/Trailer`.

The 34 s highlight film with music: `Tools/highlight_music.py`, then `Tools/highlight.py record`, `sound`, `cut`. The shot list is at the top of `highlight.py`; `record k` redoes one shot. Its cameras are script commands: `rig` (on the car), `drone` (along the road), `tv` (trackside), `slow` (slow motion).

**Smoothness:** physics runs in fixed 1/120 s steps on its own thread. `ARallyCar::SmoothPhysics` keeps the picture just over one frame behind it, so the car is always blended between two steps (`rally.OldInterp 1` shows the judder without it). `LookLag` in `RallyCar.h` sets how heavy the mouse camera feels. Script commands `trace 1` / `trace 0` record car and camera per frame to `Saved/trace.csv`; `look yaw pitch zoom` moves the view.

## Steam Deck
Unreal can't build for Windows or Linux on a Mac, so the Deck version is made on another computer.

**Windows PC (recommended):**
1. Install Unreal Engine 5.8 from the Epic Games Launcher, and Visual Studio 2022 or newer with the "Game development with C++" workload. Allow about 150 GB of free disk space.
2. Unzip the project to a short path such as `C:\ApexRally` and run `Tools\package_deck.bat`. The first run compiles all shaders and can take an hour or more.
3. The game is in `Dist\SteamDeck\Windows`.

**Linux PC:** `Tools/package_deck.sh /path/to/UnrealEngine` makes a native version in `Dist/SteamDeck/Linux`.

**On the Deck:**
1. In Desktop Mode, copy the folder over (USB stick, SD card or network).
2. In Steam choose Games > Add a Non-Steam Game > Browse and pick `ApexRally.exe` (or `ApexRally.sh` for Linux).
3. For the Windows version: right-click the game > Properties > Compatibility > force the newest Proton.
4. Go back to Gaming Mode and start it. If the buttons do nothing, choose the "Gamepad" controller layout.

The game detects the Deck, picks the HANDHELD graphics preset and shows gamepad prompts. To see the same on a PC, start it with `-deck`. None of this has run on a real Deck yet; expect stutter the first time through a stage while shaders compile.
