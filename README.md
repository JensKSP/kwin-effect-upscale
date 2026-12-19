<!--
SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
SPDX-License-Identifier: GPL-2.0-or-later
-->

# KWin Upscale

[![CI](https://github.com/JensKSP/kwin-effect-upscale/actions/workflows/ci.yml/badge.svg)](https://github.com/JensKSP/kwin-effect-upscale/actions/workflows/ci.yml)
[![Nightly](https://github.com/JensKSP/kwin-effect-upscale/actions/workflows/nightly.yml/badge.svg)](https://github.com/JensKSP/kwin-effect-upscale/actions/workflows/nightly.yml)
[![CodeRabbit Pull Request Reviews](https://img.shields.io/coderabbit/prs/github/JensKSP/kwin-effect-upscale?utm_source=oss&utm_medium=github&utm_campaign=JensKSP%2Fkwin-effect-upscale&labelColor=171717&color=FF570A&link=https%3A%2F%2Fcoderabbit.ai&label=CodeRabbit+Reviews)](https://coderabbit.ai)

**Let a game render at 1440p while your Plasma desktop stays at 4K.**
The `kwin-effect-upscale` plugin runs inside KWin, KDE Plasma's compositor.
Launch the game as usual, including from Steam. A game profile tells KWin
how to request a smaller image.
When the game supplies one, KWin enlarges it with AMD FSR 1 or another
[filter you choose](doc/user-guide.md#scaling). Other applications keep their
usual display mode.

[Download](#downloads) · [Player's guide](doc/user-guide.md) ·
[Game tests](doc/game-testing.md) · [Build from source](doc/building.md) ·
[Developer handbook](doc/upscaling.md)

> [!IMPORTANT]
> **Beta.** This independent project runs inside your desktop session.
> Debian Trixie is the only distribution tested on physical hardware so far.
> The package enables both the effect and an experimental
> [X11 session proxy](doc/user-guide.md#games-running-through-xwayland) by
> default. Game support and input behaviour vary.

## Trying it

1. **Check your session.** Use Plasma Wayland with KWin 6.3.6 or newer,
   OpenGL compositing and a [compatible graphics stack](doc/user-guide.md#system-requirements).
   The default settings skip screens with 2,073,600 pixels or fewer (Full HD).
2. **Install a [matching package](#downloads)** for your distribution,
   architecture and exact KWin version. Follow the
   [installation instructions](doc/user-guide.md#install-the-package), then
   log out and back in so the session picks up the X11 proxy.
3. **Enable the overlay.** Find **Upscale** in **System Settings → Desktop Effects**.
   In its settings, select **SuperTuxKart → On-Screen Display → Show frame rate**.
   Apply the change.
4. **Try [SuperTuxKart fullscreen](doc/user-guide.md#try-supertuxkart).**
   Leave its own render scale at 100%. The included profile uses the global
   **Quality** preset by default. Look for the two sizes on the second line.

```text
FSR 1      1440p → 4K      67%      Wayland
```

In this example the game supplied 2560 × 1440 pixels. KWin presented that
image on a 3840 × 2160 display. If you see `4K native`, the game supplied
a full-size image. [Read the display](doc/user-guide.md#read-the-display)
or [add a different game](doc/user-guide.md#add-a-game).

## Downloads

| Distribution | Architecture | Latest release | Nightly |
| --- | --- | --- | --- |
| Debian Trixie | amd64 | [.deb](https://github.com/JensKSP/kwin-effect-upscale/releases/latest/download/kwin-effect-upscale-debian-amd64.deb) | [.deb](https://github.com/JensKSP/kwin-effect-upscale/releases/download/nightly/kwin-effect-upscale-debian-amd64.deb) |
| Debian Trixie | arm64 | [.deb](https://github.com/JensKSP/kwin-effect-upscale/releases/latest/download/kwin-effect-upscale-debian-arm64.deb) | [.deb](https://github.com/JensKSP/kwin-effect-upscale/releases/download/nightly/kwin-effect-upscale-debian-arm64.deb) |
| Kubuntu 26.04 LTS | amd64 | [.deb](https://github.com/JensKSP/kwin-effect-upscale/releases/latest/download/kwin-effect-upscale-kubuntu-amd64.deb) | [.deb](https://github.com/JensKSP/kwin-effect-upscale/releases/download/nightly/kwin-effect-upscale-kubuntu-amd64.deb) |
| Kubuntu 26.04 LTS | arm64 | [.deb](https://github.com/JensKSP/kwin-effect-upscale/releases/latest/download/kwin-effect-upscale-kubuntu-arm64.deb) | [.deb](https://github.com/JensKSP/kwin-effect-upscale/releases/download/nightly/kwin-effect-upscale-kubuntu-arm64.deb) |
| Fedora | x86_64 | [.rpm](https://github.com/JensKSP/kwin-effect-upscale/releases/latest/download/kwin-effect-upscale-fedora-x86_64.rpm) | [.rpm](https://github.com/JensKSP/kwin-effect-upscale/releases/download/nightly/kwin-effect-upscale-fedora-x86_64.rpm) |
| Fedora | aarch64 | [.rpm](https://github.com/JensKSP/kwin-effect-upscale/releases/latest/download/kwin-effect-upscale-fedora-aarch64.rpm) | [.rpm](https://github.com/JensKSP/kwin-effect-upscale/releases/download/nightly/kwin-effect-upscale-fedora-aarch64.rpm) |
| openSUSE Tumbleweed | x86_64 | [.rpm](https://github.com/JensKSP/kwin-effect-upscale/releases/latest/download/kwin-effect-upscale-opensuse-x86_64.rpm) | [.rpm](https://github.com/JensKSP/kwin-effect-upscale/releases/download/nightly/kwin-effect-upscale-opensuse-x86_64.rpm) |
| openSUSE Tumbleweed | aarch64 | [.rpm](https://github.com/JensKSP/kwin-effect-upscale/releases/latest/download/kwin-effect-upscale-opensuse-aarch64.rpm) | [.rpm](https://github.com/JensKSP/kwin-effect-upscale/releases/download/nightly/kwin-effect-upscale-opensuse-aarch64.rpm) |
| Arch | x86_64 | [.pkg.tar.zst](https://github.com/JensKSP/kwin-effect-upscale/releases/latest/download/kwin-effect-upscale-arch-x86_64.pkg.tar.zst) | [.pkg.tar.zst](https://github.com/JensKSP/kwin-effect-upscale/releases/download/nightly/kwin-effect-upscale-arch-x86_64.pkg.tar.zst) |
| FreeBSD | amd64 | [.pkg](https://github.com/JensKSP/kwin-effect-upscale/releases/latest/download/kwin-effect-upscale-freebsd-amd64.pkg) | [.pkg](https://github.com/JensKSP/kwin-effect-upscale/releases/download/nightly/kwin-effect-upscale-freebsd-amd64.pkg) |

### Packages

Only Debian Trixie has been tested on physical hardware. Kubuntu, Fedora,
openSUSE and Arch have container checks. FreeBSD has been checked in a
virtual machine and remains untested on physical hardware.

The project is in beta; release 0.4.0 was still published as an alpha. A KWin
update requires a matching build.
[Release assets](https://github.com/JensKSP/kwin-effect-upscale/releases/latest)
include versioned packages and checksums. The
[nightly](https://github.com/JensKSP/kwin-effect-upscale/releases/tag/nightly)
tracks changes on `master`. See the [package guide](doc/user-guide.md#install-the-package)
for verification and install commands.

## Current state

The project grew out of a question about gaming on Plasma. If KWin already
composites the desktop, can it also handle upscaling? The plugin lets you
keep normal Steam launch settings and play without a separate compositor.

- **Display paths.** Native Wayland, Xwayland and selected borderless
  windows. The [shipped profiles](src/plugins/upscale/kwinupscalerc) include
  SuperTuxKart, Extreme Tux Racer and Wreckfest. Results depend on the
  actual game, renderer and runtime.
- **Picture controls.** Choose render resolution and filter per game: FSR 1,
  NVIDIA Image Scaling, Snapdragon GSR 1, bilinear, bicubic or Lanczos, each
  with optional sharpening. For pixel art, pair nearest-neighbor filtering with
  integer scaling, or try xBRZ. The filter processes the entire frame,
  including text.
- **HDR and variable refresh rate.** [Tests on an RTX 5090](doc/upscaling.md#hdr-and-variable-refresh-rate)
  covered SDR, PQ and scRGB games on an HDR monitor with adaptive sync active.
  More GPUs, televisions, games and input devices still need
  [physical testing](doc/upscaling.md#supported-scope-and-full-acceptance).

### Measured

SuperTuxKart on a 3840 × 2160, 240 Hz display with KWin 6.3.6 on Wayland.
Each run used a 10-second warm-up followed by 30 samples over 60 seconds.

| Preset | Game resolution | Frames produced/s | Frames presented/s |
| --- | --- | ---: | ---: |
| Native | 3840 × 2160 | 491.8 | 236.8 |
| Quality | 2560 × 1440 | 834.7 | 237.1 |
| Performance | 1920 × 1080 | 919.1 | 237.3 |

Reducing the resolution let this game produce more frames while the screen
continued to present about 237 per second. A game with a frame cap may see
no change at all. [Test conditions and comparisons](doc/game-testing.md#measured)

### Which build am I running?

Check the [startup log](doc/user-guide.md#which-build-am-i-running) for the
plugin version KWin actually loaded. Include that version when
[reporting a problem](CONTRIBUTING.md#reporting-a-problem).

## Building from source

The plugin uses C++23, Qt 6, KDE Frameworks and GLSL. The
[build guide](doc/building.md) covers dependencies, installation, reloading
and removal. See [the render path](doc/upscaling.md#implemented-render-path)
to follow a frame through KWin.

## Notes for contributors

[Report a game](CONTRIBUTING.md#application-entries), [run the checks](CONTRIBUTING.md#building-and-checking)
or [submit a patch](CONTRIBUTING.md#submitting-a-patch).
Please use the [security policy](SECURITY.md) for vulnerabilities.

We use Codex and Claude to help write code. We expect readable changes that
follow KWin's conventions. We review and verify the work ourselves and take
responsibility for the result.

## Licence

Project code and documentation use [GPL-2.0-or-later](LICENSES/GPL-2.0-or-later.txt).
CI workflows use [CC0-1.0](LICENSES/CC0-1.0.txt). Tool configuration varies by
file. Check the individual SPDX headers and [REUSE annotations](REUSE.toml).
The [third-party shaders](doc/third-party-notices.md) retain their own licences:
MIT, BSD-3-Clause and, for xBRZ, GPL-2.0-or-later. KWin's `.clang-format`
retains its MIT licence.

KWin Upscale is an independent project unaffiliated with KDE.
