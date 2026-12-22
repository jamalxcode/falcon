# Falcon View

A Bedouin falconer lifts the leather hood. For the next 30 seconds you see through the eyes of an Arabian falcon as it leaves the glove, hunts a houbara bustard over the dunes and flies home.

## Watch both films

| [Falcon View · Original](https://github.com/jamalxcode/falcon/raw/main/falcon_view.mp4) | [Falcon v2 · Second cut](https://github.com/jamalxcode/falcon/raw/main/falcon_v2.mp4) |
| --- | --- |
| [![Original view across the falcon's left wing](docs/stills/wing.jpg)](https://github.com/jamalxcode/falcon/raw/main/falcon_view.mp4) | [![The same glance during the glide in v2](falcon_v2/stills/wing.jpg)](https://github.com/jamalxcode/falcon/raw/main/falcon_v2.mp4) |
| [Download the original in 1080p · 74.1 MB](https://github.com/jamalxcode/falcon/raw/main/falcon_view.mp4) | [Download v2 in 1080p · 9.8 MB](https://github.com/jamalxcode/falcon/raw/main/falcon_v2.mp4) |
| [Original preview · 640 × 360 · 10.2 MB](https://github.com/jamalxcode/falcon/raw/main/falcon_preview.mp4) | [V2 preview · 640 × 360 · 3.2 MB](https://github.com/jamalxcode/falcon/raw/main/falcon_v2_preview.mp4) |

Both full films run for **30 seconds at 1920 × 1080, 30 fps**, with 48 kHz stereo sound. Select a still or a download link to open the MP4.

For a fair comparison, use the two 1080p files. The original preview predates the final claw and feather fixes. The v2 preview comes from the finished v2 master. GitHub hosts a compact 1080p copy of v2. The [v2 build](falcon_v2/README.md#build) produces the higher-bitrate master.

[Design notes](docs/design.md) · [Project conversation](docs/conversation.md) · [All 30 v2 changes](falcon_v2/README.md#what-changed)

## What to look for

At **10 seconds**, look along the left wing. In v2 the falcon stops flapping and glides. At **18 seconds**, the houbara cuts left. Watch the falcon's shadow as it banks to follow.

| Moment | Original | V2 |
| --- | --- | --- |
| First look | ![Original falconer in the desert](docs/stills/falconer.jpg) | ![V2 falconer making eye contact](falcon_v2/stills/falconer.jpg) |
| Contact at 19.4 s | ![Original catch](docs/stills/catch.jpg) | ![V2 talons closing as feathers lift from the houbara](falcon_v2/stills/catch.jpg) |

Listen for the two-note whistle around **23.2 seconds** in v2. It bridges the blink that shortens the flight home. As the falcon lands, the falconer supports the catch with his free hand and the feet settle on the woven cuff.

## Rebuild a film

Both versions generate the landscape, characters, feathers, animation and sound from code. Run the command for the version you want from the repository root. Each build writes to its own video filenames.

| Version | Full render | Quick preview | Setup |
| --- | --- | --- | --- |
| Original | `./make.sh` | `./make.sh preview` | zsh, Blender 5.3 with Cycles and Metal, FFmpeg |
| V2 | `./falcon_v2/make.sh` | `./falcon_v2/make.sh preview` | x86-64 Linux, Blender, Python with NumPy, C++17, OpenMP, Embree 4 and FFmpeg. [Build and test instructions](falcon_v2/README.md) |

The original took a little over an hour to render on an M3 Max. V2 uses Blender for geometry and animation, then a CPU ray tracer for lighting, materials and camera effects.

### Source guide

| Component | Original | V2 |
| --- | --- | --- |
| Flight and gaze | [Timeline](src/film.py) | [Timeline](falcon_v2/src/film.py) · [Bird rigs](falcon_v2/src/birds.py) |
| Desert | [Terrain](src/world.py) · [Scene](src/scene.py) | [Terrain](falcon_v2/src/world.py) · [Camp](falcon_v2/src/camp.py) · [Windblown sand](falcon_v2/src/dust.py) |
| Falconer | [Character](src/bedouin.py) · [Face](src/face.py) · [Cloth](src/man.py) | [Character and handover](falcon_v2/src/bedouin.py) · [Face](falcon_v2/src/face.py) · [Cloth](falcon_v2/src/man.py) |
| Picture | [Blender helpers](src/bl.py) · [Cycles](src/render.py) · [Post](src/post.py) | [Blender export](falcon_v2/src/export.py) · [Ray tracer](falcon_v2/src/render.cpp) · [Shading](falcon_v2/src/shade.hpp) |
| Sound | [Original mix](src/audio.py) | [V2 stereo mix](falcon_v2/src/audio.py) |
| Checks | [Flight diagnostics](src/film.py) | [Flight and rig checks](falcon_v2/src/check.py) |

## Inspiration and credits

Daniel Zambrini's [Squirrel View](https://github.com/Zambrini/squirrel-view-opus-5-6), made with Claude Opus 5.6, follows a red squirrel through an oak wood. [Watch his film on X](https://x.com/DanielZambrini/status/2135352552531108343).

The 30-second animal viewpoint, wide lens, procedural models and shared animation and sound timeline came from that project. The original [Blender helpers](src/bl.py) closely follow its shader-node helper structure. The story, flight, desert, falconer, falcon and houbara belong to Falcon View.

[Project repository](https://github.com/jamalxcode/falcon) · [Blender](https://www.blender.org) · [FFmpeg](https://ffmpeg.org)
