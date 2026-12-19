<!--
SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
SPDX-License-Identifier: GPL-2.0-or-later
-->

# KWin Upscale · Player's guide

[Downloads](../README.md#downloads) · [First game](#try-supertuxkart) ·
[Picture settings](#choose-the-picture) · [Add a game](#add-a-game) ·
[Troubleshooting](#troubleshooting) · [Turn it off](#turn-it-off)

Upscale asks a game to draw fewer pixels and enlarges the finished frame in
KWin. You keep your desktop resolution and launch games in the usual way.
The game decides which resolution to supply. You can see the result on screen.

## System requirements

Use **Plasma Wayland**, KWin **6.3.6 or newer**, and **OpenGL compositing**.
X11 games can run through Xwayland in that session. An X11 desktop session
is outside the tested scope. The effect requires a package built against
your exact KWin version.

- The compositor needs OpenGL 3.1 or OpenGL ES 3.0 with high-precision
  fragment shaders. The game itself can use a different API, such as Vulkan.
- The driver must support textures large enough for both the input and the
  output, with 10 bits per channel or 32-bit floating point for linear
  destinations. Supported transfer functions are sRGB, gamma 2.2, PQ and
  linear.
- A 3840 × 2160 texture uses about 33 MB, or four times that for a linear
  destination. The effect captures a texture at the game's resolution.
  Sharpening adds a second texture at the output resolution.

KWin checks GPU capabilities at runtime. Unsupported configurations can
prevent the plugin from loading or leave the frame to ordinary compositing.
See [hardware limits and fallback behaviour](upscaling.md#fitting-a-request-to-what-the-machine-can-actually-do).

## Install the package

Choose your distribution and architecture in [Downloads](../README.md#downloads).
Start with the latest release. Nightly packages track development and their
contents change. The project is in beta; release 0.4.0 was still published as
an alpha. Only Debian Trixie has been tested on physical hardware. The other
targets use containers or a FreeBSD VM.

Open a terminal in the download directory. To verify the build provenance,
use a GitHub CLI with `gh attestation` support and the filename you downloaded.
For example, on Debian amd64 run

```bash
gh attestation verify ./kwin-effect-upscale-debian-amd64.deb --repo JensKSP/kwin-effect-upscale
```

The [release page](https://github.com/JensKSP/kwin-effect-upscale/releases/latest)
also provides `SHA256SUMS`, the `provenance.sigstore.json` signing bundle and
an SPDX software bill of materials. See [signing and verification](upscaling.md#signing-and-verification).

Use **one** command from this table. The examples use the short filenames from
the download table. On ARM, change `amd64` to `arm64` or `x86_64` to `aarch64`
where that package is available.

| Distribution | Install on an x86-64 machine |
| --- | --- |
| Debian Trixie | `sudo apt install ./kwin-effect-upscale-debian-amd64.deb` |
| Kubuntu 26.04 LTS | `sudo apt install ./kwin-effect-upscale-kubuntu-amd64.deb` |
| Fedora | `sudo dnf install ./kwin-effect-upscale-fedora-x86_64.rpm` |
| openSUSE Tumbleweed | `sudo zypper install ./kwin-effect-upscale-opensuse-x86_64.rpm` |
| Arch | `sudo pacman -U ./kwin-effect-upscale-arch-x86_64.pkg.tar.zst` |
| FreeBSD | `sudo pkg add ./kwin-effect-upscale-freebsd-amd64.pkg` |

If the package manager reports a KWin version conflict, get the matching
build or [build from source](building.md). Keep the dependency check in place
after KWin upgrades too.

**Save your work, log out and back in.** The effect is enabled by default.
The new login also activates the experimental [X11 proxy](#games-running-through-xwayland).
To keep using stock Xwayland, switch off the proxy before logging out.

## Try SuperTuxKart

1. Search for **Desktop Effects** in **System Settings**. Under **Appearance**,
   find **Upscale**, make sure it is checked and open its settings.
2. Select **SuperTuxKart** in **Applications**. On the **Resolution** tab,
   leave **Render resolution** at **Quality**. For a 1920 × 1080 screen, set
   **Upscale on screens larger than** to **Any screen** for this game.
3. On the **On-Screen Display** tab, enable **Show frame rate**. Apply the
   settings and launch the game fullscreen.
4. Keep SuperTuxKart's own render scale at 100%. Its internal scaler works
   on the 3D scene, so lowering both settings can scale the picture twice.
5. Check the picture line, then try **Performance**. Restart the game between
   tests so it reads the new display information. Compare the same scene,
   including the text in the menus.

SuperTuxKart can save the smaller resolution on exit. When you
[turn Upscale off](#turn-it-off), select the original resolution in the
game again if it still renders at that size.

## Read the display

**Show information at startup** gives a brief announcement. **Show frame rate**
keeps two lines visible. A typical second line on a 4K screen might read

```text
FSR 1      1440p → 4K      67%      Wayland
```

| Readout | What it tells you |
| --- | --- |
| `FSR 1`, `FSR 1 + RCAS` or `Nearest neighbor` | The [filter](#scaling) used to draw the picture. `+ RCAS` adds sharpening; `, sharpened` means the filter sharpened by itself. |
| `1440p → 4K` | The game supplied 2560 × 1440 pixels for a 3840 × 2160 output. A red input size indicates a mismatch with the request. |
| `67%` | The game's buffer width as a share of the output width. At this scale, a matching aspect ratio gives about 44% of the pixels. |
| `4K native` | The game supplied an image the size of the output. |
| `FSR 1 off` | The effect bypassed scaling with the chosen filter. Check the supplied size and developer information. |
| `Wayland` or `X11` | The path to KWin. Steam games can use either one. |
| `FPS` and `1% low` | The presentation rate and a measure of the slowest frames. A dash means a measurement is unavailable. |
| `ms/f` | The interval between the game's buffer updates, in milliseconds. |

A display can stay at its refresh limit while a game produces frames faster.
See [the measurements](game-testing.md#measured). For more detail, turn on
**Show developer information** to compare the requested and actual sizes.

## Choose the picture

Select one game in **Applications** to tune only that game. Select
**All games** to set the defaults that profiles inherit. Its checkbox has a
separate purpose. It also brings unlisted games into scope when checked.
Leave it unchecked while trying a single title.

### Resolution

With **Fit to the screen**, these are the target dimensions on a 3840 × 2160
output. A game or display path may offer only certain sizes.

| Render resolution | Target | Share per axis |
| --- | --- | ---: |
| Native | No smaller request | 100% |
| Ultra Quality | 2954 × 1662 | 76.92% |
| Quality (default) | 2560 × 1440 | 66.67% |
| Balanced | 2259 × 1271 | 58.82% |
| Performance | 1920 × 1080 | 50% |
| Custom | Adjust **Resolution scale** | 50–100% |

**Native** still allows Upscale to enlarge a smaller image the game supplies
on its own. For a baseline without Upscale, [turn off the entire effect and
proxy](#turn-it-off), then restore the game's usual resolution.

**Upscale on screens larger than** counts physical pixels. By default a
screen with 2,073,600 pixels or fewer is skipped. Choose **Any screen** to
remove this limit.

### Scaling

- For 3D games, start with **Fit to the screen** and **FSR 1**. FSR enlarges
  by up to 2× along each axis. Try **Sharpen the image** and adjust **Strength**
  while looking at fine detail and text.
- **NVIDIA Image Scaling** has the same 2× limit and its own sharpening.
  **Snapdragon GSR 1** also sharpens by itself and enlarges by any amount.
- **Bilinear**, **Bicubic** and **Lanczos** are the classic filters. They
  enlarge by any amount, and **Sharpen the image** adds RCAS to them too.
- For pixel art, try **Whole-number multiple** and **Nearest neighbor**.
  Each source pixel becomes a solid block. For example, a 1280 × 720 image
  fills a 3840 × 2160 screen at 3×. FSR and NVIDIA Image Scaling support only
  2× in whole-number mode.
- **xBRZ** redraws the edges of pixel art instead of keeping the blocks. Like
  **Nearest neighbor**, it never sharpens.
- Both picture sizes preserve the aspect ratio. Black bars can remain when
  the picture or the chosen factor leaves part of the screen unused.

### Resolution Request

Start with the method supplied by the profile, or **Automatic** for a new
entry. A game may respond differently in fullscreen and borderless modes.
The settings separate those cases for Wayland and X11. **Off** stops asking
for a smaller image through that method. A game may still supply one.

## Add a game

1. Start the game. In **Upscale → Applications**, choose **Add from Window…**
   and pick the game window. Choose the game itself, avoiding its launcher.
2. Check the **Identification** tab. **Name** is a label you can change
   freely. For ordinary window matching, fill in at least one of **Program**,
   **Window class** and **Window instance**. The first enabled entry whose
   populated fields all match wins. The picker prefers a program path. For
   shared runtimes it may use the window class and instance, available once
   the window exists.
   [X11 connections](#games-running-through-xwayland) can also identify a
   game earlier.
3. Make sure the new entry is checked. Enable **Show frame rate** for this
   game, apply the changes and relaunch it fullscreen.
4. Check the supplied size, the edges of the picture and pointer alignment.
   If a menu click lands in the wrong place, [turn off upscaling for the
   game](#turn-it-off) before trying again.

To try unlisted games in bulk, check **All games**. Recognition covers
programs run by Wine or Proton, games in Steam libraries and entries in the
Games menu category. Other applications require an explicit entry.

**Use Global Settings** clears a game's overrides. **Export…** saves the
application list, including pending edits. **Import…** lets you review entries
before applying them. **Restore Defaults** removes your entries and changes
immediately after confirmation, so export a copy first.

## Games running through Xwayland

The experimental X11 proxy can tell a game about a smaller screen before its
first window exists. It runs with your user permissions. Early selection
requires a recognised connection, a suitable Xwayland mode and a single
enabled display at the desktop origin. A game can also respond to a later
resize. Native Wayland games receive their requests separately through KWin.

Some [shipped profiles](../src/plugins/upscale/kwinupscalerc) have a separate
`X11ConnectionExecutable` pattern. On Linux, for example, the proxy can
recognise Wreckfest by the Windows executable Proton starts before its
`steam_app_228380` window class and instance exist. Once a window appears,
ordinary window matching takes priority. If no entry matches the window,
Upscale can use the enabled profile the proxy already selected for that
process. Unlisted games can also qualify for early selection under
**All games**. If the first entry matching the X11 connection is disabled,
the proxy skips that early request. The later window match still follows
its own rules.

In **X11 Session**, change **Enable the X11 proxy at login** and apply. Log
out and back in for the routing change to take effect. With the proxy or
the effect disabled at login, the session uses Xwayland directly.

## Troubleshooting

| Symptom | First check |
| --- | --- |
| Package refuses to install | Check the distribution, architecture and exact KWin version. |
| No display over the game | Check the effect is loaded, the game entry is checked and the overlay is enabled. Under **All games → On-Screen Display**, try **Show for every fullscreen window** to diagnose recognition. |
| The picture stays native | Check the screen threshold, use fullscreen, then restart the game. Check for a saved resolution in the game and compare it with the requested size. |
| Picture looks soft | Set the game's internal scale to 100%, try Ultra Quality and check sharpening. The effect also scales menus and text. |
| Little change in FPS | Check the actual buffer size, frame cap and refresh rate. CPU-limited games may gain little from fewer pixels. |
| Wrong pointer position or cropped picture | [Turn off upscaling for the game](#turn-it-off) and relaunch it. For X11, try another login with the proxy disabled. |

### Check that the effect is running

From the Plasma session, run

```bash
qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.isEffectLoaded upscale
```

Some distributions use `qdbus-qt6`. A result of `true` confirms that KWin
loaded the plugin. Use the picture line to confirm actual scaling.
If the result is `false`, check **Desktop Effects**, the package version and
the graphics requirements. You can also enable the plugin from a shell.

```bash
kwriteconfig6 --file kwinrc --group Plugins --key upscaleEnabled true
qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.loadEffect upscale
```

### Which build am I running?

On systems using the plasma-kwin_wayland user service, find the most recent
startup message from this boot.

```bash
journalctl --user -b -u plasma-kwin_wayland -r -g 'upscale [0-9]+\.[0-9]+\.[0-9]+' | head -1
```

A `+git` suffix identifies a snapshot. A `-dirty` suffix means the source
included local changes. If you need help, use **Copy Report…** and select
the running game. Review the clipboard contents before sharing them with
your [problem report](../CONTRIBUTING.md#reporting-a-problem).

## Turn it off

- **One game.** Under **Applications**, uncheck the game's entry and any
  other entries that match it. A disabled entry is skipped during ordinary
  window matching. In particular, a recognised Wayland game can still fall
  back to **All games**. Leave **All games** unchecked to prevent that
  fallback. This also stops automatic handling of other unlisted games.
  Apply and restart the game. Session-wide X11 routing stays unchanged.
- **The X11 proxy only.** Under **X11 Session**, uncheck **Enable the X11
  proxy at login**. Apply, then log out and back in to use Xwayland directly.
- **The entire effect and proxy.** Uncheck **Upscale** in **Desktop Effects**.
  Apply, then log out and back in to start a session without the proxy.

To uninstall, remove `kwin-effect-upscale` with your distribution's package
manager or follow the [source build removal steps](building.md#uninstall-a-source-build).
