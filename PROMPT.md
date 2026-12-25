# Prompt for building a similar game

Give this to another agent, with the `references/` folder copied into its new, empty project.

```text
You are building a rally game in Unreal Engine, from an empty project to a
finished, packaged game. Use the Unreal Engine already installed on this
machine. Blender is also installed locally, and you can use it whenever you
need it, for example to model the car, cockpit, trees and props, or to bake
textures. You can run it from the command line without opening its window.

Start by looking at every image in the references folder. They define how the
game should look, and your goal is to get as close to them as possible. Then
ask me any questions that would change what you build, including my target fps
and resolution. After that, work through to the end on your own.

The game
Build one point-to-point gravel stage with a timer, co-driver calls, a menu,
restart and reset-to-road. The driving should be sim-cade: believable weight
and slides, but forgiving. Tune it for keyboard first, then gamepad. Damage
must be visible and felt: panels dent, parts come off, and handling or engine
power gets worse, but a normal crash must still let me finish the stage. Above
all, make it fun.

The look
Match the references for lighting, foliage, post effects, HUD and cockpit. Give
the gravel road ruts, loose stones and visible relief, and keep the ground
crisp near the camera. Create the car yourself, with fictional branding. Do not
use real makes, sponsors or driver names.

Performance
Offer quality presets. Use levels of detail and impostors for distant objects,
especially trees. Transitions between them must be dithered, cheap and free of
visible popping. Grass must be fully grown before the picture fades in, both at
the start and after a reset.

How to work
1. Early on, build a scripted test mode that can drive the stage by itself,
   take screenshots and measure fps.
2. Compare your screenshots with the references side by side, and fix the
   biggest difference first. Pay special attention to foliage, post effects and
   the cockpit.
3. Measure fps before and after each optimization, and drop any that gain
   nothing.
4. Test the packaged app at full resolution, not only in the editor.
5. If I ask for something that would cause more problems than it solves, say so.
6. Report honestly what you tested, what you did not, and what still falls
   short.

You are done when
- A packaged Shipping build launches repeatedly without crashes or engine
  warnings, and a full stage can be driven to the finish in it.
- The game holds the agreed fps at the agreed resolution.
- There is a trailer of about 50 seconds made from real in-game footage.
- A short README covers the controls, how to rebuild, and where to tune the
  handling.
```
