# Designing Falcon View

[Original film](https://github.com/jamalxcode/falcon/raw/main/falcon_view.mp4) · [Falcon v2](https://github.com/jamalxcode/falcon/raw/main/falcon_v2.mp4) · [Compare the films](../README.md#watch-both-films) · [Project conversation](conversation.md)

## The brief

Tell a complete hunt in 30 seconds without leaving the falcon's point of view. An outside camera and a mix of viewpoints came up in the [first conversation](conversation.md#original-film). The choice was to stay with the bird, from the first light under the leather hood to the last heartbeat as the hood closes.

That leaves a visual problem. How do you show the shape of a falcon when the audience is looking through its eyes? The glance along the left wing gives a sense of scale. In the second cut the low sun also throws a silhouette across the sand, so the viewer can see the whole bird bank.

| The original return | The v2 chase |
| --- | --- |
| [![The original falcon approaching the woven cuff](stills/landing.jpg)](https://github.com/jamalxcode/falcon/raw/main/falcon_view.mp4) | [![The v2 falcon's shadow in the chase across the dunes](../falcon_v2/stills/chase.jpg)](https://github.com/jamalxcode/falcon/raw/main/falcon_v2.mp4) |

## The two cuts

Both films run for 900 frames at 30 fps. Launch, contact, the blink on the way home and touchdown keep the same timing. The table gives approximate viewing times, so you can compare the same moment in each cut.

| Time | Original idea | What changes in v2 |
| --- | --- | --- |
| 0 to 5 s | A leather hood, or burqa, lifts over the dunes. The bird looks back at the falconer. | The view briefly brightens as the eyes adjust. A woven tent, dromedary and rocks give the viewer a place to recognize on the return. |
| 5 to 12 s | The bird climbs and looks along a continuous wing built on 16 ribs. | Wrist and outer feathers follow the shoulder with a short delay. The wingbeats stop from about 9.8 to 11.2 seconds. |
| 12 to 16 s | A narrow field of view picks out a houbara bustard. | The bird pauses and raises its head. The view widens in stages so its movement stays visible against the sand. |
| 16 to 19 s | The falcon dives and closes the gap. | The houbara runs, takes off and breaks left. A translucent eyelid sweeps past as the falcon skims about 1.6 metres above the ground and corrects its bank. |
| 19.4 s | The talons close around the houbara. The catch stays free of gore. | The falcon meets the moving prey at frame 582, counting from zero. The feet close in sequence. Loose feathers lift from the contact points. |
| 20 to 24 s | A blink at 23.2 seconds hides a jump forward on the way home. | The load swings as the bird regains height. A two-note recall whistle starts before the blink and finishes after it. |
| 24 to 28 s | The falcon returns to the woven cuff, or mangalah, at 27.9 seconds. | The falconer reaches under the houbara. The feet release in turn and grip the cuff as his arm gives under the landing. |
| 28 to 30 s | The bird looks up and the hood closes. | The falconer looks back. The wind fades and the last heartbeat slows. |

## How the catch works

The original [scene](../src/scene.py) eased the houbara towards the feet just before contact. V2 keeps the houbara on its own path and adjusts the falcon's approach. That small change matters most in slow motion. The bird can still appear to get away right up to the strike.

The [v2 timeline](../falcon_v2/src/film.py) separates viewing time from action time. Action runs at half speed for about a third of a second around contact. The surrounding flight makes up the time, keeping the film at 30 seconds. The [soundtrack](../falcon_v2/src/audio.py) follows the same timing for wingbeats, the strike and the landing.

## Characters and landscape

The falconer wears a red-and-white shemagh, black agal, olive thobe and leather glove. A reference photograph informed the clothing. The face is an original model. V2 adds moving lids, a squint, a small nod and movement in the hanging cloth.

The falcon's wings are brown with tawny edges above and cream with brown spots below. A glimpse of the beak, yellow feet, leather jesses and bells helps orient the viewer. The [v2 rig](../falcon_v2/src/birds.py) varies the outer feathers and fans the tail during braking. Wind-scoured sand, gravel, bushes and [drifting grains](../falcon_v2/src/dust.py) make the low pass easier to judge.

## Production

| | Original | Falcon v2 |
| --- | --- | --- |
| Geometry and animation | Blender 5.3 | Blender 4.3.2 and a frame-by-frame geometry export |
| Picture | Cycles with Metal on a Mac | C++ CPU ray tracer using Embree 4 on Linux |
| Audio | Synthesized wind, wingbeats, bells and impacts | Stereo mix with head-relative movement, feather sounds, leather creaks, whistle and heartbeat |
| Repository film | [falcon_view.mp4](https://github.com/jamalxcode/falcon/raw/main/falcon_view.mp4) | [falcon_v2.mp4](https://github.com/jamalxcode/falcon/raw/main/falcon_v2.mp4) |
| Build | [Original script](../make.sh) | [V2 setup, tests and all 30 changes](../falcon_v2/README.md) |

The v2 renderer has its own lighting and materials. Its 9.8 MB distribution file and the 33.5 MB higher-bitrate master come from the same 1080p frames. The original 74.1 MB movie remains in the repository.

## Artistic liberties

Carrying the houbara home is a storytelling choice. The quarry would be too heavy for this return flight. The wings sit farther forward so they enter the frame, and the zoom and selective focus dramatize the falcon's attention. The flight and feather motion are choreographed.

## References

Daniel Zambrini's [Squirrel View](https://github.com/Zambrini/squirrel-view-opus-5-6) inspired the viewpoint and procedural approach. [Watch the squirrel film on X](https://x.com/DanielZambrini/status/2135352552531108343) or see the [full credits](../README.md#inspiration-and-credits).

[Blender](https://www.blender.org) · [FFmpeg](https://ffmpeg.org)
