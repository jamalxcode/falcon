# Falcon View

A 30-second film seen through the eyes of an Arabian hunting falcon: off a Bedouin falconer's arm, over the dunes, down onto a houbara bustard, and home again.

**Status: in progress.** The terrain and the flight path are written. The models, picture and sound are still to come.

Everything is meant to be made by the code in `src/`, with no photos, downloaded models, stock sounds or generative video. The idea follows [Squirrel View](https://github.com/Zambrini/squirrel-view-opus-5-6); the code here is written separately.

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
- `src/film.py`: the performance, meaning eye path, gaze, wings, feet, hood, blinks and the houbara's flight

To print the flight path, with Blender 5.3 installed:

```bash
cd src && blender -b --factory-startup --python-expr "import sys,runpy; sys.path.insert(0,'.'); runpy.run_path('film.py', run_name='__main__')"
```

## Notes

- [Design ideas and links](docs/design.md)
- [The conversation behind it](docs/conversation.md)
