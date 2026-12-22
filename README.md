# Falcon View

A 30-second film seen through the eyes of an Arabian hunting falcon: off a Bedouin falconer's arm, over the dunes, down onto a houbara bustard, and home again.

**Status: in progress.** The terrain, the flight path and a first falconer are written. The other models, picture and sound are still to come.

Everything is meant to be made by the code in `src/`, with no photos, downloaded models, stock sounds or generative video.

## What happens

| Time (s) | |
|---|---|
| 0.0 | Darkness under the leather hood, then it lifts on a desert sunrise |
| 2.5 | A look round at the falconer |
| 5.0 | Launch, and the climb over the dunes |
| 12.6 | The falcon's sight narrows on a distant houbara |
| 14.5 | The dive |
| 19.4 | The catch, without gore |
| 23.2 | A blink, and the falconer is in sight |
| 27.9 | Landing on the arm |
| 29.0 | The hood comes down |

## Code

- `src/world.py`: dune heights, sun position and maths helpers
- `src/bl.py`: Blender helpers for meshes, materials and keyframes
- `src/man.py`: the falconer, with clothing draped by cloth simulation
- `src/film.py`: the performance, meaning eye path, gaze, wings, feet, hood, blinks and the houbara's flight

To print the flight path, with Blender 5.3 installed:

```bash
cd src && blender -b --factory-startup --python-expr "import sys,runpy; sys.path.insert(0,'.'); runpy.run_path('film.py', run_name='__main__')"
```

## Inspiration and credits

This film was inspired by **[Squirrel View](https://github.com/Zambrini/squirrel-view-opus-5-6)** by [Zambrini](https://github.com/Zambrini), a 30-second film of an oak wood seen through the eyes of a red squirrel, made with Claude Opus 5.6. It takes from it:

- the idea of a 30-second film through an animal's eyes, with a wide fisheye view
- making everything from code: Python for the models and movement, Blender Cycles for the picture, and synthesised sound
- baking the whole performance first, so that picture and sound follow the same data
- the Blender helper layer: `src/bl.py` closely follows the structure of that project's `src/bl.py`, especially its shader-node helper

The story, flight, desert, falconer, falcon and houbara are this project's own.

## Notes

- [Design ideas and links](docs/design.md)
- [The conversation behind it](docs/conversation.md)
