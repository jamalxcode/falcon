# Falcon v2

[Download v2 in 1080p](https://github.com/jamalxcode/falcon/raw/main/falcon_v2.mp4) · [Small preview](https://github.com/jamalxcode/falcon/raw/main/falcon_v2_preview.mp4) · [Original film](https://github.com/jamalxcode/falcon/raw/main/falcon_view.mp4)

[Compare both cuts](../README.md#watch-both-films) · [Design notes](../docs/design.md) · [V2 conversation](../docs/conversation.md#falcon-v2)

One sunrise, 30 seconds and a single viewpoint. Look left on the climb, watch the houbara change direction at 18 seconds, then listen for the whistle across the blink on the way home.

| The falconer | The glide |
|---|---|
| ![Falconer after the hood lifts](stills/falconer.jpg) | ![Left wing over the dunes](stills/wing.jpg) |
| **The chase** | **The catch** |
| ![Low pass over the sand](stills/chase.jpg) | ![The talons meet the houbara](stills/catch.jpg) |

## Build

Run these commands from the repository root on an x86-64 Linux workstation. This version was rendered with Blender 4.3.2, Python 3.12 with NumPy, g++ 14 with OpenMP, Embree 4 and FFmpeg with libx264 and AAC. The original Mac build stays in the parent directory. The CPU renderer uses about 8 GiB of scratch disk for a full run. Allow 10 GiB free.

```bash
./falcon_v2/make.sh
```

The build generates the rig and cloth, exports Blender's evaluated geometry for all 900 frames, traces the scene with Embree, synthesizes stereo audio at 48 kHz and encodes the master and preview in the repository root. The preview is downsampled from the master. Lossless intermediate frames stay in the ignored `falcon_v2/build` directory. Rerunning the same command resumes finished frames.

The repository includes a compact 1080p distribution encode (9.8 MB). The default local build puts the higher-bitrate master at the same filename. To also generate the compact encode from the same lossless frames, use `WEB_COPY=1 ./falcon_v2/make.sh`. The smaller copy goes to `falcon_v2/build/web/falcon_v2.mp4`.

For a quick, separate 640 × 360 draft, run `./falcon_v2/make.sh preview`. This rewrites only the v2 preview. Run the full command again to regenerate the v2 master and its preview. The original film and preview stay untouched. Set `BLENDER`, `PYTHON`, `CXX` or `OMP_NUM_THREADS` to override the executables or worker count. The renderer prefers Embree development headers. Without them the fallback assumes the standard x86-64 Embree 4 runtime ABI with a single instance level.

## What changed

### Flight

1. Airspeed and wing load drive independent primary feather flex, flutter and pitch.
2. The primary and secondary vanes vary in length, curvature and tip profile.
3. The wrist and outer wing trail the shoulder with separate delays across 16 ribs.
4. The inner and outer wings use different fold angles in a bank.
5. Twelve tail feathers steer, tuck and spread during the flare.
6. At the low pass the falcon threads between bushes about 1.6 m above the sand.
7. Wingbeat amplitude reaches zero for a full glide during the look across the wing.

See [the performance](src/film.py) and [the bird rigs](src/birds.py).

### Eyes and attention

8. The zoom interpolates magnification in log space and opens with the remaining distance.
9. The image brightens around the houbara while the edges of the view soften.
10. Head roll follows a damped portion of body roll. The gaze crosses the short arc between targets.
11. A translucent third eyelid sweeps across the view during the dive.
12. Focus follows measured distance to the falconer, moving quarry and cuff.
13. Exposure rises as the hood comes off, then settles in daylight.

See [the camera export](src/export.py) and [lens effects](src/render.cpp).

### The hunt

14. The houbara pauses, raises its head and bolts.
15. Distance drives planted footsteps, knee motion, toe lift and sand kicked up at takeoff.
16. A lateral escape precedes the falcon's corrective bank.
17. The hunter intercepts the unaltered flight path of the houbara at 19.4 seconds.
18. The two feet and individual joints close in sequence.
19. A shared action clock gives half-speed contact and preserves the original running time.
20. Loose feathers start at the two contact patches and tumble back under drag.
21. A brief loss of height, deeper wingbeats and a swinging load follow the strike.

### Desert

22. The procedural sand shader breaks up ripples with wind scour, gravel and changes in slope.
23. Animated grains drift over crests and through the low pass with foreground depth testing.
24. Low sun casts the falcon's moving shadow ahead on the outbound flight.
25. A woven tent, dromedary, rug, coffee pot and rocks mark the way home.

See [the camp](src/camp.py), [terrain](src/world.py), [drifting sand](src/dust.py) and [shading](src/shade.hpp).

### Return

26. The falconer has a revised face, stubble, lids, squint, gaze and a small nod on return.
27. The shemagh moves in the breeze, the glove rises and the arm gives under the landing.
28. The free hand supports the houbara as the talons transfer to the woven cuff.
29. Stereo wind, feathers, wingbeats, leather, bells and a two-note recall whistle follow the action.
30. Eye contact leads to the closing hood and a slowing heartbeat.

See [the face](src/face.py), [the falconer](src/bedouin.py) and [sound](src/audio.py).

## Checks and artistic choices

```bash
python3 falcon_v2/src/check.py
blender -b --factory-startup --python-exit-code 1 -P falcon_v2/src/check.py -- --rig
```

The second command runs all 12 checks, including the evaluated wing surfaces and talon contacts. Flight, aerodynamic flex and weight transfer are choreographed. The story retains the original's artistic liberty of carrying a houbara home. A blink hides the shortened journey at 23.2 seconds.

All models, motion, lighting and sound are procedural. The CPU renderer uses its own lighting and materials, so the finish differs from the original Cycles render. See the [original credits and inspiration](../README.md#inspiration-and-credits).
