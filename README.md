# Falcon View

A 30-second film seen through the eyes of an Arabian hunting falcon: off a Bedouin falconer's arm, over the dunes, down onto a houbara bustard, and home again.

## Falcon v2

[Watch the new 1080p film](https://github.com/jamalxcode/falcon/raw/main/falcon_v2.mp4) · [Small preview](https://github.com/jamalxcode/falcon/raw/main/falcon_v2_preview.mp4) · [All 30 changes and build instructions](falcon_v2/README.md)

The houbara makes a last-second turn. Follow the shadow over the dunes, listen for the return whistle, and watch the falcon transfer its catch to the falconer's hand.

[![The new flight over the dunes](falcon_v2/stills/wing.jpg)](https://github.com/jamalxcode/falcon/raw/main/falcon_v2.mp4)

## Original version

**The film**

- [Download the full film](https://github.com/jamalxcode/falcon/raw/main/falcon_view.mp4) (1920 × 1080, 30 fps, with sound, 71 MB)
- [Download the small preview](https://github.com/jamalxcode/falcon/raw/main/falcon_preview.mp4) (640 × 360, made just before the last fixes to the claws and wing feathers)

| | |
|---|---|
| ![The falconer](docs/stills/falconer.jpg) | ![Along the wing](docs/stills/wing.jpg) |
| ![The catch](docs/stills/catch.jpg) | ![Landing on the cuff](docs/stills/landing.jpg) |

Everything is made by the code in `src/`, with no photos, downloaded models, stock sounds or generative video.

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

## Build

You need Blender 5.3 and ffmpeg. Everything runs in Blender's own Python, so there is nothing else to install.

```bash
./make.sh preview
```

```bash
./make.sh
```

The first makes a 640 × 360 preview. The second makes the 1920 × 1080 film as `falcon_view.mp4`. On an M3 Max the full film took a little over an hour to render.

## Code

- `src/film.py`: the performance, meaning eye path, gaze, wings, feet, hood, blinks and the houbara's flight
- `src/world.py`: dune heights, sun position and maths helpers
- `src/scene.py`: desert, falconer, falcon, houbara, light and camera
- `src/bedouin.py`: the falconer, with his shemagh, agal, thobe, eyes and woven cuff
- `src/face.py`: his face, sculpted from smooth-blended shapes, with stubble and brows
- `src/man.py`: his thobe and the hanging headcloth, draped by cloth simulation
- `src/render.py`: renders the frames
- `src/post.py`: exposure, sun glare, eyelids, tone and grain
- `src/audio.py`: wind, wingbeats, bells, strike and landing, synthesised from the same flight
- `src/bl.py`: Blender helpers for meshes, materials and keyframes

## Inspiration and credits

This film was inspired by **[Squirrel View](https://github.com/Zambrini/squirrel-view-opus-5-6)** by [Zambrini](https://github.com/Zambrini), a 30-second film of an oak wood seen through the eyes of a red squirrel, made with Claude Opus 5.6.

**Watch the squirrel film:** [Daniel Zambrini's post on X](https://x.com/DanielZambrini/status/2135352552531108343)

This film takes from it:

- the idea of a 30-second film through an animal's eyes, with a wide fisheye view
- making everything from code: Python for the models and movement, Blender Cycles for the picture, and synthesised sound
- baking the whole performance first, so that picture and sound follow the same data
- the Blender helper layer: `src/bl.py` closely follows the structure of that project's `src/bl.py`, especially its shader-node helper

The story, flight, desert, falconer, falcon and houbara are this project's own.

## Links

- [This project](https://github.com/jamalxcode/falcon)
- [Squirrel View code](https://github.com/Zambrini/squirrel-view-opus-5-6) and [the squirrel film on X](https://x.com/DanielZambrini/status/2135352552531108343)
- [Blender](https://www.blender.org) and [FFmpeg](https://ffmpeg.org), the tools used

## Notes

- [Design ideas and links](docs/design.md)
- [The conversation behind it](docs/conversation.md)
