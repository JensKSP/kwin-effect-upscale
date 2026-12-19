<!--
SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Testing games with KWin Upscale

[Overview](../README.md) · [Player's guide](user-guide.md) ·
[Report a game](../CONTRIBUTING.md#application-entries) ·
[Validation requirements](upscaling.md#validation-requirements)

Record the game's display path and the image it actually supplied. For a
baseline, [turn off the effect and proxy](user-guide.md#turn-it-off), log
back in and restore the game's usual resolution. A game can remember a
smaller resolution from a previous run. For the second run, re-enable the
effect and your chosen proxy setting, then log back in. Compare the same
scene at the same in-game render scale. Check image quality, pointer
alignment and coverage of the display alongside frame rates.

## Measured

SuperTuxKart was tested on an NVIDIA workstation with a 3840 × 2160 output at
240 Hz, Wayland, KWin 6.3.6 and effect build
`0.1.0+git20260920.5666b9422b`. The machine was otherwise idle at a load of
0.23. Each row contains 30 samples taken over 60 seconds after a 10-second
warm-up.

| Preset | Game renders at | Upscaled | Game's own frames | Presented |
| --- | --- | --- | ---: | ---: |
| native | 3840 × 2160 | no | 491.8/s | 236.8/s |
| quality | 2560 × 1440 | yes | 834.7/s | 237.1/s |
| performance | 1920 × 1080 | yes | 919.1/s | 237.3/s |

The screen presented about 237 frames a second in every run. The game itself
produced more frames as the render resolution fell.

At `performance`, SuperTuxKart produced **1.87 times as many frames** as at
native resolution while KWin still filled the same 4K display.

Three runs taken hours apart on different builds agreed within a few per cent.
The table shows frames produced per second on this machine.

| Run | Native | Quality | Performance |
| --- | ---: | ---: | ---: |
| 1 | 492.6 | 833.3 | 949.4 |
| 2 | 489.6 | 835.2 | 917.6 |
| 3 | 491.8 | 834.7 | 919.1 |

Quality rendered 44% of the native pixel count and gained about 70% in frame
production. Performance rendered 25% of the pixels and gained about 87%.
The smaller second gain suggests another bottleneck on this setup.

Extreme Tux Racer supplied the same three sizes through Xwayland. KWin
upscaled both smaller images. The game's 60 FPS cap kept its frame rate at
59.8/s in every run.

Neither benchmark measured power consumption or image quality. Active
upscaling also prevents direct scanout, so KWin has to composite frames
even if the game could otherwise bypass composition.

## Steam and game compatibility

Launching a game from Steam tells you little about its display path. Check
the [on-screen display](user-guide.md#read-the-display) to see whether it
reached KWin as a Wayland or X11 client. Bundled libraries can change which
backends a particular build offers. Test the actual version you play.

On Linux the X11 proxy can identify Wine or Proton clients by prefix and
Windows program. Wreckfest through Proton ran at 2560 × 1440 on a 3840 × 2160
output with KWin 6.3.6 on 2026-10-03. Check input behaviour for each game,
including the edges and corners of its menu. See
[the Xwayland path](user-guide.md#games-running-through-xwayland) and the
[profile catalogue](../src/plugins/upscale/kwinupscalerc).

## Applications used for development and testing

A useful test application can run fullscreen, can render below the physical
output resolution, and lets us identify which display path it takes.

Debian's SDL2 provides a Wayland backend, so applications linked against the
system SDL2 can often be sent through either backend using `SDL_VIDEODRIVER`.
Applications that bundle their own SDL2 — as many Steam titles do — remain
limited by the backends in that bundled copy.

Extreme Tux Racer and SuperTuxKart are used for resolution-request testing
and ship with measured profiles. The other entries below are candidates and
test tools whose compatibility needs individual verification.

| Application | Where it comes from | Display path | Graphics API |
| --- | --- | --- | --- |
| Extreme Tux Racer | `extremetuxracer` | X11 through Xwayland only (SFML) | OpenGL |
| SuperTuxKart | `supertuxkart` | either | OpenGL or Vulkan |
| Taisei | `taisei` | either | OpenGL |
| 0 A.D. | `0ad` | either | Vulkan or OpenGL |
| OpenArena on ioquake3 | `openarena`, `ioquake3` | either | OpenGL |
| Warzone 2100 | `warzone2100` | either | OpenGL |
| Unvanquished | own launcher, or Flathub | Wayland without a switch (SDL 3) | OpenGL |
| Veloren | Airshipper, or Flathub | Wayland without a switch (winit) | Vulkan, through wgpu |

To test the Wayland backend with an explicit size, try this command. On a
4K screen, a 1280 × 720 buffer needs 3× scaling. Choose **Nearest neighbor**
for that case, as FSR and NVIDIA Image Scaling support at most 2×.

```bash
SDL_VIDEODRIVER=wayland supertuxkart --fullscreen --screensize=1280x720
```

0 A.D. is interesting because Alpha 27 can render through Vulkan and includes
its own FSR implementation, allowing the same scene to be compared with this
effect. Veloren is a useful native Wayland plus Vulkan candidate and also has
an internal render scale.

Left 4 Dead 2 is the native Source engine title this effect's X11 path was
developed against, launched normally from Steam through pressure-vessel. Its
window identifies itself as `hl2_linux`, the binary shared by Source games.
The shipped profile matches the window and the game directory together
using `Left 4 Dead 2/hl2_linux`. For a match inside pressure-vessel, check
that KWin resolves the program path.
That step still needs confirmation.
Source takes its fullscreen size from the window manager and never asks
Xwayland for a mode, which is the case the effect has to present and map
pointer input for itself.

Project Zomboid is not open source, but it has been useful for observing an
X11/Xwayland game path. Its LWJGL 2 compatibility layer pins GLFW to X11 unless
the system property `zomboid.wayland=1` is set, even though the bundled GLFW
contains both backends. In the observed session, the process mapped `libX11` and
`libGLX`. Its log showed the XRandR mode request that Xwayland then emulated.

To check the display path, see whether the process has
`libwayland-client` mapped and whether its window appears in Xwayland's window
tree.

## Inspiration and references

These projects informed the choice of filters and the design of the plugin.

- [gamescope](https://github.com/ValveSoftware/gamescope) demonstrates
  compositor-level game scaling with separate handling of overlays, sharpening
  and output colour management. Its FSR, NIS, SGSR and pixel-filter paths are
  important references for this effect.
- [AMD FidelityFX Super Resolution 1](https://github.com/GPUOpen-Effects/FidelityFX-FSR)
  provides the EASU upscaler and RCAS sharpening pass.
- [AMD FidelityFX CAS](https://github.com/GPUOpen-Effects/FidelityFX-CAS)
  provides another approach to adaptive sharpening with optional upscaling.
- [NVIDIA Image Scaling](https://github.com/NVIDIAGameWorks/NVIDIAImageScaling)
  combines spatial upscaling and adaptive sharpening and documents requirements
  for SDR and HDR input.
- [Snapdragon Game Super Resolution 1](https://github.com/SnapdragonGameStudios/snapdragon-gsr/tree/main/sgsr/v1)
  provides a spatial filter that combines upscaling and sharpening in one
  shader pass, including a GLSL reference implementation.
- [libplacebo](https://github.com/haasn/libplacebo) provides references for
  bicubic and Lanczos filters, including EWA variants and anti-ringing.
- [KWin's own effects](https://invent.kde.org/plasma/kwin/-/tree/master/src/plugins)
  guide the plugin structure and integration. The zoom effect's
  [xBRZ shader](https://invent.kde.org/plasma/kwin/-/blob/master/src/plugins/zoom/shaders/upscaler.frag)
  is also a reference for enlarging pixel graphics.

[Anime4K](https://github.com/bloc97/Anime4K),
[FSRCNNX](https://github.com/igv/FSRCNN-TensorFlow) and
[RAVU](https://github.com/bjin/mpv-prescalers) have also been considered as
additional spatial alternatives.

Upscale currently offers FSR 1, bilinear, bicubic and Lanczos with optional
RCAS, NVIDIA Image Scaling and Snapdragon GSR 1 with their own sharpening, and
nearest neighbor and xBRZ for pixel art. See
[third-party notices](third-party-notices.md) for attribution.
