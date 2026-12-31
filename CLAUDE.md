# Office 3D

A 3D model of an office, made in Blender from Python code. This machine has Blender 5.1.2 and it is already open. People follow the work in that window, so everything you build must appear there.

## The open Blender window

- The window runs every `.py` file that is moved into `~/work/demo/blender-3d/live/inbox`. Write the file somewhere else first, then `mv` it in, so it is never read half written.
- The answer is in `~/work/demo/blender-3d/live/outbox/<name>.py.txt`: `DONE`, or the traceback. Always read it.
- A job may define `steps()`, a generator. One step runs per tick, so people can watch things appear one by one. Yield the pause between two things in seconds (0.1 to 0.4). Build this way whenever you add something. A whole build should take 10 to 40 seconds to watch.
- Everything that moves follows the clock, or it looks jerky: every camera move, every falling piece. Read `time.time()`, put things where they should be at that moment, and yield 0.01. Never move by a fixed amount per step. In the code: `for k in view.clock(seconds)`, then `yield view.FRAME`.
- A job that does not define `steps()` runs at once and blocks the window, so keep it short.
- The job runs inside Blender, with `bpy`. Import the code of this repository from there: put its path in `sys.path` and reload the modules, because the window keeps old ones.
- Never start a second Blender window, never quit this one, and never close its 3D view.
- People may turn the view around or move something by accident. Never read the position of the view, and never trust the objects in the window: rebuild from the code.
- After every change, set the view so that the change is well visible, and move it smoothly by the clock (`view.move`), not with a jump.
- To see what people see, render the scene to a small picture from a camera of your own, or save a screenshot of the window with `bpy.ops.screen.screenshot`. Look at it before you say that you are done.

## Pictures

- Big pictures and the frames of the walk are calculated without a window: `/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P <script>`. Use Cycles on the graphics chip (Metal). When a picture is ready, open it in the live window.
- Small previews first, at most 1280 pixels wide. Large ones only when asked.

## Rules

- The model is made only from code in this repository. No downloaded models or textures.
- Everything people read, on screens, boards, drawings and in the code, is in English.
- The repository is public. Never commit names of buildings, addresses, people, shops, products or prices.
- Answer in short, plain sentences.
