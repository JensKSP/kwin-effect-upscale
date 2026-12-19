<!--
SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Slice: obtaining smaller game buffers

## Current status and scope decision

**Status on 2026-09-28**, above the record of how it got here: the X11 request
path with validation, retry and restoration, the Wayland mode override, Auto's
fractional scale, the session X11 proxy with its per-connection display policy
and the presentation of prepared windows shipped in #21, merged on 2026-09-28.
On KWin 6.3.6, the supported target, they pass every suite; on KWin 6.6 the
nightly now runs every test on Kubuntu 26.04, and master is built. Fixed on
`release/0.3.0` for #23: the map hold identifies a program on 6.6 through XRes
(item 2d), re-entering fullscreen waits for the withdrawn mode (6a),
`xdg_output` agrees with the told mode (15), and the proxy kills an Xwayland
that ignores SIGTERM (10). The automated review 5342421790 of #23 at `74de7c8`
asked for five changes, each holding against the code, fixed in `a64aed9` and
`d73802c` and merged with #23 as `312c07c`: the proxy withdraws its display
policy when the monitor reply shows one monitor spanning several outputs, as
the resources reply already did, and when the backend no longer offers the
modes `outputInfo()` knows; `tools/check-presentations.py` fails an explicitly
requested case whose program is missing and expects no action for a windowed
presentation; `tools/measure-frame-times.py` checks the program before it
changes kwinrc. Each has a case that failed on the old code. On hardware Jens reports Left 4 Dead 2 correct at 4K,
mouse look included, and ETR's startup negotiation is accepted. Open, as the
open list numbers them: the SuperTuxKart matrix (16), the Auto bench and plain
windows (18, 19), the source-led investigations (20), proxy coverage of Vulkan,
presentation sync, containers and the BSDs (23), physical acceptance (22, 24),
Wine OpenGL's growing window (14) and the KDE report on KWin 6.6's withdrawal
(2e). The paragraphs below keep their dates.

Jens reaffirmed on 2026-09-24 that the solution must work with normal launching
entirely through the effect, without game-specific preparation or configuration
edits. ETR startup negotiation is now accepted. The active investigation asks
whether consistent per-client X11 display information can make L4D2 choose
smaller internal rendering while preserving those constraints.
Launch wrappers and private displays are not an acceptable implementation.

The selected route is cooperative control entirely from the plugin. The owner’s
2026-09-19 requirements exclude launch helpers, relaunching and changes to shared
output information, even where earlier prototypes worked. Those dated experiments
below are retained as research, not implementation tasks or user setup guidance.

Production Wayland mode/scale advertisement and targeted X11 resize are implemented.
The X11 path has obtained smaller Tux Racer buffers with restoration while an
unrelated fullscreen X11 client retained 4K. Full-output borderless eligibility
and per-application physical-pixel thresholds work independently per output.
The production integration and pixel-policy sections below record actual tests.
Tux Racer’s SFML primary-output restriction is a client-specific limit; it does
not restrict all scaling to the primary display.

Full physical-display input, image quality, performance, HDR/VRR and broader
Wine/Proton compatibility remain open. The earlier rendering refusal is fixed;
nested GPU processing is observed, but it does not close these acceptance gates.

## Historical start state

At the start, the effect scaled supplied buffers and showed a desired
resolution, but sent no production resolution requests. Experiments below
establish several partial
routes and their failures; they do not establish universal enforcement or
accepted real-game compatibility. The physical output must stay unchanged.

## End state

Verified resolution-control methods can obtain and forward original smaller
buffers for the required native Wayland, Xwayland, Valve Proton and standalone
Wine cases on supported KWin. They report actual, adjusted, ignored and
unsupported results, preserve input/presentation, and restore owned state on
exit or deactivation. Required automated and hardware acceptance has passed.
An unsupported application is reported honestly, not counted as a successful
reduction; required compatibility cases cannot be dropped to close this slice.

## Supported scope and full acceptance

The [handbook](../upscaling.md#supported-scope-and-full-acceptance) defines both
gates. For this package they are:

**Supported scope, releasable.** One verified method obtains a smaller original
buffer for a stated client class on KWin 6.3.6, reports actual, adjusted,
ignored and unsupported results truthfully, owns and restores the state it
changes, and leaves every other client on its normal resolution policy. The
implemented native Wayland and X11 methods provide bounded candidate paths.
Closing this gate requires their ownership and restoration to be settled across
output changes and effect lifecycle, and physical-display acceptance for the
supported client class.

**Full acceptance.** The criteria below: Xwayland on the minimum supported
version, Valve Proton and standalone Wine across the required graphics paths,
and real-game hardware acceptance. Input on a real display for the supported
games belongs to the supported scope above (Jens, 2026-09-29, item 94a); HDR
and VRR are postponed to a later version (item 75).

The cooperative X11 path addresses a bounded class on KWin 6.3.6; it does not
establish all Xwayland, Proton or Wine compatibility. Those stay required,
keep this document open, and
must be named as unsupported in the release that ships without them.

## Scope and boundaries

Own cooperative in-session negotiation, original-buffer delivery, input
mapping and restoration. Private displays and launch helpers are excluded.
Implement the verified method capabilities and result reporting
needed by callers. Keep KWin unpatched and retain the 6.3.6 target.

Application matching belongs to [profiles](slice-application-profiles.md).
The earlier launching proposal is superseded; see
[application launch configuration](../upscaling.md#application-launch-configuration-and-method-discovery).
Image quality and filter performance belong to [rendering](slice-fsr1-hdr-vrr.md).
Geometry for different aspect ratios and windowed-game presentation are outside
this package. Their absence does not justify stretching or changing the output.

## Dependencies

Use the existing supplied-buffer scaler and explicit selection of the target
application. Integrate with the profile identity contract when available.
Publish method capability and result state for settings and diagnostics: live
versus bind-time requests, actual response and restoration. Complete end-to-end
cases use the integrated profiles and normally started applications.

## Approach

1. Resolve the minimum-version Xwayland issue and native scale-policy ownership
   using the recorded experiments; select only verified routes.
2. Implement method capability checks and original-buffer forwarding without
   downsampling a completed native-size image.
3. Verify input, surface trees, fullscreen transitions, output/desktop scaling,
   cleanup, HDR and VRR for each supported method.
4. Integrate method selection and truthful target/actual state with the shared
   configuration contract. Automatic follows the selected profile’s preset;
   without a profile target it makes no request.
5. Complete the handbook's game-control acceptance; retain unsupported cases
   and measured limitations in human documentation and implementation comments.

## Acceptance criteria

Planned checks, not observed results:

- Apply both [isolation and compatibility gates](../upscaling.md#isolation-and-compatibility-acceptance)
  to every claimed application/runtime combination. Keep supported, limited,
  unsupported and untested evidence distinct; Wine and Proton remain required.
  Include simultaneous unrelated X11/Wayland clients, independently ruled
  outputs, both launch orders, lifecycle failures and restoration. Measure the
  session-wide scanout consequence separately from resolution/state isolation.
- Cooperative, ignored and adjusted live requests, ownership and restoration;
  Automatic without a profile target makes no request; explicit methods do not
  silently fall back.
- Original 1920 × 1080 and 2560 × 1440 buffers reach a 3840 × 2160 destination
  without changing the physical output or unrelated applications. Cover native
  OpenGL/Vulkan and the required Wine/Proton graphics paths.
- Follow the handbook's [game-control tests](../upscaling.md#game-identification-and-resolution-control-tests)
  with Extreme Tux Racer and SuperTuxKart, then Steam/Epic cases in the required
  order. Manual in-game reduction is a baseline, not proof of effect control.
- Cover live target changes, pending launch, unsupported negotiation, fixed-size
  clients, unsupported child surfaces, fullscreen modes, fractional desktop scales,
  multiple outputs, pointer mapping, confinement, locking and controllers.
- Verify HDR and actual adaptive presentation on hardware through each claimed
  method, and cleanup after failure, game exit, output changes or deactivation.
- Run repository checks, both compiler/container builds with warnings as errors,
  virtual-backend integration and real-game/TV acceptance. Do not reuse a probe
  build as evidence for the production effect.

## Findings and observed results

The dated observations below were retained from the original combined slice.
Their stated environments and limits still apply; moving them is not a new run.
Later plugin-only requirements supersede the early launch-helper direction,
method-discovery plans and claims that production requests are unimplemented.

### Resolution-control investigation, 2026-09-18

Wayland is the primary session and native Wayland and Xwayland games are both
required. KWin must remain unpatched. The handbook now permits investigation
of per-game fullscreen resolution advertising and, if necessary, a virtual
output; the earlier blanket exclusion of resolution spoofing no longer applies.
These are investigation findings, not an implemented resolution-control path.

Observed source and binary evidence:

- In KWin 6.3.6, `EffectWindow::window()` reaches `Window`; application identity,
  geometry requests and output assignment are accessible. Native application
  IDs populate the resource class in `XdgToplevelWindow::handleWindowClassChanged()`.
- Inspected the exported symbols with `nm -D -C` in the existing Trixie and
  neon project containers. Packages were `kwin-dev` version `4:6.3.6-1` and
  `4:6.7.5+p24.04+vunstable+git20260915.1132-0`, respectively. Both export
  `OutputBackend::createVirtualOutput()`, `Window::moveResize()`,
  `Window::sendToOutput()`, `Window::setNextTargetScale()`,
  `OutputInterface::clientResources()` and input-filter installation.
  This verifies symbol availability, not successful calls or runtime behaviour.
- KWin 6.3.6's `SurfaceInterface::setPreferredBufferScale()` sends fractional
  hints in units of 1/120 and rounds up for the integer protocol. Fullscreen
  configure events resend KWin's target scale. A one-time surface override can
  therefore be overwritten; scale ownership and restoration remain unresolved.
- `OutputInterface::clientResources()` exposes per-client output resources,
  but the reviewed public API has no complete per-game mode-override operation.
  Sending a mode event alone does not change fullscreen geometry, logical
  output information or the game's chosen buffer size.
- Xwayland mode emulation belongs to the requesting X client. A separate mode
  request cannot be assumed to affect the game. The reviewed master KWin source
  handles `_XWAYLAND_RANDR_EMU_MONITOR_RECTS`; 6.3.6 lacks that integration.
- KWin's 6.3.6 DRM backend creates ordinary virtual outputs with a software
  60 Hz presentation clock. Its base backend implementation returns null;
  support must be checked. An extra output is not a private screen for one game.
- `Window::inputTransformation()` and hit testing use window geometry rather
  than effect paint transforms. Scaling a small window visually requires
  separate input handling. Physical-output VRR policy also considers which
  output owns the active window (`compositor_wayland.cpp`).

Remaining investigation: validate native scale-policy ownership across output
changes and effect lifecycle; validate Xwayland fullscreen mode emulation on
the minimum supported KWin; determine
whether consistent per-game display advertising can be implemented through
existing APIs; test game identity, launch-time mode caching, input, cleanup,
HDR and VRR. No game-resolution enforcement or virtual-output presentation has
been accepted. The following prototype is narrower than game acceptance.

#### Native-client prototype, 2026-09-18

A temporary probe effect and a fractional-scale Wayland client ran against
unpatched KWin 6.3.6's virtual backend in the Trixie container. QPainter was
sufficient to observe protocol messages, window geometry and committed buffers;
this was not a test of the upscaling shaders or physical presentation. The probe
only addressed the test application's ID, and its sources and build remained
under the ignored `build/` directory.

- At output scale 1, the cooperative client initially committed 3840 × 2160.
  `SurfaceInterface::setPreferredBufferScale(0.5)` delivered a fractional-scale
  event of 60/120 and the client committed 1920 × 1080 into an unchanged
  3840 × 2160 viewport. Leaving fullscreen triggered a new configure and KWin
  restored the 120/120 hint; the client returned to 3840 × 2160.
- `Window::setNextTargetScale(0.5)` also produced the 60/120 hint and the smaller
  committed buffer. In this case the window's target scale became 0.5 and stayed
  there when fullscreen was restored. Its frame geometry stayed 3840 × 2160.
  Setting the next target scale back to the output's scale restored target scale
  1 and a 3840 × 2160 buffer in the final observation.
- In a second run, a client configured to ignore the hints received the same
  events but kept committing 1920 × 1080. KWin's target-scale state still changed.
  That state therefore cannot confirm that a resolution request succeeded.

These runs establish a native-client integration lead and demonstrate the
ownership problem with direct surface hints. They do not establish behaviour
at fractional desktop scales, during output changes, with actual games or
Proton/Xwayland, or under HDR and VRR. Production control still requires explicit
game selection, policy ownership and verified restoration; wishes remain
guidance in the current effect.

#### Resolution-control experiments on both KWin versions

A separate temporary effect, a Qt Widgets client, a cooperative fractional-scale
client and an XCB RandR client were built under `build/resolution-probe/`.
The final experimental sources compiled with warnings as errors using GCC 14
and Clang 19 in Trixie and GCC 13 and Clang 18 in neon. These are probe builds,
not verification of the production scaler. Neither KWin installation was patched.

Runtime experiments used a 3840 × 2160 virtual output at desktop scale 1.
Trixie used QPainter; neon's virtual backend required OpenGL and access to the
GPU render node. No physical display-control device was passed to the containers.
The observed results were:

| Experiment | Trixie, KWin 6.3.6 | neon, KWin 6.7.5 development package |
| --- | --- | --- |
| Cooperative native client; next target scales 0.5, 0.75, then 1 | Buffers changed to 1920 × 1080, 2880 × 1620, then 3840 × 2160; fullscreen frame and surface destination stayed 3840 × 2160. | Same buffer and geometry results. |
| Qt Widgets native client; next target scales 0.5 and 0.75 | Continued supplying 3840 × 2160 at device pixel ratio 1. | Same result with the container's Qt 6.11.1. |
| Qt Widgets native client; send only smaller current/preferred `wl_output.mode` events to its bound output resource | Screen geometry, fullscreen window and buffer stayed 3840 × 2160. | Same result. |
| XCB client requests an emulated 1920 × 1080 RandR mode on its own connection, then enters fullscreen | Request succeeded, but KWin configured 3840 × 2160 and received a 3840 × 2160 buffer. | KWin configured 1920 × 1080 and received that buffer with a 3840 × 2160 surface destination and fullscreen frame. |

The XCB test queried the CRTC from both the requesting connection and a separate
observer. The requester saw the emulated mode ID while the observer retained
the original mode ID, on both versions. The CRTC width/height fields remained
3840 × 2160 even for the requester; mode IDs, window configures and committed
buffers were therefore recorded separately. The request was made by the test
client itself, not by an effect on behalf of another application.

A Qt Widgets Xwayland client on Trixie also kept its 3840 × 2160 buffer when
`Window::setNextTargetScale()` requested 0.5 and 0.75. The XCB mode test's buffer
sizes likewise remained unchanged by those subsequent scale requests. A native
Wayland scale request is not an Xwayland resolution-control mechanism.

A native build of the cooperative-client demonstration also ran in nested,
unmodified KWin 6.3.6 on wzpc. Logs confirmed the same 4K, 1080p, 2880 × 1620,
and restored 4K buffers. The existing TV session was a Sway kiosk: its fullscreen
main menu initially covered the test. A later run brought the nested compositor
fullscreen using the kiosk's IPC and restored the menu afterwards. The IPC
reported successful focus/fullscreen changes and a final query confirmed the
menu was focused and fullscreen again. Jens reported seeing only the menu;
the IPC results do not establish that the test reached the TV. Visible
acceptance therefore remains open. This demonstration used ordinary KWin
scaling, not the FSR effect; it establishes neither image-quality nor HDR/VRR
acceptance.

Conclusions: no KWin patch is needed to request smaller buffers from a
cooperative native client. Neither that hint nor a single advertised-mode event
forces an arbitrary client to change resolution. Xwayland's existing mode
emulation works for the tested client on neon, but the same test fails to
produce a smaller fullscreen buffer on the minimum supported KWin. This is a
compatibility issue to resolve, not grounds to silently drop Xwayland or 6.3.6.
Actual games, launch-time mode caching, fractional desktop scales, input,
output changes and lifecycle restoration still require acceptance. These
experiments did not implement a private virtual display or a universal override.

Documentation checks: `pre-commit run --all-files` and its `pre-push` stage
passed in the Trixie container against the documentation changes. The first
regression run failed because the isolated check copy lacked Git history;
using the existing repository history resolved that test-setup error.

### Wine, Valve Proton and existing Wayland solutions, 2026-09-18

Scope: investigate a launch-time display override for native Linux games,
upstream Wine and Valve Proton without patching KWin. Treat the X11 and native
Wayland Wine drivers as separate paths, and do not substitute GE-Proton for
Valve Proton acceptance. Existing software and its implementation are part of
the investigation.

Planned checks: inspect upstream display enumeration, mode-change emulation,
virtual desktops and surface presentation; compare existing Wayland solutions;
run isolated Windows display-API probes where runtimes are available. Measure
what the application sees separately from the buffer delivered to KWin. A
solution must preserve the physical output mode, input mapping and restoration,
and must deliver an original smaller buffer to the effect. Real games, HDR and
VRR remain separate acceptance requirements.

Session observation: KDE Wayland is now active on wzpc, KWin 6.3.6 reports the
`upscale` effect loaded, and HDMI-A-1 has logical geometry 1280 × 720 at scale 3
and 120 Hz. This is a 3840 × 2160 physical destination. No session setting was
changed for this inspection. Wine was not available on the terminal's PATH;
Valve Proton 11.0-2 was selected as the latest stable release after checking
Valve's release list. Its Wine submodule is
`dc26e61847081a1b5cb0733dc30feba6ee575482`. No Proton runtime was found in the
checked default Steam library paths at that stage. The later experiments below
located and executed the installed official runtime; real-game acceptance
remains open.

#### Observed Wine results

A Windows GDI test program and a read-only KWin observer ran in a disposable
Trixie container, using Wine `10.0~repack-6`, KWin 6.3.6, QPainter and a
3840 × 2160 virtual output at scale 1. The observer made no resolution requests.
The program queried `GetSystemMetrics` and `EnumDisplaySettings`, optionally
requested 1920 × 1080 with `ChangeDisplaySettings`, and painted a borderless
window at the size Windows reported. All prefixes and probe sources are under
`build/wine-resolution-research/`; no installed game prefix was modified.

| Test | Windows observation | KWin observation |
| --- | --- | --- |
| Xwayland baseline | 3840 × 2160 | Fullscreen; 3840 × 2160 buffer and destination. |
| Xwayland mode request | The API returned success, but current mode and screen metrics remained 3840 × 2160, including after eight seconds. | Fullscreen; still a 3840 × 2160 buffer and destination. |
| Native Wayland mode request | Screen metrics and current mode changed to 1920 × 1080; restoration returned them to 3840 × 2160. | A 3840 × 2304 backing buffer with a 3840 × 2160 destination; KWin did not mark this test window fullscreen. No smaller scaler input. |
| Xwayland named virtual desktop at 1920 × 1080 | The child program reported 1920 × 1080 throughout. | After initial resize, the desktop supplied a 1920 × 1080 buffer and destination in a decorated 1928 × 1113 frame. It was not fullscreen. |

The first native run stopped when Wine requested pointer locking without a
pointer device. The completed native test registered a virtual input device;
KWin's interface-permission test override was confined to that disposable
headless session. The first virtual-desktop launcher failed to start its child
because of path escaping; the completed run used a corrected argument and
file-based child measurements. These setup failures are not game results.

Wine's virtual desktop therefore demonstrates the desired Windows-visible
size and smaller buffer, but still needs fullscreen presentation and input
mapping. The native GDI result demonstrates why Windows mode success alone is
insufficient. Neither test establishes Vulkan, DXVK, vkd3d-proton, HDR or VRR
behaviour, and neither is a Valve Proton runtime test.

The source survey found Gamescope, Sommelier, waywall, Wine virtual desktops,
and GE-Proton's custom FSR mode. The handbook records links and distinctions.
Sommelier at `3d7104654150b0759fbdeb271148ba8da81f5a23` translates both output
sizes and `xdg_toplevel.configure` sizes; its architecture delegates composition
to the host. A similar launch helper with a private Xwayland instance is a
candidate for consistent per-game display information while retaining smaller
buffers for KWin. Subsequent runtime experiments are recorded below. Valve Proton 11.0-2's
Vulkan source also contains a host-size blit path: measure which path is used
rather than assuming Windows display emulation leaves upscaling to KWin.

Next experiments: verify a proxy forwards original small buffers and viewport
mapping on unpatched KWin; exercise Wine 10.0 and official Proton 11.0-2 with
Vulkan/DXVK and D3D12; compare borderless and exclusive fullscreen; verify
input, subsurfaces, launcher children, output scaling, restoration, HDR and VRR.
No universal effect-only forcing path has been accepted.

### Resolution-control acceptance experiments, 2026-09-18

Continue beyond source review. Required experiments are: force the existing
Wine 1080p desktop fullscreen and measure whether its buffer grows; inspect and
run a protocol-translating wrapper; exercise native Linux OpenGL and Vulkan
clients, then equivalent Wine and official Proton paths. Test at least 1080p
and 1440p on a 4K destination, input mapping, restoration and an application
that ignores resize requests. All experimental code and environments stay
under `build/`. An exact-size presentation buffer must not be confused with
reduced internal rendering or a downsample of a larger game buffer. Do not
claim universal enforcement from a finite list of cooperating applications.

#### Environment and reproducible launch shapes

Observed on unpatched KWin 6.3.6 in disposable Trixie containers, using its
virtual backend with a 3840 × 2160 output, normally at desktop scale 1. A
read-only diagnostic effect recorded fullscreen state, root buffer and
viewport destination sizes, plus child surfaces. Mesa 25.0.7 used the AMD
GFX1151 device. These short graphics runs establish buffer dimensions, not
benchmark scores, HDR, VRR or TV acceptance. No production plugin or real
session setting was changed.

Sommelier was built from the reviewed commit
`3d7104654150b0759fbdeb271148ba8da81f5a23`. The working local forwarding command
used `--noop-driver --display=wayland-0 --direct-scale --scale=0.5`, with
`--enable-linux-dmabuf` for graphics and `--glamor -X` for a private Xwayland.
For 1440p, the scale argument was `0.6666666666666667`. Ordinary `--scale`
without direct-scale mode did not reduce the tested native OpenGL buffer.

Gamescope `3.16.22+ds-1~bpo13+1` came from Trixie backports' contrib component.
Runs used `--backend wayland -w WIDTH -h HEIGHT -W 3840 -H 2160 -F linear -f`,
plus `--expose-wayland` for native clients. `/usr/games` must be on `PATH` for
Debian's `gamescopereaper`. The container needed both GPU nodes visible;
render-node-only access failed initialization. All launches explicitly used
the nested Wayland backend, not the physical-output backend.

Wine remained Trixie's `10.0~repack-6`. Official Proton was found in the gaming
user's Steam library: `1788504981 proton-11.0-2c-x86_64`. A copy ran through
its `proton run` launcher with isolated compatibility data. The native Steam
client library also had to be copied into the container's SDK location;
without it the launcher asserted and some runs timed out after presenting.
Corrected runs below exited normally. This used the official runtime and
DXVK/vkd3d-proton, but did not launch an installed Steam game through the Steam
client or Steam Linux Runtime container. No original game prefix was modified.
No native Wayland Wine driver was found in this installed Proton runtime.

#### Results

All sizes in the supplied-buffer column are pixels. A 4K destination means
3840 × 2160 on the unchanged virtual output. Windows probes queried screen
metrics and actual D3D texture descriptions, then cleared and presented frames
for eight seconds. D3D11 and D3D12 probes used borderless Windows windows;
exclusive fullscreen remains a separate test.

| Route and client | Supplied buffer observed at KWin | Result and limitation |
| --- | --- | --- |
| Wine virtual desktop, forced fullscreen by diagnostic effect | 3840 × 2160 root | Windows continued reporting 1920 × 1080. This does not supply smaller input. |
| Unmodified Sommelier, native glmark2 OpenGL | 1920 × 1080 and 2560 × 1440 roots | Each fullscreen, with a 4K destination. glmark2 also reported matching render-surface dimensions. |
| Unmodified Sommelier, native vkmark Vulkan cube | 1920 × 1080 root | Fullscreen, 4K destination; actual scene rendered. An earlier invalid scene name rendered nothing and is excluded. |
| Unmodified Sommelier, glmark2 through private Xwayland | 1920 × 1080 root | Fullscreen, 4K destination. |
| Unmodified Sommelier, Wine/Xwayland D3D11 | 1920 × 1080 and 2560 × 1440 roots | Windows screen metrics and D3D backbuffer matched; presentation succeeded and outer window was fullscreen. This used Wine's D3D implementation, not DXVK. |
| Unmodified Sommelier, Qt native Wayland | 3840 × 2160 root | Direct-scale mode advertised a smaller screen but fractional-scale hints requested double density. Qt still supplied 4K; shutdown also crashed. |
| Prototype Sommelier, Qt native Wayland | 1920 × 1080 and 2560 × 1440 roots | Hiding the fractional-scale global in the proxy gave scale-one rendering, fullscreen 4K coverage and clean exit. This is an experimental proxy modification, not a KWin patch or an upstream Sommelier result. |
| Gamescope Wayland backend, glmark2/Xwayland | 1920 × 1080 child | Fullscreen 4K wrapper, 1 × 1 root. The current effect rejects children and cannot use this path yet. |
| Gamescope Wayland backend, vkmark/native Wayland | 2560 × 1440 child | Fullscreen 4K wrapper, 1 × 1 root. Same integration requirement. |
| Gamescope, official Proton DXVK D3D11 | 2560 × 1440 child | Screen metrics and D3D backbuffer matched; 483 successful presents in the corrected run, exit 0. Earlier 1080p rendering succeeded but incomplete runtime setup prevented clean teardown. |
| Gamescope, official Proton vkd3d-proton D3D12 | 1920 × 1080 child | Screen metrics and backbuffer matched; 478 successful presents, exit 0. Log identified vkd3d-proton 3.0.0, build `212991fc2c266bc`. |
| Gamescope, Qt native Wayland | 646 × 513 child including decorations | Qt retained its initial 640 × 480 content despite fullscreen request. This did not reach 1080p. |
| Sommelier, official Proton DXVK | No successful D3D creation/presentation | KWin disconnected the proxy for attaching a buffer before the configure handshake. A mapped 1080p surface alone is not success. |
| Trixie Wine native Wayland D3D11, through either helper | No successful D3D device | Returned `0x887a0004`; Sommelier also reported an invalid object ID with the multi-process client. No native Wine graphics support established. |

Proton launches temporarily changed the outer Gamescope window's fullscreen
state and geometry before settling at fullscreen 4K. This is another lifecycle
case to handle before acceptance, not a continuously fullscreen guarantee.
The successful runs forwarded smaller game buffers; the production effect was
not enabled in these observer-only experiments.

#### Input, isolation and enforcement boundary

The proxy prototype mapped host pointer positions `(960, 540)`, `(1920, 1080)`
and `(2880, 1620)` to `(480, 270)`, `(960, 540)` and `(1440, 810)` at 1080p.
At 1440p it mapped them to `(640, 360)`, `(1280, 720)` and `(1920, 1080)`.
These were observed Qt pointer events, injected only into the isolated virtual
compositor. Wine pointer probes did not establish corresponding movement;
Windows input, relative motion, confinement, locking and controllers remain
open. KWin's permission-check override was used only in these isolated sessions.

An unrelated Qt client alongside the proxy retained a 4K buffer. Another Qt
client launched after proxy shutdown also supplied 4K. Neither required a
restoration of global display settings. A deliberate fixed-4K client still
supplied 4K through the prototype's virtual 1080p display: the helper cannot
force arbitrary client buffer allocation or internal rendering. A Gamescope
attempt with that probe did not map a surface and is not an enforcement result.

The resulting direction is a per-profile launch helper which forwards original
buffers, with either a protocol proxy or Gamescope's Wayland backend. Neither
is ready to ship unchanged. Sommelier exposes client-compatibility and protocol
lifetime work; Gamescope requires surface-tree support in this effect and
verification of every path that can switch to intermediate composition.
Keep cooperative scale hints and game settings as additional routes. There is
no experimentally justified universal “always reduce” guarantee.

Remaining acceptance: real OpenGL/Vulkan games, profile-driven launches and
identification, Wine/Proton input, exclusive fullscreen and mode changes,
32-bit applications, popup/overlay handling, synchronization and colour
protocols, HDR/VRR, multi-output behaviour, physical TV acceptance, and repeatable
performance comparisons. The containers and probes establish mechanisms only.
A virtual-backend `--scale=3` startup attempt did not retain an effective
scale-three desktop in the observed window state, so it does not establish
compatibility with the TV's scaled desktop.

Documentation validation: `pre-commit run --all-files` passed in the Trixie
container on a checkout containing these documentation changes and the current
committed implementation, isolated from concurrent uncommitted development.
The full pre-push stage also passed, including licensing and build/checker
regression tests. These checks do not establish a new production build.

### Resolution method settings follow-up, 2026-09-18

Specify a global resolution control method with Auto as the default and a
per-application override. The handbook now defines the candidate choices,
inheritance versus explicit Auto, separation from the preferred resolution,
verified automatic selection, explicit-method failure and restart-required
status. A detected running game can acquire a profile, but a launch helper
requires a subsequent launch. This is a specification change; method selection
and launch/profile integration remain unimplemented. Acceptance must cover
inheritance changes, explicit Auto, unavailable methods, failed negotiation,
and pending launch without automatic game restarts.

### Plugin-only control of a game the user started, 2026-09-18

Jens set the product constraint for this package: the user starts the game, the
plugin detects it, and the plugin alone obtains the smaller buffer. Launching
the game, relaunching it, and editing the user's game settings are not the
common path; a restart is acceptable only when the user deliberately chooses a
setting that needs one. The mechanism must be invisible to the rest of the
session and to the user, and the effect has to work after installing the
package without the user configuring anything.

That rules out the launch helpers measured above. Gamescope and the protocol
proxy remain recorded evidence of what forwarding can achieve, not the product
route. The experiments below therefore ask a narrower question: acting only as
a loaded KWin effect, what can be done to a game that is already connected, or
that connects while the effect is loaded?

Observed on the development machine's own KWin 6.3.6 with a native probe
effect, inside nested headless `kwin_wayland --virtual` sessions with the real
GPU (Mesa 26.1.2, RADV STRIX_HALO). Each game ran with its own runtime,
configuration and home directory; the session's own settings and the user's
game settings were not touched. Sources are under `build/game-probe/`.

#### The identities the games actually present

| Application | Package version | Backend | `resourceClass` | `resourceName` | Desktop file | Executable at connect |
| --- | --- | --- | --- | --- | --- | --- |
| SuperTuxKart | `1.4+dfsg-5+b1` | native Wayland | `supertuxkart` | `supertuxkart` | `supertuxkart` | `/usr/games/supertuxkart` |
| Extreme Tux Racer | `0.8.4-1` | Xwayland | `Extreme Tux Racer 0.8.4` | `etr` | empty | not separable |

Extreme Tux Racer puts its version number in the window class, so a profile
matching the class would stop matching after a package update. Its instance
name `etr` is the stable field. This is the reason identities are measured
rather than derived from a name.

#### Requests to a game that is already running

Each lever was applied to SuperTuxKart while it was fullscreen and committing
3840 × 2160, on an unchanged 3840 × 2160 output.

| Lever, applied through the effect | What KWin recorded | What the client committed |
| --- | --- | --- |
| `Window::setNextTargetScale(0.5)` | target scale became 0.5 | unchanged 3840 × 2160 |
| `wl_output` mode rewritten to 1920 × 1080 on the game's own resources | events delivered to one resource | unchanged 3840 × 2160 |
| The same plus `wl_output` scale 2 and a rewritten physical geometry | events delivered | unchanged 3840 × 2160 |
| `Window::moveResize()` to 1920 × 1080 | frame geometry became 1920 × 1080 while still fullscreen | still a 3840 × 2160 buffer, now with a 1920 × 1080 viewport destination |

The last row is worse than doing nothing: the game kept rendering at 4K and let
its own viewport shrink the finished image. That is the case the handbook
already refuses to call a resolution reduction. None of these levers reduced
rendering work, which confirms for a real game what the earlier cooperative
test client could not: a client that does not act on scale hints cannot be
persuaded after it has chosen its fullscreen size.

#### The one moment that works: before the client enumerates displays

`OutputInterface::bound()` is emitted when a client binds `wl_output`, before it
has a window and before it enumerates modes. At that point
`ClientConnection::executablePath()` names the program, and
`OutputInterface::clientResources()` reaches only that client's resources.
Sending that one client a different current and preferred mode changes what it
believes the screen is, and nothing else in the session observes a change.

| Case | Told the client | Committed buffer | Destination |
| --- | --- | --- | --- |
| SuperTuxKart, OpenGL renderer | 1920 × 1080 | 1920 × 1080 | 3840 × 2160, fullscreen |
| SuperTuxKart, OpenGL renderer | 2560 × 1440 | 2560 × 1440 | 3840 × 2160, fullscreen |
| SuperTuxKart, OpenGL, desktop scale 3 | 1920 × 1080 | 1920 × 1080 | 1280 × 720 logical, the whole 3840 × 2160 output |
| SuperTuxKart, OpenGL, desktop scale 3 | 2954 × 1662 | 2954 × 1662 | 1280 × 720 logical, the whole output |
| SuperTuxKart, Vulkan renderer | 1920 × 1080 | 3840 × 2160 | unchanged |
| Extreme Tux Racer through Xwayland | 1920 × 1080 | 3840 × 2160 | unchanged |

In every successful row the window stayed fullscreen, covered the output, had
no child surfaces and sat at the surface origin: the shape this effect already
accepts. The scale-3 rows matter because that is the television's actual
configuration. The fourth row shows that an arbitrary calculated size is
honoured exactly, so the existing preset and percentage model can drive this
directly rather than being limited to standard modes.

The two failures have different causes and different consequences.
SuperTuxKart's Vulkan renderer defaults to `vulkan_fullscreen_desktop`, which
takes the compositor's fullscreen size instead of selecting a mode, so no mode
information reaches the decision. Extreme Tux Racer is an Xwayland client:
Xwayland binds the output while KWin starts, before any effect is loaded, and
it is a single client for every X11 application, so rewriting its output would
change the screen for all of them. Neither is a reason to call the mechanism
unsupported; both are named limitations of it.

#### What this mechanism is, and what it is not

It tells one client that the screen has a different current mode. It does not
change the output, the desktop scale, any other client's display information,
or the user's game settings, and it needs no launch helper and no restart: the
effect is loaded before the user starts the game. Its cost is that the game's
own settings screen will offer resolutions only up to the advertised size,
which is visible inside the game even though nothing else in the session sees
it.

It is also not enforcement. A client that ignores mode information, or that
asks the compositor for its fullscreen size instead, keeps its own resolution,
as the two failing rows show. Status must therefore report the advertised size,
the desired size and the committed buffer as three separate observations.

Remaining acceptance for this mechanism: real-session and television runs with
input, pointer confinement and controllers; output and scale changes while a
game holds an overridden mode; restoration when the profile, the method or the
effect is switched off; a second client of the same program; games that
enumerate outputs more than once; multiple outputs; HDR and VRR. The runs above
establish committed buffer sizes in headless sessions and nothing beyond that.

#### Implemented on 2026-09-18

The mechanism above is now in the effect, as `UpscaleModeOverride`, with the
recognized applications in `UpscaleApplication` and its catalogue. Verified by
running the production plugin, not a probe, in a nested headless KWin 6.3.6
with the real GPU:

- SuperTuxKart, its own configuration set to fullscreen at 3840 × 2160, with
  the effect at its factory defaults: committed a 2560 × 1440 buffer on a
  3840 × 2160 fullscreen destination. The effect's own status reported
  "2560 × 1440 requested from SuperTuxKart as its screen mode", supplied input
  2560 × 1440, destination 3840 × 2160, and classified the buffer as eligible.
- The unit tests `upscale-application` cover catalogue integrity, the observed
  identities, case sensitivity, a changed Extreme Tux Racer version and
  program matching by file name. The full native suite passes, 11 of 11.

That run also produced the first named explanation for a refusal of a
conforming buffer: the frame was not scaled because **the render target is
rotated or flipped**. KWin's DRM backend sets `OutputTransform::FlipY` on the
colour attachment it renders into, and KWin's own effects multiply
`renderTarget.transform()` into their matrices instead of refusing it. This is
the [rendering slice's](slice-fsr1-hdr-vrr.md#the-scaler-effective-gate)
scaler-effective gate, recorded here because this package's work is what
exposed it: obtaining the smaller buffer is no longer what blocks a scaled
frame.

Not done, and required before this counts as accepted: the real session and
the television, input and pointer behaviour in a game running at a reduced
mode, output and scale changes while an override is in force, a second client
of the same program, restoration paths, HDR and VRR.

#### Tested against a compositor on 2026-09-19

The mechanism had no automated test: `modeoverride.cpp` was 35.1% of lines,
which was the whole of its construction and none of what it does. The nested
KWin session `upscale-integration` now covers it, and the test client binds
`wl_output` so that the assertions are about the events the compositor sent
rather than about what the effect says it sent. A client is the only thing that
can observe this, and it is what a game reads.

Covered on a 128 × 128 screen: nothing is said while the request is off; a
client binding the output afterwards is told 85 × 85 at Quality; the screen's
own mode comes back to a client that was told otherwise once the request is
switched off, which is the restoration path; unlisted applications are asked
nothing until the user turns them on; a catalogue entry reaches a client
through its program name alone, which is the only identity that exists before
it has a window; the entry's own resolution applies while the global preset is
Automatic and an explicit global choice wins over it; a method of `None`
recognizes the application and asks it for nothing; Native asks for the size
the screen already has, so nothing is said; and a scale-driven method on an
unscaled screen says nothing, because such a screen offers that kind of client
no whole step below one. One case goes the whole way: the client was told
85 × 85, committed 64 × 64 instead, and the effect reported both, which is the
distinction between a request and a result that this package rests on.

`modeoverride.cpp` is now 87.6% of lines. What is left is an output unplugged
while an override is in force and a client that exits before restoration, both
of which need hardware or a second compositor process, and both of which are
already in the acceptance list above. Neither needed either after all: both are
tested in the nested session since 2026-09-28, see
[below](#an-output-that-goes-away-a-program-that-leaves-and-wl_output-version-1-2026-09-28).

Two defects in the request itself came out of reviewing it beside those tests:

- The resources were given KWin's own answer back only when the effect was
  switched off. A changed preset, a changed percentage or an edited application
  list all move what would be asked for, and the resources kept carrying the
  old mode; anything reading them again would have seen a request this effect
  no longer makes. Every reconfiguration now restores them. What a program was
  told is kept separately and outlives that, because it stays true and is what
  explains the size that program is still rendering.
- A request naming a scale was recorded, and its mode half-sent, to a client
  that bound `wl_output` before version 2, which has no scale event. That
  leaves exactly the disagreement between size and scale these methods exist to
  avoid, and reported a request that was never made. Such a client is now left
  alone. This is not covered by a test: the virtual output in the nested
  session has no scale above one, so no advertisement reaches the scale path
  there at all. It belongs with the output and scale acceptance already listed
  above. Covered since 2026-09-28 by a session at scale 2, see below.

Measuring the frames also had a defect the statistics view would have shown:
the slow-tail figure was written `1%% low`, which is printf's escape and not
KLocalizedString's, so the doubled sign would have reached the screen. Found by
asserting on the text rather than on its presence, and corrected. Two more came
from the same reading: a rejected timestamp, repeated or backward, became the
baseline for the next real presentation and inflated its interval; and the
settings page decided whether anything had been measured from the presentation
mode rather than from the rate, so a window change, which restarts the sampling
without clearing the mode, made it report a rate of minus one per second. The
developer view also claimed variable refresh was unobserved, which stopped
being true when the presentation mode became a measurement; it now reports the
frames and the mode the screen presented them in.

#### An output that goes away, a program that leaves, and wl_output version 1, 2026-09-28

The three paths above that had no test now have one in the nested session, so
every pull request runs them. None needed hardware or a second compositor: the
test driver runs inside KWin and switches an output off through KWin's own
output configuration, and the harness starts a Wayland session with two outputs
at scale 2, `upscale-integration-outputs`. What each case asserts is what the
client received on the wire.

- `anOutputThatGoesAwayWhileAdvertised`: a client is told 85 × 85 on both
  outputs; the second is switched off and its global withdrawn; giving the mode
  back still reaches the first (128 × 128 at scale 2); and once the second
  output is back, a client starting then is told 85 × 85 on it again.
- `aProgramThatExitsBeforeRestoration`: a client told 85 × 85 exits; giving the
  mode back passes over it and reaches a client that is still connected; the
  next client is told as before. Runs in both Wayland sessions.
- `anOutputVersionWithoutScaleIsLeftAlone`: at scale 2, `AdvertisedModeAndScale`
  tells a client binding `wl_output` version 2 64 × 64 at scale 1, and a client
  binding version 1 nothing; it keeps KWin's 128 × 128.

Observed in containers/trixie with GCC: `upscale-integration` passed 10 cases
and skipped the 2 that need a second output or a scale;
`upscale-integration-outputs` passed all 3. Each case was then run against an
effect broken on purpose, and failed: without the version check, the version 1
client is told 64 × 64; without watching for outputs added later, a client
starting after the output returns is told nothing on it; without skipping a
program that has gone, KWin crashes (exit 139) as soon as the mode is given
back, in both sessions. The first draft also found an order dependence in the
test itself: an earlier case in the default session leaves the global pixel
threshold at the size of its screen, so these cases state `MinimumPixels=0`.

Switching an output off differs from unplugging it in one respect: KWin keeps
the backend output, so `OutputInterface::handle()` stays valid and `restore()`
sends the real mode to the withdrawn output as well. A real unplug destroys the
backend output, `handle()` becomes null, and `restore()` skips the record by its
own check. The VM production test already takes that path without naming it:
`Test::setOutputConfig` recreates every output, so `reducesAndScales` replaces
the output its client was told about at connection, and unloading the effect
then gives the mode back past an output whose backend object is gone.
`unpluggedOutputIsPassedOver` now names that path: its client is told
256 × 144 on the one output, two new outputs replace it and are both told
256 × 144, and switching the request off gives both back 384 × 216.

Observed in the VM, in containers/wayland-tests against Debian's packaged
KWin 6.3.6: the production test passed all 17 outcomes, engaged and scaling.
Against an effect built without the `handle()` check, KWin crashed with SIGSEGV
in `restore()`, in `reducesAndScales` first, which confirms that case takes this
path, and in the new case run on its own. The harness itself did not build from
the committed tree; see [Wayland conformance](slice-wayland-conformance.md).

### Per-application X11 buffer control investigation, 2026-09-19

Start state: the effect can advertise a mode to selected native Wayland
clients, but its Xwayland application profile makes no resolution request.
Earlier probes did not establish smaller fullscreen X11 buffers on KWin
6.3.6. The current investigation traces the exact Xwayland, KWin, Extreme Tux
Racer and toolkit code before selecting another mechanism.

End state: a source-backed assessment identifies which mechanisms can obtain
the requested original buffer size from the effect, affect only the selected
application, require no patches to other software or user game configuration,
and be enabled by installing a Debian package. A request, a smaller X drawable,
the game's rendering dimensions and the buffer received by KWin are separate
observations. Unsupported enforcement must be stated explicitly.

Scope: inspect the supported versions and current upstream where relevant;
use isolated container probes for promising paths. Exclusions: changes to the
real desktop, user game settings, installed applications, and production
implementation before feasibility is established. Source copies and probes
belong under `build/x11-resolution-research/`.

Dependencies: Xwayland's client isolation and presentation implementation,
KWin's exported window/geometry APIs, the application's resize handling and
the effect's existing input and eligibility contracts. This is further
investigation within the resolution slice; it does not close the supported
scope or full-acceptance gates above.

Planned acceptance: trace the actual game render-size decisions, distinguish
live control from launch-time helpers, evaluate all five constraints, and
record any observed probe results separately from source-derived predictions.
Run the maintained documentation checks for resulting documentation changes.

#### Source findings

Inspected Xwayland 24.1.6 (also compared its current master output code), KWin
6.3.6 and current master, Extreme Tux Racer 0.8.4, SFML 2.6.2, SDL2's X11
event handler, glmark2 2023.01 and Gamescope at
`c50ddfa9b71a75ec8df94bda8cf31d425dbdda24`. Source copies are in the ignored
research directory. Lasting explanations and source links are in the
[X11 resize section](../upscaling.md#per-window-x11-resize-and-fullscreen-emulation)
and [borderless/Gamescope section](../upscaling.md#borderless-windows-and-gamescopes-approach).

- `xwl_randr_crtc_set()` uses `GetCurrentClient()`. Neither the effect's X
  connection nor a separate `xrandr` process can select a mode for the game's
  connection. `_XWAYLAND_RANDR_EMU_MONITOR_RECTS` is server-produced state,
  not an instruction to set the game's internal emulated mode.
- `xwl_window_should_enable_viewport()` tests the actual application window's
  size and output origin against the owning connection's emulated mode.
  Matching sizes enable the smaller-buffer/full-output viewport.
- Tux Racer's `sf::Event::Resized` handler updates `Winsys.resolution` and
  recreates the window. SFML then selects the fullscreen mode on that game's
  own connection. The effect can trigger this with a standard X window
  resize; there is no game-specific function call or game-config edit.
- SFML rejects sizes absent from its fullscreen mode list. SDL delivers
  configure notifications as resize events, but the application decides how
  to update rendering. glmark2's X11 event loop does not handle resize events.
  Consequently the mechanism is reusable but not universal enforcement.
- KWin 6.3.6's `X11Window::configure()` sizes the native X hierarchy to the
  full output. Current KWin reads Xwayland's emulation property and configures
  the client at the emulated size while keeping fullscreen geometry.
- Gamescope creates private Xwayland servers and headless outputs at its
  nested render dimensions, sets the game's `DISPLAY`, and uses ordinary
  `XResizeWindow()` for fullscreen sizing. Its compositor keeps committed
  texture dimensions separate from window geometry and explicitly handles
  borderless games retaining larger swapchains. Its Vulkan WSI layer can
  expose X extents and report out-of-date swapchains, but is application-side
  integration, not a plugin API for existing arbitrary renderers.

#### Observed prototype results

Environment: disposable container based on the maintained Trixie image,
unmodified KWin `4:6.3.6-1`, Xwayland `2:24.1.6-1`, Tux Racer `0.8.4-1`,
SFML `2.6.2+dfsg-2+b1`, glmark2 `2023.01+dfsg-2`, and Mesa llvmpipe
`25.0.7-2+deb13u1`. Each run used a private D-Bus session, home/config/runtime
directories and a 3840 × 2160 KWin virtual output at scale 1. KWin used
QPainter and Xwayland's software path; these are real X11/OpenGL application
and Wayland buffer observations, not GPU, FSR, performance or TV acceptance.

The temporary `x11probe` effect reads the target identity and Width/Height
from its own configuration. It observes the X geometry, KWin fullscreen and
frame geometry, surface buffer/destination sizes and emulated-mode property.
The selected application starts normally; after six seconds the effect acts
on that window. glmark2 starts later while Tux Racer remains open. No changes
were made to game settings, KWin, Xwayland or the production effect.

| Probe operation | Target result | Unrelated fullscreen X11 app |
| --- | --- | --- |
| Observe default Tux Racer | 3840 × 2160 buffer and destination | glmark2: 3840 × 2160 |
| `Window::moveResize()` to 1080p | Game recreates its window; KWin returns it to 4K. Repeating causes window recreation, not stable reduction. | glmark2: 3840 × 2160 |
| Raw XCB resize of target frame/wrapper/client to 1080p | Same recreation/reset failure. | glmark2: 3840 × 2160 |
| Targeted fullscreen event filter plus XCB geometry, 1080p | Stable 1920 × 1080 buffer; fullscreen frame and viewport destination remain 3840 × 2160. | glmark2: 3840 × 2160 while target stays at 1080p |
| Same filter, 1440p | Stable 2560 × 1440 buffer; fullscreen frame and destination remain 3840 × 2160. | glmark2: 3840 × 2160 while target stays at 1440p |
| Select glmark2 itself for the same 1080p operation | X drawable and received buffer become 1920 × 1080, but destination is also 1920 × 1080 and no emulated mode exists. Its own renderer still reports 4K; this is not accepted rendering reduction. | Tux Racer stays at 3840 × 2160 |
| Borderless `setNoBorder()` and `moveResize()` on glxgears | Stable 1920 × 1080 original buffer and render viewport in a borderless 1920 × 1080 window. No fullscreen enlargement or RandR emulation was claimed. | Later fullscreen glmark2: 3840 × 2160 buffer and viewport |

The filter handles the selected window's EWMH fullscreen request through
`X11EventFilter`. It calls `X11Window::setFullScreen()` while native geometry
updates are blocked, unblocks without flushing the full-size configure, and
configures the X frame, wrapper and client itself. It also intercepts that
window's later configure requests. Tux Racer's ordinary resize handling then
produces its own RandR request, and Xwayland's existing viewport takes over.
The generic implementation contains only configurable identity matching and
window-system operations. The prototype is deliberately incomplete: it does
not yet reconcile all cached geometry, EWMH state combinations or restoration.

Successful run directories include `run-filter-1920x1080-1789810444`,
`run-filter-2560x1440-1789810515` and
`run-filter-1920x1080-1789810649` under the research directory. In the last,
apitrace independently observed real Tux Racer `glViewport` calls changing
from 3840 × 2160 to 1920 × 1080, followed by 1,267 swaps after the last smaller
viewport call. The same run recorded glmark2's real viewport calls at
3840 × 2160 and 2,413 swaps. Reconstructed initial-state calls marked `fake`
were excluded from the viewport evidence. The inspected Tux Racer trace had
no framebuffer binds, framebuffer blits or renderbuffer-storage calls, and no
4K render-size texture allocations among its `glTexImage2D` calls. This
supports original smaller rendering in the observed menu sequence, not every
scene or internal target in every application.

The borderless run `run-borderless-1920x1080-1789810864` selected glxgears by
its observed caption. It recorded a real 1920 × 1080 viewport call followed
by 14,424 swaps; later fullscreen glmark2 retained real 3840 × 2160 viewport
calls and buffers. Before removing its decoration the initially output-sized
glxgears window had a 3840 × 2135 content area. This proves cooperative
ordinary-window resizing with a second X11 implementation, but is not a
second game, a completed output-filling presentation path or an input test.

The negative glmark2 case was repeated with caption matching and apitrace in
`run-filter-1920x1080-1789810955`. Its actual viewport remained 3840 × 2160
while the X drawable and KWin buffer were 1920 × 1080. This is a concrete
counterexample to treating the received buffer size alone as proof of correct
lower-resolution rendering. The test scene was a clear, so it establishes the
viewport mismatch rather than a visual judgment of cropped game content.

Instrumentation/setup limits: initial runs with incomplete X11 socket/plugin
setup are excluded. A simple GL symbol observer produced no measurements;
SFML resolves GL through `dlopen`, and apitrace's library redirection was used
instead. Both traced applications presented throughout the observation but
apitrace's signal handler faulted during the harness's forced termination.
Untraced runs ended on the harness's SIGTERM. These are not clean-exit or
effect-unload acceptance results. An initial borderless probe did not match
glxgears because that application did not set WM_CLASS; the successful run
used the actual caption instead. These identity choices are probe configuration,
not special cases in the resize mechanism.

#### Assessment against the requested constraints

The per-window resize/filter path is feasible inside an effect, and the
observed positive runs isolate it to the selected application without any
patches or user game configuration. It uses APIs already shipped with KWin
6.3.6. The follow-up below demonstrates installation and automatic loading of
a research Debian package; the production package is unchanged. Its confirmed
fullscreen compatibility class is a client which responds
to resize and selects its own emulated fullscreen mode. Broader toolkit/game
coverage includes the SDL borderless case below; the glmark2 counterexample
prevents a universal claim.

Borderless window resizing is an additional candidate requested by Jens. It
can avoid fullscreen mode selection for clients which follow ordinary window
resizes. Enlarged presentation and input mapping belong with the
[rendering slice](slice-fsr1-hdr-vrr.md#aspect-ratio-and-integer-scaling); obtaining and validating the
original smaller buffer remains owned here. The production effect currently
requires fullscreen coverage and cannot accept that path without integration.

Documentation validation: `python3 -B tools/run-checks.py docs --base HEAD`
passed both configured pre-commit stages in the maintained Trixie container.
The first attempt failed because Ruff tried to use an unwritable cache outside
`build/`; setting `RUFF_CACHE_DIR` to the research directory's cache fixed the
check environment. These were documentation-only checks. Production builds,
the full regression suite, production-package checks, neon and hardware tests
were not run for this investigation. The separate research-package check is
recorded below.

Remaining: integrate a selected method with production settings and truthful
result reporting; test
event/cache ownership and restoration, output/scale changes, input and
confinement, focus and replacement windows, unsupported modes and clients,
both supported KWin versions, package installation, and hardware acceptance.

Follow-up feasibility checks: package the temporary effect as a local research
Debian package and load it through KWin's normal installed-plugin path. Repeat
the target/other-client test, then exercise configuration changes and disabling
the method. Broaden the ordinary-window resize probe to another game/toolkit
where available. These checks establish delivery and lifecycle feasibility;
they do not substitute for production integration or close this slice's wider
release and hardware acceptance criteria.

#### Installed-package and lifecycle results

The follow-up used another disposable container from the same maintained
Trixie image. The temporary effect was packaged as
`kwin-effect-upscale-x11-probe_0.0.1+research_amd64.deb`, with its library in
the distribution's Qt 6 KWin plugin directory and target/size defaults in
`/etc/xdg/x11probe.ini`. `dpkg --install` succeeded. A new isolated KWin
session loaded the effect from that installed path, without `QT_PLUGIN_PATH`
and without a per-user effect-enable entry or initial probe configuration.
The metadata's enabled-by-default setting and packaged defaults sufficed.
This is a local research package, not a release or the production package.

`run-installed-1789811381` under the research directory contains the completed
run and traces. `run-installed.py` writes only the effect's configuration when
changing requests; neither game receives resolution arguments or game-setting
edits. Tux Racer starts normally; fullscreen glmark2 starts twelve seconds
later and remains open throughout subsequent transitions.

| Phase | Tux Racer buffer and real GL viewport | Completed swaps in viewport phase | glmark2 |
| --- | --- | --- | --- |
| Initial default | 3840 × 2160 | 279 | Not started yet |
| Installed effect's default request | 1920 × 1080 | 834 | Starts at 3840 × 2160 |
| Change effect request | 2560 × 1440 | 474 | 3840 × 2160 |
| Disable method | 3840 × 2160 | 454 | 3840 × 2160 |
| Re-enable at 1080p | 1920 × 1080 | 415 | 3840 × 2160 |
| Unload effect, then reload in observe mode | 3840 × 2160 | 592 | 3840 × 2160 |

Tux Racer's logical fullscreen frame and surface destination remained
3840 × 2160. glmark2's viewport stayed at 3840 × 2160 across 7,231 completed
swaps, and every recorded glmark2 buffer/destination had that size. An
independent RandR query still reported a 3840 × 2160 current screen.
The harness closed both windows through their normal window-manager close
requests; both processes exited with status zero and the traces contain no
termination-handler faults. This supersedes the earlier forced-termination
limitation for this particular fullscreen lifecycle sequence.

The prototype records affected windows with guarded pointers. Disabling or
unloading stops its interception and restores native fullscreen dimensions;
the game then recreates its normal-resolution window. This establishes one
working restoration sequence, not complete ownership across monitor changes,
all EWMH state combinations or other clients. The protocol still depends on
application cooperation and the production integration remains open.

`verify-installed.py` checks the expected six viewport phases, continuing
swaps in each phase, repeated target buffer observations, all unrelated-client
samples, restoration after unload/reload and clean exits. It passed against
these completed logs. `dpkg --verify kwin-wayland kwin-common xwayland
extremetuxracer` produced no discrepancies; `cmp` confirmed that the installed
probe library matched the tested build. As in the earlier container setup,
the container's KWin file capability was removed to permit running the
isolated session; this is a container-execution accommodation, not part of the
resolution-control method or Debian package.

#### Independent SDL game and research conclusion

The additional game is SuperTux `0.6.3-3` using SDL `2.32.4+dfsg-1`, explicitly
running through SDL's X11 backend. It starts with its default window and no
resolution arguments. The same generic borderless operations first request
3840 × 2160, then 1920 × 1080 through effect configuration. No application
code or settings are edited. `run-borderless-3840x2160-1789811448` records
both corresponding received buffer sizes. The real default-framebuffer
viewport follows the two sizes, with 286 completed swaps at 4K and 754 at
1080p. Later fullscreen glmark2 retains a 4K buffer and viewport across 1,827
completed swaps. This run used the original forced-stop harness, so its
tracer termination faults are not clean-exit evidence.

The trace also shows SuperTux rendering an intermediate framebuffer at
1368 × 769 in both phases. Consequently this verifies the requested window
buffer and presentation viewport; it does not establish a proportional
reduction in the game's internal rendering work. Source inspection confirms
that its SDL resize handler updates `window_size` and reapplies video
configuration. Borderless fullscreen enlargement and input remain separate
integration work, as described above.

The requested research outcome is established: at least one mechanism can be
implemented in a KWin effect, selectively obtains the configured Tux Racer
buffer, preserves the unrelated fullscreen application's normal resolution,
requires neither external patches nor user game reconfiguration, and loads
from a Debian-installed plugin. Standard targeted resizing is also reusable
with a different toolkit and game in borderless mode. This conclusion closes
the feasibility question for cooperating clients; it neither claims universal
forcing nor closes this slice's production, compatibility and hardware gates.

The handbook now preserves the exported API sequence, the assessment against
all five constraints, borderless and Gamescope boundaries, and the required
lifecycle test sequence. Earlier statements that Xwayland cannot be addressed
separately have been narrowed to the production Wayland mode-advertising path.
The prototype's observed results remain here; they do not change the production
catalogue's `None` method for Tux Racer.

### Left 4 Dead 2 against X11Resize, 2026-09-19

**Concluded: this client cannot use the method, and the reason is not its
refusal to resize.** The measurements below were taken before that was
established; the conclusion is stated here first because it is what the entry
and the handbook have to carry.

Observed on pcjensd, KWin 6.3.6 Wayland, one output DP-3 at 3840 x 2160 scale
1.45, RTX 5090 on NVIDIA 615.71.09. Left 4 Dead 2, Steam build 23990068, the
native Linux Source build, launched normally from Steam. Its stored settings
were read from `left4dead2/cfg/video.txt` rather than from the menu:
`setting.fullscreen` `1` and `setting.nowindowborder` `0`, so the game was in
exclusive fullscreen and not borderless, and `setting.defaultres` 2560 with
`setting.defaultresheight` 1440 against a 3840 x 2160 output.

That combination is the only one that tests anything. A game asking for the
mode the output already has gives Xwayland nothing to emulate, and an absent
emulation then means nothing at all. Two earlier runs were inconclusive for
exactly that reason and were read as evidence before the configuration was
checked.

With a genuine mode change to make, sampled once a second:

    20:49:59  win=3840x2160  EMU=ABSENT
    20:50:00  win=2560x1440  EMU=ABSENT   the game applied its own setting
    20:50:01  win=3840x2160  EMU=ABSENT   forced back within one second

`_XWAYLAND_RANDR_EMU_MONITOR_RECTS` was absent at every sample of every run:
during startup, at the game's own non-native resolution, under our request, and
in steady gameplay. **Source sets its window size and never asks RandR for a
mode**, so Xwayland establishes no per-client emulation, KWin's fullscreen
handling returns the window to the output size, and the game renders the
output's resolution whatever its own setting says.

Three consequences, all of them measured rather than reasoned:

- `X11Resize` cannot work for this client. It accepts the resize immediately -
  asked for 2560 x 1440 it supplied exactly that buffer and held it for the
  full three seconds - but without the emulation the window stops covering the
  output, which is a failed trial under this project's own rule whatever the
  buffer says.
- The user configuring the game themselves does not work either, so the
  `UserConfigured` method specified in the handbook does not rescue this title.
  The same forcing defeats the game's own menu.
- The game therefore renders at output resolution on a 4K screen no matter what
  is selected, which is a performance problem belonging to the game and the
  window manager, not to this effect. `scaling=0` throughout every observation.

This is a property of the engine, not of the title: every native Source game
shares the `hl2_linux` identity and this behaviour. Whether other SDL2 clients
behave the same way is not established here.

**What would be needed to reach such a client** is for the compositor to accept
a window smaller than its output as the fullscreen presentation, scale it up
itself, and transform input to match. The emulation currently supplies all
three for free. Doing without it is KWin work rather than effect work, and the
input mapping is the part that decides whether it is feasible at all; a smaller
buffer whose pointer lands in the wrong place fails the trial rule as surely as
a window that does not cover the screen.

#### The measurements this conclusion was drawn from

Observed on pcjensd: KWin 6.3.6 Wayland session, one output DP-3 at
3840 × 2160 with scale 1.45, RTX 5090 on NVIDIA 615.71.09, effect build
`0.1.0+git20260919.759c8a4993-dirty`. Left 4 Dead 2, Steam build 23990068, the
native Linux Source build (`hl2.sh` → `hl2_linux`), launched normally from
Steam through pressure-vessel. Profile: `WindowClass=hl2_linux`,
`Instance=hl2_linux`, `Method=X11Resize`, `Preset=Quality`, giving a
2560 × 1440 request.

**Identity.** `hl2_linux` for both class and instance, read from the running
window. This is the Source engine binary, not the game: every native Source
title shares it, so the entry cannot be specific to Left 4 Dead 2. The window
title does name the game, but titles are excluded as identity because they
carry save-game and player names.

**The request is followed, once the window has settled.** The attempt made when
the window appeared failed twice and latched. Reapplying settings while the game
was running produced, within two seconds:

    Desired: 2560 × 1440 requested from Left 4 Dead 2 as its X11 window size
    Supplied input: 2560 × 1440
    Destination: 3840 × 2160

So Source does act on an external X11 resize. The startup failure was the
loading-transition discard this slice already describes, and the single retry
in `x11resolution.cpp` was not enough to outlast it. Whatever else is decided,
the method is not inapplicable to this engine.

**It was refused for presentation, not for size.** The refusal on that frame was
`ResizedSurface` — "the window's surface is displayed at a different size than
the window". The 1440p buffer was being presented stretched into the 3840 × 2160
window, so Xwayland was performing the enlargement itself rather than leaving a
1440p window for the effect to scale. Of the two conditions this slice records
for fullscreen presentation — an emulated mode on the client's connection, and
native X geometry matching that mode at the output origin — the second was not
satisfied. The validation in `x11resolution.cpp` therefore rejected the result,
took its one retry, refused, and restored normal geometry; the game returned to
3840 × 2160.

**The restore did not leave the window covering the output.** Sixteen seconds
later the supplied buffer was 993 × 748 and the window was no longer fullscreen.
Under the trial rule an image that stops covering the screen is a failure
outright, so this run is recorded as failed even though the buffer did shrink.

**Not established.** Whether the presentation condition can be met for this
client at all; whether more than one retry, or a request deferred until after
the first map has loaded, changes the outcome; and whether the small window
after restore is a fault in the restore path or the game reacting to it.

**A separate problem, not caused by the effect.** The game produced roughly
18–24 frames per second at 3840 × 2160, dipping to about 3, with a worst frame
of 6.7 seconds. `scaling=0` throughout: the effect never composited a scaled
frame, so it is not in this path. The GPU was at 16% and the X11 GL renderer
resolves to the RTX 5090, so the hardware is present and idle. The cause was not
established — the game being unfocused while the session was driven from another
window, Source's own GL path on this driver, and the container runtime are all
candidates, none tested. Until this is understood, no frame-time comparison from
this machine can support a preset, which under the submission rule means the
entry's preset stays `Automatic`.

#### Why the mode is never set, and who would have to own the scaling

Read on 2026-09-19 from the captured evidence only — no new run against the
game, no tracer attached to it. Sources: the xtrace and strace logs under the
ignored `build/research/traces`, SDL at `release-2.0.14` and
`release-2.32.x` in the research checkout, `xserver-24.1.6/hw/xwayland`, and
KWin 6.3.6 as installed here — its headers under `/usr/include/kwin` and
`libkwin.so.6.3.6`.

**The client does reach SDL's mode-setting code, every single time, and is
turned back one request short of the mode change.** Fifteen fullscreen state
changes appear in the trace — eight `_NET_WM_STATE_FULLSCREEN` adds, seven
removes — and each one is preceded, within a millisecond and with nothing in
between, by exactly `RRGetScreenResources`, `RRGetOutputInfo` and one
`RRGetCrtcInfo`. That triple is the opening of `X11_SetDisplayMode`
(`src/video/x11/SDL_x11modes.c:983-994` at 2.0.14, unchanged in 2.32). Its
fourth request, `RRSetCrtcConfig`, never follows. No other SDL function emits
that triple once per fullscreen call: `X11_InitModes_XRandR` also reads the
primary output and asks for two CRTC infos, and `X11_GetDisplayModes` asks for
one per mode, which is the single burst of thirty-eight at 741.588.

Since SDL 2.0.16 the function returns between those two requests when the CRTC
is already in the wanted mode — commit `25cd749ad`, Simon McVittie, 2021-08-12,
written because setting a redundant mode on Xwayland could disable the CRTC
for good. The traffic stops exactly there. **So the mode SDL asked for is the
mode the output already has, 3840 x 2160.**

The path that got there is exclusive fullscreen, not `FULLSCREEN_DESKTOP`.
Desktop fullscreen calls `SDL_SetDisplayModeForDisplay(display, NULL)`, which
compares the desktop mode against the current one and returns before any X
traffic, so it can never produce the triple. The first triple also arrives four
milliseconds after the thirty-eight-mode enumeration, which is the lazy
enumeration `SDL_GetClosestDisplayModeForDisplay` triggers on that same path.

The game's own resolution in this run was 2560 x 1440, twice over: the D3D9
device is created at that size (`game-stdout.log:68`), and the size hints SDL
writes when it makes the window non-resizable again carry
`min = max = 0xa00 x 0x5a0`, which is SDL's stored windowed size. **The engine
asks for a fullscreen window at the desktop mode and renders its own resolution
into whatever window it gets.** Resolution and display mode are separate
decisions here, and only the window size follows the menu.

Nothing in that decision is reachable from outside the process. The mode comes
from `window->fullscreen_mode`, written only by `SDL_SetWindowDisplayMode`, or,
when that is unset, from the window's windowed size; `GetClosest` then maps it
onto the server's list. All of it is client state. The server's list is not the
obstacle either: Xwayland offered 2560 x 1440 as mode `0x3f`. The one input a
compositor does feed is `_NET_SUPPORTING_WM_CHECK`: without it SDL takes
`X11_BeginWindowFullscreenLegacy` (`SDL_x11window.c:1463-1490`) and covers the
screen with an override-redirect window of its own. That still sets no mode,
and it would mean telling every X client in the session that there is no EWMH
window manager.

Not established: which library the process loaded. strace shows the game
opening `steam-runtime/pinned_libs_32/libSDL2-2.0.so.0` immediately after
`execve` of `hl2_linux`, and the host's `libSDL2-2.0.so.0.3200.4` opened only
by the runtime's `ldconfig`. Both the pinned Steam Runtime build and 2.32.4
contain the same early return, and both reach it only because the requested
mode equals the current one, so the conclusion holds either way.

**What Xwayland's per-client emulation is.** Four separate mechanisms, all
started by the client's own `RRSetCrtcConfig` (or a VidMode switch):

1. `xwl_randr_crtc_set` (`xwayland-output.c:1048`) stores the mode per client
   and output and deliberately does not call `RRCrtcNotify`, so the RandR state
   every other client sees is untouched — the comment at `:1074` says so.
2. `_XWAYLAND_RANDR_EMU_MONITOR_RECTS`, one `x, y, width, height` per emulated
   output, is written on every toplevel that client owns and on later ones as
   they are realized (`xwayland-output.c:437-489`, `xwayland-window.c:1512`).
3. That client alone receives a synthetic `ConfigureNotify` for the root with
   the emulated size, and an `RRScreenChangeNotify` if it asked for one
   (`xwayland-output.c:537-566`). The root's real size never changes; only the
   events lie.
4. The viewport: when the client's toplevel sits exactly at the output origin
   and is exactly the emulated size, Xwayland attaches a `wp_viewport` with
   source the emulated size and destination the output size, and records
   `viewport_scale = emulated / output` (`xwayland-window.c:548-616, 438-467`).

The input adjustment is that same scale applied to everything that comes back
through the enlarged surface: absolute pointer positions
(`xwayland-input.c:674`, with the drawable origin added at `:670-678`),
relative motion accelerated and unaccelerated (`:647`, `:710`), touch
(`:1476`, `:1519`) and tablet position and tilt (`:2221`, `:2268`).

Note the gate in the fourth mechanism: the window has to *be* the emulated
size. Under EWMH fullscreen the window manager decides that, and KWin sizes it
to the output. **KWin 6.3.6 does not know the property at all** — the atom is
absent from `atoms.h` and the string appears in neither `kwin_wayland` nor
`libkwin.so.6.3.6`. So even a client that does set a mode gets the enlargement
only if something else holds its window at the emulated size, which is what
this effect's X11 resize does and why the earlier prototype saw Xwayland
performing the enlargement itself.

**What KWin would have to do to provide both itself.** The pointer focus path
already carries a matrix: `PointerInputRedirection::focusUpdate` passes
`Window::inputTransformation()` to
`SeatInterface::notifyPointerEnter(surface, position, QMatrix4x4)` — both calls
are in that function in the shipped library, the declarations are
`window.h:829` and `wayland/seat.h:252` — and KWin refreshes it through
`setFocusedPointerSurfaceTransformation` when the focused window's geometry
changes. A scale would fit in that matrix. But `Window::inputTransformation()`
is a translation by minus the window position and nothing else — identity
followed by `QMatrix4x4::translate` in the disassembly — it is neither virtual
nor settable, and no effect API reaches it.

The rest of the input path does not take a matrix at all:

- `Window::mapToLocal` (`window.h:640`) feeds `Window::hitTest`,
  `PointerInputRedirection::applyPointerConfinement` and
  `updatePointerConstraints`, so the confinement and lock regions a game states
  in its own coordinates would land in the wrong place — and a first-person
  shooter locks the pointer.
- `SeatInterface::notifyTouchDown` (`seat.h:531`) takes a surface position and
  no transformation.
- `SeatInterface::relativePointerMotion` (`seat.h:369`) is handed the raw
  delta. Xwayland scales that delta; whether KWin should is a decision, not a
  detail, because it is what the game's mouse look feels like.
- The window's input region would have to cover the presented area rather than
  the X window, or the pointer would reach only the top-left 2560 x 1440 of the
  screen.

Effects have nothing for any of it: `EffectsHandler` offers
`startMouseInterception` with `Effect::windowInputMouseEvent`, which takes all
input away from the window rather than transforming what reaches it, plus
shortcut registration; `EffectWindow` exposes no input surface. The scene holds
the concept the input path lacks — `Item::setTransform`, `Item::mapFromScene`,
`SurfaceItem::setDestinationSize` — but input mapping does not go through the
scene.

**So the fourth link is an upstream KWin change, and it is a legitimate
answer.** Two shapes, which are worth keeping apart:

- Honouring `_XWAYLAND_RANDR_EMU_MONITOR_RECTS` when sizing a fullscreen X11
  window. Small, self-contained, and it makes Xwayland's existing emulation —
  enlargement and input mapping both — work under KWin for clients that do set
  a mode. It does nothing for Source, which never sets one. Worth proposing on
  its own merits.
- A per-window presentation scale that the input path honours: the focus
  matrix, `mapToLocal`/`mapFromLocal`, hit testing and input region, pointer
  confinement and constraints, relative deltas, touch and tablet. The tidy form
  is to map input through the same transform the scene already applies to the
  window item, so one transform serves picture and pointer.

With either in place the X server's own answers stay consistent, because
Xwayland reconstructs root coordinates as the drawable origin plus the
surface-local position it is handed. That is exactly as shallow as Xwayland's
own emulation, which never changes the real root size either.

## Remaining work

- For Jens to file, moved from the open list on 2026-10-03: the KDE report on
  an X11 window withdrawn right after mapping that stays mapped on KWin 6.6
  (item 2e); its text and reproducer are under
  [report prepared for KDE](#report-prepared-for-kde-a-window-withdrawn-at-once-stays-mapped-item-2e-2026-09-29).
- For Jens to file with it, moved from the open list on 2026-10-03: the
  proposal that KWin tell effects when a client creates its `xdg_output`,
  the lasting fix of item 15; its text is under
  [proposal prepared for KDE](#proposal-prepared-for-kde-telling-effects-when-a-client-makes-its-xdg_output-item-15-2026-10-03).

### SuperTuxKart in all six presentations, 2026-09-21

This slice owns the handbook's hard requirement
[SuperTuxKart in every presentation it offers](../upscaling.md#supertuxkart-in-every-presentation-it-offers):
native Wayland and Xwayland, each with OpenGL fullscreen, Vulkan borderless
and Vulkan exclusive fullscreen. The game keeps its own settings, the buffer
KWin receives is smaller, the output capture shows it correctly enlarged, and
one automated command runs all six cells.

| Cell | Through the effect, nested session, 2026-09-21 | Real session, 2026-09-21 |
| --- | --- | --- |
| Wayland, OpenGL, fullscreen | 2560 × 1440 by the advertised mode; FSR 1 to 3840 × 2160 | Passed: 2560 × 1440 by the mode Auto told at bind, FSR 1, 110/s; picture and pointer confirmed by Jens |
| Wayland, Vulkan, borderless | 2560 × 1440 by the surface scale the advertisement falls back to; FSR 1 | Passed: 2560 × 1440 by the surface scale, FSR 1, 111/s |
| Wayland, Vulkan, exclusive | 2560 × 1440 by the advertised mode, not asked for a scale; FSR 1 | Passed: 2560 × 1440 by the mode, FSR 1, 110/s |
| Xwayland, OpenGL, fullscreen | 2560 × 1440 by the X11 resize (Auto); FSR 1, pointer mapped | Passed: 2560 × 1440 by the X11 resize, presented by the effect with pointer mapped, FSR 1, 110/s; confirmed by Jens |
| Xwayland, Vulkan, borderless | The same | Passed, the same; confirmed by Jens |
| Xwayland, Vulkan, exclusive | The same | Passed, the same |

The real-session runs: Jens's KWin 6.3.6 session, build 2026-09-21T20:17:41Z, a
3840 × 2160 output, SuperTuxKart 1.4 with its entry's Wayland fullscreen slot
on Auto (Jens's own list), resolution Custom at the global 66.67 %. Before each
run the game's own settings were put back to fullscreen at 3840 × 2160, with
only the renderer (command line) and `vulkan_fullscreen_desktop` differing per
cell. No output capture was compared yet.

**Open: the game stores what it was told.** SuperTuxKart writes the mode it
ran at back into its own configuration on exit (`irr_driver.cpp:439-451` picks
the closest offered mode to its stored size, `622-627` stores the size it
renders at, `main.cpp:2791` saves). After cell 1 it stored 2560 × 1440, after
cell 2 `real_width` 1280 × 720 with 2560 × 1440 rendered, and the renderer the
command line named. The next start then asks for that size: at Native it would
stay small, and after Performance it would stay at 1920 × 1080 under Quality,
because SDL offers that size among its emulated modes. The effect never writes
to a game, so this has to be answered from the compositor side.

Answered from the compositor side, 2026-09-28, with what the effect already
does. At Native it asks for nothing smaller, and a smaller buffer the game
kept from an earlier run is still enlarged with FSR rather than left to KWin's
plain stretch (`eligibility.cpp`, decided by Jens on 2026-09-21). Under any
other preset the game gets what it saved, which SDL offers among its emulated
modes and the effect cannot take out of that list; what it can do is say so.
The on-screen display draws a supplied size that is not the chosen one in the
warning colour (`upscaleDrawsTheChosenSize()`), and the status names the
requested size beside the supplied one. What is left is wording that tells the
player to choose the size in the game, which belongs with the text review
(items 43 and 44 of the open list).

These runs used the production plugin with the shipped catalogue, the display
switched off, SuperTuxKart's own settings at fullscreen 3840 × 2160 and only
the renderer and `vulkan_fullscreen_desktop` changed per cell, in a nested KWin
6.3.6 on its virtual backend with the real GPU. They checked the committed
buffer and the effect's status, not yet an output capture against the game's
frame, which the requirement also asks for.

Changing the resolution during play, Quality to Performance to Native to
Quality: the Vulkan borderless cell followed each step without a restart. The
OpenGL cell kept 2560 × 1440, as a bind-time advertisement must, and until this
change the status still named the old request as current; it now says which
size applies from the next start.

Two defects in shipped code stood between this cell and a smaller buffer, and
are fixed in the working tree:

1. **Auto asked only while the display was shown.** A window drawing at full
   size is resolved as the candidate only when something asks for the
   candidate during a paint, and for such a window only the display did. The
   effect now resolves the candidate at the start of every output's paint.
   The integration test missed it because its driver asked `isActive()` from
   inside the effect's paint, which resolved the candidate as a side effect;
   the driver now asks where KWin asks.
2. **An advertisement shut the surface scale out.** `autoRatio()` acted only on
   Auto. A slot that names an advertisement now falls back to the surface scale
   for a window the advertisement did not reach, and never asks a window it did
   reach. The status names the surface scale when that is the request standing.

**The earlier reading of SDL 2 was wrong.** This slice, application profiles and
`waylandscale.h` say that SDL 2 never implemented `wp_fractional_scale_v1`. SDL
2.32.4 binds it for every window (`SDL_waylandwindow.c`, `Wayland_CreateWindow`)
and acts on it for a window created with `SDL_WINDOW_ALLOW_HIGHDPI`, which
SuperTuxKart sets for both renderers. For a window that is not in exclusive
fullscreen, `GetBufferSize()` makes the buffer the window size times the
preferred scale, and `ConfigureWindowGeometry()` sets a viewport back to the
window size. A changed scale sends `SDL_WINDOWEVENT_RESIZED`. SuperTuxKart's
`CIrrDeviceSDL::handleNewSize()` then sees a new native scale, and
`GEVulkanDriver::OnResize()` rebuilds the swapchain from
`SDL_Vulkan_GetDrawableSize()`. Exclusive fullscreen takes its buffer from the
selected mode and ignores the scale, so the OpenGL cell still needs the
advertised mode. The earlier scale test, `stk-lever-scale`, ran the OpenGL
renderer only, which is why it saw no effect.

Observed on 2026-09-21 with the game probe, not yet with the effect: a nested
KWin 6.3.6 on its virtual backend at 3840 × 2160 with the real GPU, and
SuperTuxKart 1.4 with `render_driver="vulkan"`, `vulkan_fullscreen_desktop="true"`,
fullscreen at 3840 × 2160 and `SDL_VIDEODRIVER=wayland`. The window committed
3840 × 2160. After `Window::setNextTargetScale(0.5)` the client received
`preferred_scale(60)`, kept its viewport destination at 3840 × 2160 and
committed 1920 × 1080, and the window stayed fullscreen at 0,0 3840 × 2160.
The log is `build/game-probe/stk-vk-scale.log`.

**All six cells automated, 2026-09-29** (item 16 of the open list, as agreed
with Jens on 2026-09-28). `tools/check-supertuxkart.py` runs them in the
conformance machine with the game test image (`containers/game-tests`): a
compositor per cell at 3840 × 2160, the effect at Quality, the check's own game
list (`autotests/data/game-tests/kwinupscalerc`, the shipped entry), and
SuperTuxKart 1.4 with a fresh `config.xml` naming only the renderer and
`vulkan_fullscreen_desktop`, started with `-R --track=lighthouse --numkarts=1`.
Once the effect reports that it enlarges the game, the probe stops the game with
SIGSTOP, so that every picture shows one frame, captures the output through
ScreenShot2, unloads the effect and captures again. The stopped game cannot
take its size back, so the second capture is KWin alone drawing the same buffer:
on Wayland its plain stretch, for X11 the 2560 × 1440 frame unscaled in the
window's corner, from which the stretch is computed bilinearly. A cell passes
when the buffer is 2560 × 1440 drawn to 3840 × 2160, the effect still scales at
the capture, the capture looks like the stretch (thumbnail difference under 6
of 255) and has at least 10 % more detail (mean Laplacian), and fails, or is
reported as not run, otherwise.

The run of 2026-09-29, effect from the working tree: all six passed, each
supplying 2560 × 1440, with the effect's capture 25 to 29 % sharper than the
stretch and 0.03 to 0.15 apart from it. The effect classifies every cell as
fullscreen, both Vulkan kinds included. Found on the way, and fixed in the
check rather than read as the effect's fault: captures of a running game show
different frames (the timer read 00:00.308 on the screen and 00:00.558 in the
window), and a reading taken after a window capture described that offscreen
draw rather than the screen; hence the stopped frame and the reading before the
pictures. X11 goes through the session proxy, as Plasma routes it, with the
tests running as the guest's user, which the proxy requires.

KWin sometimes draws no frame after the game is stopped, so the first capture
never comes: three times in 26 stopped cells, in a Wayland OpenGL, a Wayland
Vulkan and an Xwayland OpenGL cell, once for over two minutes. A control of
twelve sessions, six with the effect and six without it, stopping the game 40
seconds in rather than five seconds after the effect first enlarges it,
captured every time within one and a half seconds, so nothing points at the
effect. The probe now stops the game a second time five seconds later when the
first capture gets no answer within a minute, and the report names the stall;
the run after that passed all six cells with one stall retried. Not driven by
the check: changes made inside the running game and effect settings changed
during play, which stay with the checks in Jens's session.

Next, in order:

1. The six cells in Jens's real session, one by one, with the installed build.
2. A matrix test that runs all six cells with the production plugin in a
   nested KWin and checks both the buffer and an output capture against the
   frame the game drew.
3. Changes made inside the game while it runs: fullscreen off and on, and the
   Vulkan renderer's live switch between borderless and windowed.
4. Asked by Jens on 2026-09-21, for later: the test runs bring their own game
   lists with the configurations each needs, loaded through the settings
   page's import, instead of depending on the list the package ships.

### Auto announces the mode to identified programs, 2026-09-21

Cell 1 in Jens's session, with SuperTuxKart's Wayland fullscreen slot on Auto,
stayed at 3840 × 2160: Auto said nothing at bind, and SDL 2's exclusive
fullscreen fixes its buffer from the mode it saw at start (window->fullscreen_mode,
`SDL_video.c:1791-1801`) and ignores the fractional scale Auto asked for after.
Jens: Auto has to do the right thing, without knowing the game, and means the
same whether an entry or the global profile answers. Decided: Auto tells the
program the smaller mode at bind, as the advertised mode does, and keeps the
fractional scale for a window that still draws at full size. KWin's own
clients are excepted: Xwayland, one connection for every X11 program, and the
input method and screen locker. The global profile's Auto now also resizes an
unlisted X11 window once All applications is checked, which keyFor() had
never allowed (found by the review of 88b96c6). A
window that already draws smaller without anything asked of it is not asked at
all, under Auto as under an advertisement. Still to do: a program that sizes a
plain window from the mode, now told a smaller one, has to be presented over
its screen rather than left small.

### Auto, and the lever it would use

The settings model in
[application profiles](slice-application-profiles.md#one-method-is-six)
gives every presentation slot an `Auto` value, and Auto is a method of its own
rather than a choice among the existing ones. Its X11 half is the resize this
slice already implements, with verification and a revert. Its Wayland half is
the fractional scale described under
[a reversible Wayland lever](#a-reversible-wayland-lever-for-auto-2026-09-20),
and none of it is measured yet.

In order: confirm that `Window::setNextTargetScale()` is reachable from an
effect on v6.3.6 without patching KWin, because the route is closed for the
supported target if it is not; run the seven-item bench; then implement the
ladder if the bench supports it. The incoherent advertisement that review found
— a falsified `wl_output.mode` beside a truthful `xdg_output` — is a defect in
shipped code and is fixed on its own schedule, not as part of Auto.

### A game that never exits

Asked for by Jens on 2026-09-19. A game can disappear without warning —
`kill -9`, a driver fault, a crash inside the engine — and everything this
slice arranges for it has to survive that: the advertised mode a client was
told, the X11 window size that was requested, the per-window bookkeeping, and
the resources KWin holds on the effect's behalf. Nothing may be kept for a
client that cannot receive it, and nothing may grow across repeated launches.

Announcements whose client is gone are dropped now, so restoring the real mode
walks only clients that still exist. What remains to be tested: a client killed
between the request and its first commit, a client killed while its window is
being resized on X11, and repeated kill-and-relaunch cycles with process and
video memory watched across them. The display's own side of this is in the
[development infrastructure slice](slice-development-infrastructure.md).

2026-09-28: the first sentence above was not true. Restoring skipped such
announcements, but nothing removed them: each launch of a program the effect
told a smaller mode added one to `UpscaleModeOverride::m_announced`, and only
the next reconfiguration or unload emptied it. Found by the tests below, which
showed one record left after a crashed game and fifty after fifty; fixed by
dropping them when the client is destroyed.

The tests use a real game: `tools/prepare-crash-game.py` copies Debian's
glmark2 source and builds it to crash where `UPSCALE_TEST_CRASH` says
(`autotests/glmark2_crash.h`), and to name its process on its X11 window, as
SDL and most toolkits do and glmark2 does not. Two sessions run it, registered
only where `UPSCALE_CRASH_GAME` points at that build; CI does not build it. The
effect now reports its per-window and per-program records
(`UpscaleEffect::records()`), which the cases compare with the state before the
first game.

- `aGameThatCrashesIsLetGo`: told 85 × 85, crashing after binding its outputs,
  and after its window is configured but before its first frame. Twice each;
  the records return to where they were, and restoring passes over both.
- `crashingGamesLeaveNothingBehind`: fifty games under Auto, each crashing after
  three frames. The records return to where they were.
- `aGameThatCrashesWhileResizedIsLetGo` (X11, one output): crashing on the
  configure that tells its fullscreen window 1920 × 1080, twice. Nothing is left
  in flight, and once the three seconds a departed program's negotiation is kept
  for have passed, the records return to where they were.

Observed in containers/trixie with GCC: all pass with the fix. Without it, the
Wayland cases failed with one and fifty announcements left; without removing a
closed X11 window's request, the X11 case failed with that request left.

Still open: process and video memory across many launches on wzpc, where they
mean something; a container composites with QPainter and has no video memory.

### Presenting a resized X11 window without Xwayland's emulation

Asked for by Jens on 2026-09-19, after the analysis above: force the game to
the wished resolution from the plugin alone, with no change to the game's
configuration and no proxy compositor. The engine already renders at whatever
size its X window has, so the request itself is not the problem; what is
missing is that nothing presents the smaller window across the output and
maps input back to it when the client never asks Xwayland for a mode.

**Start state.** `X11Resize` holds the client's X window at the requested size
and keeps KWin's fullscreen frame at the output. Validation then requires the
emulated mode: without it the surface is smaller than the frame, eligibility
refuses `ResizedSurface`, the request is refused and geometry restored. Left 4
Dead 2 and every other client that takes its fullscreen size from the window
manager therefore ends there.

**End state.** For a window under a live `X11Resize` request whose surface is
smaller than KWin's frame, the effect paints the supplied buffer over the whole
frame and maps pointer input to the buffer's coordinates itself. A client that
does establish the emulated mode keeps being presented by Xwayland, with no
change in behaviour. Status names which of the two is presenting.

**Approach.**

1. Validation accepts a second success shape: the supplied buffer is the
   requested size, KWin's frame still covers the output, and the surface is
   presented at the buffer's own size. The refusal for a missing emulated mode
   goes; the retry and refusal for a buffer that is not the requested size stay.
2. A window under a live request is marked through `EffectWindow::setData`,
   and the surface check waives `ResizedSurface` for a marked window whose
   surface is smaller than its frame. The scaler already reads the buffer at
   its own size and paints the frame, so the paint path needs no change.
3. Input: an `InputEventFilter` installed ahead of KWin's forwarding filter.
   Its only work, per pointer event whose focused surface belongs to a marked
   window, is to replace the seat's focused-surface transformation with a
   translation to the buffer origin followed by a scale of surface size over
   frame size, and to scale relative deltas by the same factor, which is what
   Xwayland's own emulation does. KWin's focus logic is untouched: it already
   believes the window covers the output, so hit testing and enter/leave are
   right and no event has to be delivered by the effect itself. The factor is
   derived from the same geometry the scaler uses, so it is one while Xwayland
   presents the window and the two paths cannot double-scale.
4. Touch, tablet, pointer confinement regions and the locked-pointer position
   hint are not mapped in this step; they are recorded as limitations.

**Planned, not yet observed.** On wzpc, one test at a time: Left 4 Dead 2
menu navigation first, mouse look in play second. Both containers, both
compilers, warnings as errors, on the rebuilt Trixie image.

**Implemented on 2026-09-19.** `x11input.cpp` holds the filter; the
controller marks a window under a live request with `upscaleResizedRole`,
answers `presentedUnder()` for the filter and `presentation()` for status;
`x11resolution_validate.cpp` accepts the second success shape; the surface
check in `eligibility.cpp` waives `ResizedSurface` for a marked window whose
surface is smaller than its frame. The handbook's X11 resize section describes
both presentations and the input mapping.

Two things the virtual backend taught before the test passed, both now in
source comments. KWin's hit test goes through the surface's own input region,
not the frame, so over the part of the output the small surface does not
occupy KWin focuses nothing at all; the filter therefore establishes the
seat's focus itself there, and withdraws it when the pointer leaves the frame
or KWin finds a window of its own on top. And at the moment a request begins
the surface can still carry a 1 x 1 placeholder, so the scale is only taken
from a surface that is the requested size, which is also the only surface the
scaler paints.

**Observed, virtual backend on this machine (KWin 6.3.6, `build/native`,
2026-09-19).** `upscale-x11-integration`: 11 passed, 0 failed. The new
`presentsWithoutEmulation` run, with a client that never sets a mode: the
window held 1920 x 1080 for 3.5 seconds past negotiation, status reported
`presented by this effect, pointer input mapped`, no request failure, the
buffer was captured, a pointer moved to 1920, 1080 arrived at the X client as
960, 540, and after the request was released a pointer at 1930, 1090 arrived
unscaled. `upscale-snapshot`: 10 passed. Getting that far needed two test
fixtures: a pointer device in the test driver, because a seat without one
offers clients no pointer at all, and a `wl_pointer.frame` after each injected
motion, because Xwayland acts on a motion only when its frame arrives.

**Observed, containers.** KDE neon unstable (KWin master): GCC and Clang
builds with warnings as errors passed, render tests passed; the test driver
and the X11 integration test do not build there by design. Debian Trixie: the
first run failed in configure because the local check image predated the
`libxcb-randr0-dev` build dependency; results of the rebuilt image are
recorded below when observed. The lint stage's commit-level hooks reported
findings only in `tools/measure-frame-times.py` and its test, which this
slice did not touch: a shebang without the executable bit, a spelling
codespell rejects, and two files ruff-format would rewrite. That stopped the
runner before the pre-push hooks, which are run separately below. They are
fixed with this work, because the branch cannot go up for review red.

**Observed on pcjensd, first real run, 2026-09-19 22:43.** Left 4 Dead 2
with the profile enabled, build `0.1.0+git20260919.5a082be4b2-dirty`
installed by Jens. Status while the game was active: `2560 × 1440 requested
… presented by this effect, pointer input mapped`, `Supplied input: 2560 ×
1440`, `FSR 1`. The X window was 2560 x 1440 at the origin with
`_NET_WM_STATE_FULLSCREEN` and no emulation property, and `xwd` of that
window (a query to the X server, nothing attached to the game) gave a
complete 2560 x 1440 frame of the game's video menu. `video.txt` still said 2560 x
1440 fullscreen. What Jens saw on the screen, though, was the enlarged
picture cut off: only its top-left 2560 x 2160 pixels. KWin's
`WorkspaceScene::paintSimpleScreen` intersects each window's paint region
with its item's bounding rectangle (read in the 6.3.6 binary: `QRegion
&= Item::mapToScene(Item::boundingRect()).toAlignedRect()`), and the item was
the surface's own size. The effect's paint was therefore clipped, whatever it
drew.

The fix, implemented the same evening: once the requested buffer has arrived
and the client established no emulated mode, the controller sizes the surface
item to the frame (`SurfaceItem::setDestinationSize`), which is exactly what
Xwayland's viewport does for an emulated mode; KWin then treats the window as
covering the output for painting, damage and opacity. The pointer scale is
taken from the requested size against the frame in X pixels, and who presents
is decided once, from the emulation property, when that buffer first arrives.
The `upscaleResizedRole` mark and the `ResizedSurface` waiver went again.
Virtual backend after the fix: 11 passed, 0 failed, with the cooperative
clients still presented by Xwayland and the non-cooperative one by the effect
at the scaled pointer position. Not yet observed on the real machine.

**Limitations, by design of this step.** Where KWin's own hit test does not
find the window - the part of the output outside the small surface - KWin
shows its fallback cursor rather than the client's, and grants no pointer
lock or confinement, because both follow KWin's own focus. Relative motion
reaches the client regardless, scaled like Xwayland scales it. Touch, tablet,
confinement regions and the locked-pointer position hint are not mapped.
Crossing the edge of the small surface produces a leave and enter pair for
the client. Whether Source's mouse look is content with that is the second
real-device test.

## Source-led compatibility investigations

Requested by Jens on 2026-09-19: turn the known gaps into concrete investigations
using open-source applications and their source code. This is follow-up work
within resolution control, not a claim of universal support or permission to
patch another component. The durable compatibility boundary is in the
[handbook](../upscaling.md#known-compatibility-limits).

Starting evidence includes the measured negative glmark2 and SuperTuxKart
cases, Tux Racer's primary-output migration and SuperTux's fixed intermediate
target above. Source inspection identifies why these are different problems.
The supported-scope end state for each investigation is a reproducible result
and either a tested compliant implementation or a precise source-backed limit
with safe refusal and truthful diagnostics. A limit does not close the broader
application-compatibility requirement. Full acceptance additionally needs the
production plugin and package on real outputs, with rendering and input verified.

For every task, pin application/toolkit/driver versions and backend, begin with
the unmodified application, and change only plugin settings for the requested
resolution. Test-only API tracing and backend selectors establish evidence;
they must not become required user launch instructions. Record the calculated
target, protocol/mode state, native geometry, submitted buffer, full-output
destination and actual render targets separately. Repeat 1080p and 1440p on 4K,
then disable and unload. Keep an unrelated fullscreen application running on
the other output with a Native rule; verify its normal dimensions throughout.
Also exercise threshold equality, an ultrawide output above the pixel limit,
threshold disabled and independent rules. Use private test configuration and
preserve normal desktop modes and scales.

Investigate in the following order, first reproducing each gap with the
production controller. A source hypothesis is not an observed compatibility
result. Every proposed fix must satisfy the plugin-only, per-application,
no-external-patches, no-game-reconfiguration and Debian-delivery requirements.

- [ ] **X11 non-cooperation — glmark2 2023.01, X11 backend.** The research
  negative test already observed a smaller drawable with a stale 4K viewport
  and no full-output emulation. Read `NativeStateX11::create_window()` and
  `should_quit()` in
  [native-state-x11.cpp](https://github.com/glmark2/glmark2/blob/2023.01/src/native-state-x11.cpp):
  fullscreen dimensions come from the root window, and the event loop handles
  keys/close messages rather than resize notifications. Reproduce bounded
  refusal/restoration in the production plugin, trace its GL viewport and
  buffers, and inspect whether any existing client-consumed window protocol
  can trigger a renderer rebuild. Changing the shared root dimensions,
  injecting calls or requiring a wrapper is not a compliant solution. If no
  such protocol exists, preserve this as the explicit non-cooperating example.

- [ ] **Wayland fullscreen-desktop — SuperTuxKart 1.4, Vulkan versus OpenGL.**
  The Vulkan run retained a 4K buffer after a 1080p mode advertisement; OpenGL
  responded. Read the game's `vulkan_fullscreen_desktop` selection, SDL's
  Wayland configure/scale handlers and
  [GEVulkanDriver's swapchain creation](https://github.com/supertuxkart/stk-code/blob/1.4/lib/graphics_engine/src/ge_vulkan_driver.cpp).
  Inspection confirms both initialization and swapchain recreation use
  `SDL_Vulkan_GetDrawableSize`. Trace fullscreen configure dimensions,
  fractional/preferred scale, viewport and swapchain extent together. Determine
  whether KWin's exported target-scale/geometry APIs can coordinate a smaller
  buffer with unchanged logical coverage and correct input. Test both KWin
  targets; toggling the game's fullscreen-desktop setting is a comparison,
  not a delivered fix. Do not generalize this failure to all Vulkan clients.
  Answered for Wayland on 2026-09-21: the fractional scale reaches this cell;
  the work continues under
  [SuperTuxKart in all six presentations](#supertuxkart-in-all-six-presentations-2026-09-21).

- [ ] **Integer-scale reachability — glmark2 2023.01 Wayland and vkmark 2025.01.**
  Read their Wayland output/configure handlers and the plugin's
  `reachableScale()`/`advertisementFor()` calculation. Reproduce scale-1 refusal
  and discrete reachable sizes at desktop scales 1.5, 2 and 3. Inspect use of
  `wp_fractional_scale_v1` and `wp_viewporter` before trying preferred scale or
  coordinated target-scale changes. A solution must keep desktop scale and
  unrelated clients unchanged and report exact versus adjusted targets. A
  client lacking the needed protocol support remains unsupported by that route.

- [ ] **Secondary output and missing modes — Extreme Tux Racer 0.8.4/SFML 2.6.2.**
  Read `states.cpp`, `CWinsys::SetupVideoMode()`,
  [Window::create()](https://github.com/SFML/SFML/blob/2.6.2/src/SFML/Window/Window.cpp)
  and [WindowImplX11::setVideoMode()](https://github.com/SFML/SFML/blob/2.6.2/src/SFML/Window/Unix/WindowImplX11.cpp).
  Inspection confirms mode validation and explicit primary-output selection;
  the measured secondary-output migration is why the shipped guard exists.
  Establish whether any existing per-client mechanism lets this SFML version
  select the intended output without changing the session's primary output.
  Separately test absent odd-sized modes and inspect mode-list ownership before
  considering a clearly reported nearest-mode policy. Do not silently substitute
  a mode or remove the primary guard without a two-output regression and a real
  game trace. If a framework patch is the only solution, record that boundary.

- [ ] **Borderless presentation — SuperTux 0.6.3/SDL2 on X11 and native Wayland.**
  X11 research demonstrated reduced outer buffers in a borderless window;
  native Wayland is a candidate still requiring reproduction. Follow
  [SDLBaseVideoSystem::create_sdl_window()/on_resize()](https://github.com/SuperTux/supertux/blob/v0.6.3/src/video/sdlbase_video_system.cpp),
  its fullscreen-desktop branch, SDL backend resize handling and KWin's
  destination/input mapping. Test a normal undecorated full-output window and
  fullscreen-desktop separately; record actual KWin fullscreen state rather
  than treating the game's label as that state. Determine which route retains
  output coverage after resizing. A normal smaller window, a multi-output
  spanning window or a resize that loses coverage must remain ineligible;
  menu changes are not an automatic production solution.

- [ ] **Internal rendering cost — SuperTux 0.6.3 OpenGL.** The observed
  1368 × 769 intermediate framebuffer stayed fixed while the outer buffer
  changed. Read `ScreenManager::process_events()`,
  [GLVideoSystem::apply_config()](https://github.com/SuperTux/supertux/blob/v0.6.3/src/video/gl/gl_video_system.cpp),
  `Viewport::from_size()` and `GLTextureRenderer`. The first two sources show
  resize/configuration processing and intermediate allocation from the logical
  viewport. Trace each pass's target and viewport, then measure GPU frame time
  with the same scene. Establish which work actually falls with output size;
  do not infer proportional savings or internal-resolution control from swaps.
  If those targets are application-owned policy, document that no compositor
  request can promise to resize them under the current constraints.

- [ ] **Wine/Proton presentation — OSS D3D probes and a real game.** These are
  investigation candidates, not demonstrated failures of the current plugin.
  Start with Windows SuperTuxKart for OpenGL/Vulkan and
  [dxvk-tests' D3D11 triangle](https://github.com/doitsujin/dxvk-tests/blob/257d9e47c1e6092df1f5da4ab36367769cb13f35/d3d11/d3d11_triangle.cpp).
  The latter reads `GetClientRect` and calls `ResizeBuffers`, making it a useful
  cooperating comparison. For D3D12 inspect
  [vkd3d-proton's triangle demo](https://github.com/HansKristian-Work/vkd3d-proton/blob/5d0db7414b0b3f1afa7c9a84acf9ff483cb805d1/demos/triangle.c)
  and its Win32 swapchain helper: the demo initializes a fixed 640 × 480
  viewport, so first establish which resize/fullscreen variants it can actually
  exercise. Do not count that fixed-size demo as a successful fullscreen game.
  Trace the game's target, DXGI/Vulkan swapchain and Wine's host presentation
  buffer separately; read Wine's X11/Wayland display paths and fullscreen blit
  code. Run Wine and official Proton separately, with backend identity proved.
  Existing nested-compositor experiments do not establish plugin-only support.

### Run in the conformance machine, 2026-09-29

Item 20 of the open list: each investigation reproduced with the production
effect and proxy of the tree then current, in the conformance machine with the
Auto bench's runner (above), at 3840 × 2160, Quality, and pictures of the
screen through KWin's own capture where a picture decides it. The source
reading in each entry stands; this is what running it adds.

- **glmark2 2023.01 on X11:** not refused. Under Auto with All applications
  the effect resized its window to 2560 × 1440 and presented it, "pointer
  input mapped", and the screen showed the bottom left two thirds of glmark2's
  3840 × 2160 frame enlarged: glmark2 reported a 3840 × 2160 surface and kept
  its viewport, as its source says it would. The effect cannot see a
  program's viewport. No protocol a program consumes would make glmark2
  rebuild its renderer. With the advertised mode, the proxy tells an
  unlisted program nothing and glmark2 stayed at 3840 × 2160.
- **SuperTuxKart on Wayland:** answered on 2026-09-21, above.
- **Integer-scale reachability:** reproduced. glmark2 on Wayland with the
  advertised scale, and vkmark with the mode and scale, reached the same
  sizes. At scale 1.5 they reached 2560 × 1440 for Quality and for
  Performance, and at 2 they reached 1920 × 1080 for both. At 3 they reached
  2560 × 1440 for both. Each was enlarged, and at scale 1 neither is reached
  at Quality (the bench). The report named a
  reachable step as "1920 × 1080 from the next start; glmark2 was told 2560 ×
  1440", as though the setting had changed; it now says "2560 × 1440 requested
  … as its screen mode, the nearest to 1920 × 1080 it can be told", checked by
  a unit case and by the scale-2 session.
- **Extreme Tux Racer on two outputs:** it opened on the primary output and
  was enlarged there by its own emulated mode, whole and centred, whichever
  output the pointer was on. A custom 71 % asked for 2726 × 1534, which
  Xwayland does not list: refused, "The requested X11 mode is unavailable on
  this output", nothing substituted. A mechanism that would let it choose
  another output exists only in principle: the proxy could name a different
  primary output to one connection. Not built.
- **SuperTux 0.6.3:** on X11, the same as glmark2: its window resized to
  2560 × 1440 and presented, and the screen showed the bottom left two thirds
  of its title screen enlarged, cut off at the top, where it was whole and
  centred with the effect off. **Solved later the same day (item 20a, decided
  by Jens):** under All applications the proxy tells an unlisted X11 program
  the smaller screen when it connects. Run again with that: glmark2 reported a
  2560 × 1440 surface and drew its scene whole, and SuperTux's title screen
  was presented whole and centred. On Wayland its desktop fullscreen was reached by
  neither lever and stayed 3840 × 2160.
- **SuperTux's rendering cost:** not run. It needs a GPU; llvmpipe's timings
  would measure the machine.
- **Wine:** a Direct3D 11 sample (dxvk-tests' triangle, borderless and in
  exclusive fullscreen, on Wine's own Direct3D) with an entry naming it was told
  2560 × 1440 by the proxy, resized its swap chain and was presented whole. The
  run found a defect: a program Wine was started with by its Unix path,
  `wine /path/game.exe`, has that path in its command line rather than a
  Windows one, and the proxy never identified it; its prefix's connections
  were held for their ten seconds, after which the sample saw a 1024 × 768
  screen and found no Direct3D device. The proxy now names it on the drive
  whose directory holds it most closely, as Wine does. That is `Z:` for a
  program anywhere and `C:` inside the prefix's own drive, read from the
  prefix's `dosdevices`. A unit case and a session case check it; the session
  case failed against the old code. Wine's Wayland driver: the bench. Windows
  SuperTuxKart, vkd3d-proton's demo and official Proton were not run; Proton
  needs Steam (item 36).

The two cropped pictures were the X11 resize reaching programs that keep the
viewport they started with. The resize cannot tell them from programs that
follow it. Item 20a's connection-time advertisement solves these fresh starts
under All applications on one output; the real-display follow-up below
confirms the result for both programs.

Physical mixed-scale outputs, movement/hotplug and pointer confinement remain
acceptance tasks below. HDR/VRR and image/performance acceptance retain their
owner in the [rendering slice](slice-fsr1-hdr-vrr.md); source review cannot replace
those checks. No new live compatibility result is claimed by this task list.

### Fresh X11 starts on wzpc, 2026-09-29

Item 20a repeated on the real desktop: KWin 6.3.6, Xwayland 24.1.6, AMD Radeon
Graphics with Mesa 26.1.6, HDMI-A-1 at 3840 × 2160, 120 Hz and scale 3. The
loaded effect reported `0.3.0+git20260929.4a7ee65e73-dirty`, built at
`2026-09-29T18:51:59Z`; its session proxy was running. Each case used a fresh
process and fresh game settings. The baseline left All applications off; the
second start enabled it with Auto for both X11 slots, Quality, Fit and FSR 1
without sharpening. Neither game had an application entry selecting it.

| Program | Baseline buffer | Buffer with startup advertisement | Picture on the 4K display |
| --- | --- | --- | --- |
| glmark2 2023.01, X11 fullscreen | 3840 × 2160 | 2560 × 1440 | Whole model, same placement as the baseline; no cropping. |
| SuperTux 0.6.3, X11 fullscreen | 3840 × 2160 | 2560 × 1440 | Whole, centred title and menu, with all four screen borders visible. |

For each scaled start, the proxy logged `connection display advertisement`,
profile `global`, size 2560 × 1440, for that game's PID. The effect recorded
`selected=1`, `scaling=1` and a 3840 × 2160 destination; glmark2 also reported
its own fullscreen surface as 2560 × 1440. The initial screenshots hid the
OSD; SuperTux's scaled capture enabled it and shows `FSR 1`, `1440p → 4K`.
The first glmark2 run began while the screen was locked; its baseline capture
and accepted readings were taken after it unlocked.

Logs, sampled status, screenshots and settings before and after are under
`build/native-startup-glmark2-baseline-bdpobz0k`,
`build/native-startup-glmark2-quality-20uodh6v`,
`build/native-startup-supertux-baseline-zpnzmybt` and
`build/native-startup-supertux-quality-fgo5vfsp`. Each run restored the effect
settings and read them back equal to their original values. This establishes
fresh X11 startup and uncropped presentation on this display; pointer input,
already-running games, native Wayland and multiple outputs were not tested.

### Wayland Auto at scale one, 2026-09-29

Jens asked for an effect-only solution after the real-display checks found
Qt, SDL without high pixel density, SuperTux and SuperTuxKart's Vulkan desktop
fullscreen still drawing at 4K. A forwarding socket is excluded. He then
requested implementation of the Auto fix and visible game checks on wzpc,
including inspection of the supplied buffers and pointer behaviour.

The initial investigation used a temporary diagnostic effect in the
conformance VM, unmodified KWin 6.3.6, a 3840 × 2160 virtual output at scale
one, and software rendering. A normal `Window::resize()` request changed the
actual buffer of Qt Quick 6.8.2, SDL 3.2.10 desktop fullscreen without high
pixel density, and SuperTuxKart 1.4 Vulkan desktop fullscreen from 3840 × 2160
to 2560 × 1440. Each returned to 3840 × 2160 after restoration. vkmark 2025.01
ignored the configure and stayed at 4K, as its source predicts: it takes its
buffer dimensions from the mode at startup. Artifacts are under
`build/wayland-cause-review/{qt-resize-7n054tew,sdl3-resize-4dm2e7z_,stk-resize-h4g0fl2_,vkmark-resize-0jrat8j4}`.

These requests also shrink the window's input region. Merely enlarging its
picture is insufficient. `ClientConnection::setScaleOverride()` is not a
complete alternative: the Qt experiment `qt-override-y0f6_nx2` enlarged the
surface and its input region to 3840 × 2160, but the xdg-shell frame stayed
2560 × 1440. KWin documents that API as supporting the Xwayland protocol
subset. Its xdg-shell configure and window-geometry paths do not apply the
override. This is a measured inconsistency, not accepted input support.

Implemented in the developer build: retain the successful fractional-scale path;
after an ignored request, let Auto ask for smaller fullscreen geometry and
present that geometry over the original output. A fullscreen window that
already matches the smaller advertised mode also needs this presentation,
which now accepts fullscreen windows too. The existing
picture input mapping must follow both cases. Restore geometry on disable,
unload and fullscreen exit, and stop retrying an ignored resize. The
confinement limitation and upstream proposal 29b remain separate: no result
here establishes a complete pointer transform inside KWin. Focused regression
checks and native results are recorded below; full release validation remains open.

The first implementation passed the focused Trixie QPainter tests for
fractional-scale negotiation, full-output presentation, and a new fallback
case with mapped motion, a click outside the smaller window, geometry
restoration and pointer restoration. The new case exposed a stale pointer
coordinate on returning focus to the restored window; confirming the restored
position fixes it. `build/wayland-auto-check/focused6.log` records five QtTest
passes (including setup and cleanup), zero failures. This is developer-build
validation; the full compiler/container matrix has not run.

The production plugin also passed the Qt Quick case in the conformance VM:
3840 × 2160 became 2560 × 1440 and filled the 4K output. Positions (1920,1080),
(960,540) and (3000,1800) reached Qt as (1280,720), (640,360) and (2000,1200).
Artifacts: `build/auto-bench/runs/qt-resize-fallback-Auto-9zawpk3o`.

Installed natively on wzpc and loaded with `tools/reload-upscale.py`, the
plugin reports build `7dc79f354f-dirty`, 2026-09-29T20:10:58Z. A simple
unload/load kept Qt's cached old library: the first on-screen Qt attempt still
reported the old 18:51:59 build and is not a test of the fix. The reload
utility loaded a fresh copy without restarting KWin.

On the physical HDMI-A-1 output at 3840 × 2160, desktop scale one, Quality and
Auto, with the OSD visible, these cases supplied 2560 × 1440 with FSR active.
Their screenshots were inspected for full-output presentation:

| Case | Artifact under build/ | Result |
| --- | --- | --- |
| Qt Quick 6.8.2 | display-auto-fixed-qt-scale1-fresh-k16sr3w4 | Whole animated scene; resize fallback |
| SuperTuxKart 1.4 Vulkan, SDL 2.32.2 | display-auto-fixed-stk-vulkan-scale1-5ghl8288 | Whole lighthouse race; resize fallback; log confirms AMD Vulkan |
| SuperTux 0.6.3 native Wayland | display-auto-fixed-supertux-scale1-kselwbfi | Whole menu and frame; resize fallback |
| vkmark 2025.01 | display-auto-fixed-vkmark-scale1-3bjiuwlj | Whole cube scene; advertised mode and full-output presentation |
| SDL 3.2.10 without high pixel density | display-auto-fixed-sdl3-nohidpi-scale1-ezq69912 | Whole sprite field, corner markers and diagonals; resize fallback |

**The first, late-resize glmark2 run failed.** In
`build/display-auto-fixed-glmark2-wayland-scale1-u9jv5a3q`, Auto reduced the
buffer to 2560 × 1440, but the scene was cropped and displaced. Jens spotted
this, and inspection confirmed it. glmark2's own log still reports its initial
3840 × 2160 surface size. Its Wayland configure handler resizes the EGL window
but the renderer keeps the original viewport. The comparison
`build/display-glmark2-wayland-native-comparison-kj99n87v` ran the same scene at
native 4K with the method Off: the whole model is centred, and Jens confirmed
it correct. This led to the first-configure fix recorded below; the late
resize is not accepted. A small buffer alone never establishes a correct
picture.

Each completed physical run restored the saved effect settings and desktop
scale three, with readback checks. These results do not establish internal
render-target savings or complete physical-pointer acceptance. Pointer
confinement, an X11 window's pen and lock hints remain open; touch is mapped
since 2026-10-06 and a Wayland window's pen since 2026-10-07 (K16). K1 and K2 in the
[known-limitations slice](slice-known-limitations.md) link here for the result.

The subsequent first-configure fix corrects the fresh glmark2 case at scale
one. `waylandinitial.cpp` observes KWin's exported xdg-shell initialization
signal before the first configure is sent. For an Auto fullscreen client at
scale one without a fractional-scale object, it requests the smaller geometry
before the first buffer exists. It shares the geometry ownership, full-output
presentation and pointer mapping used by the fallback. It neither changes the
physical output nor creates a socket. Clients with fractional scaling keep the
established scale/fallback path; scaled desktops keep their existing handling.

The Trixie focused run in `build/wayland-auto-check/initial-focused.log` passed
six QtTest cases including setup and cleanup, with zero failures. It includes
an integer-only client checking its configure before allocating any buffer,
then verifying motion and a click near the far edge of the output. Native
build 2026-09-29T20:33:03Z was installed and freshly reloaded. In
`build/display-auto-first-configure-glmark2-scale1-ip7wqnae`, glmark2's own
startup log now says 2560 × 1440, FSR presents it at 3840 × 2160, and the captured
model is whole and centred like the native comparison. The earlier cropped
run remains a failure; the corrected fresh-start run is a separate result.
Live changes to a renderer's fixed initial viewport are still not solved.

Jens then asked whether the scale-one techniques could become one generic
method. A diagnostic hook in the conformance VM requested two thirds of the
output's logical size on both xdg-shell initialization and fullscreen requests,
without advertising a mode or changing scale hints. Each final observation
waited for at least five commits carrying buffers, rather than judging the
first splash buffer. The initial-only experiment missed SDL's later fullscreen
request; it is not the final comparison. Both logs remain under
`build/wayland-auto-check/generic-matrix.log` and
`build/wayland-auto-check/generic-fullscreen-matrix.log`; the final per-case
records are in `build/wayland-cause-review/generic-fullscreen-matrix.json`.

The target was 2560 × 1440 on a 3840 × 2160 output. Actual buffers:

| Client | Desktop scale 1 | Desktop scale 1.5 | Desktop scale 3 |
| --- | --- | --- | --- |
| Qt Quick 6.8.2 | 2560 × 1440 | 2561 × 1440 | 2559 × 1440 |
| SDL 3.2.10, high pixel density | 2560 × 1440 | 2561 × 1440 | 2559 × 1440 |
| SDL 3.2.10, no high pixel density | 2560 × 1440 | 1707 × 960 | 853 × 480 |
| glmark2 2023.01 | 2560 × 1440 | 3414 × 1920 | 2559 × 1440 |
| vkmark 2025.01 | 3840 × 2160 | 3840 × 2160 | 3840 × 2160 |
| SuperTux 0.6.3 | 2560 × 1440 | 1707 × 960 | 853 × 480 |
| SuperTuxKart 1.4 Vulkan | 2560 × 1440 | 2561 × 1440 | 2559 × 1440 |
| Godot 4.7.2 Wayland | 2560 × 1440 | 2561 × 1440 | 2559 × 1440 |

The one-pixel differences are configure-size rounding. The larger differences
are real density policies: fractional-density clients use the desktop scale,
glmark2 uses the output's integer scale, and low-density SDL clients use one.
vkmark ignores configure sizes and needs the advertised mode, as the physical
Auto test demonstrated. A smaller configure is therefore reusable, but is not
a universal replacement for mode advertising and scale negotiation. These are
buffer-mechanism observations with the diagnostic hook, not new claims of
production acceptance for every matrix cell. Common geometry, presentation and
pointer code can be shared; density policy and startup timing still matter.
Confinement continues to require the upstream transform work of item 29b.

Application catalogue tests passed in Trixie after the SuperTuxKart and vkmark
Wayland fullscreen defaults were changed to Auto
(`build/wayland-auto-check/application2.log`). glmark2 retains its established
AdvertisedScale default for scaled desktops; the scale-one demonstration
explicitly selected Auto. Physical test settings were restored after each run.

Submission validation after Jens requested the fix be finished and pushed:
Trixie GCC and Clang compiled with warnings as errors, as did both compilers
against current KWin in neon-unstable. The Clang run passed all 31 runtime
checks. GCC's full run exposed catalogue and snapshot test expectations that
still named the old default or assumed every geometry request was X11; the
corrected tests passed, with the last catalogue case rerun separately. The
final source rebuild and focused negotiation/input run passed eight QtTest
cases including setup and cleanup. Logs are under
`build/wayland-auto-check/`: `gcc-final2.log`, `gcc-catalogue-final.log`,
`clang-final.log`, `rebuild-final.log`, `neon-gcc-final3.log` and
`neon-clang-final.log`.

The full clang-tidy run found three style issues in the new helpers. They
were corrected, and the affected files and metadata validation passed
(`tidy-final.log`, `tidy-corrected.log`). Production rendering in the VM passed
17 cases (`production-final5.log`). That run also updated two stale test
assumptions: Fit mode adds bars for another aspect ratio, and Auto's restored
fractional scale now starts its configure fallback rather than ending all
negotiation. The refusal case acknowledges configures while ignoring their
sizes, verifies withdrawal of both requests, and observes another 35 presented
frames without another configure. The earlier wait for unacknowledged
configures was a test failure, not an accepted result.

The six SuperTuxKart presentation cases passed in the conformance VM:
OpenGL fullscreen and Vulkan borderless and exclusive, each on Wayland and
Xwayland. All supplied 2560 × 1440 for a 3840 × 2160 destination and passed
the picture-placement and sharpening comparisons. Captures include startup
frames (the Xwayland Vulkan exclusive capture shows the loading screen), so
this is not six captures of racing gameplay. Two Wayland cases needed the
runner's existing second capture-stop attempt after a D-Bus timeout. Results
are in `build/conformance-vm/effect/supertuxkart-d95hk5n0/` and `stk-final.log`.
Wayland crash recovery, including 50 consecutive game crashes, passed all
five QtTest cases including setup and cleanup; X11 resize crash recovery
passed all three (`crash-wayland-final.log`, `crash-x11-final.log`). Both
pre-commit stages passed (`lint-final4.log`). Pushed as `40cf963` to PR #23;
CI and review are pending. The final native build and shipped catalogue were
installed, but KDE was no longer running when a fresh reload was attempted.
The earlier physical-session evidence above remains the runtime observation.

### Extreme Tux Racer's own fullscreen is the wrong shape, 2026-09-20

Observed on pcjensd, one 3840 x 2160 output, effect build
`0.1.0+git20260920.e652374`. With `~/.config/etr/options` carrying
`[fullscreen] 1` and `[res_type] 0`, the game comes up at 1024 x 768. That is
4:3 against a 16:9 output, and the effect refuses a buffer whose aspect ratio
does not match the destination, so no run of it measures the game: the readings
describe whatever else the effect was following, at the compositor's idle rate.

Without that options file the effect's own X11 resize decides the size instead,
and the same game was observed at 1920 x 1080 into 3840 x 2160 with FSR 1 active
while a course was running. So the path works; it is the game's stored
resolution that does not, and `res_type` selects from a list this project has
not read. Setting it by guess is not worth the risk of a run that looks
configured and is not.

This does not change what the game can show. It commits 59.8 buffers a second
in its menu and on its course alike, at every preset, so it is frame-limited
and reports headroom rather than cost whatever resolution it renders at.

### What a reload with control off looks like, 2026-09-20

The nightly's resolute job failed the lifecycle case a second after the effect
was reloaded with `ResolutionControl` false, and the assertion now carries the
effect's own status, which named the state rather than a rectangle:

    status: Desired: Select 1920 x 1080 in the game
    Supplied input: 1920 x 1080   Destination: 3840 x 2160   FSR 1
    metrics: scaling=1 selected=1 supplied=1920x1080 windowsystem=x11

So at that moment the window is still the size the previous request left it,
and the loaded effect is upscaling that buffer. That is not control acting
while disabled: upscaling a small buffer is the effect's other job, and
resolution control governs only whether it asks an application for one. The
window returns to its native size shortly afterwards, on this machine within a
second and on the slower one within the test's bound.

Worth knowing for the product, not only the test: between an effect being
loaded and a client returning to its own size, a user sees an upscaled image
they did not ask for. It is brief, and nothing here establishes how brief on a
machine under load.

### The negotiation does not complete on a machine drawing 3 frames a second

Blocker for the nightly's `resolute` package jobs, 2026-09-20, and not a test
defect. Once the session was allowed to run to completion - the harness had
been killing it at 90 s - the run finished in 146 s with two cases failing for
the same reason:

    lifecycle(primary-fullscreen)  x11_integration_test.cpp:135
      expected 2560 x 1440, actual 3840 x 2160, after waiting 30 s
    repeatedFullscreenTransitions  x11_integration_test.cpp:297
      metrics: presented=3.14  worst=3166.667  supplied=3840x2160
               scaling=0  selected=0

The runner presents 3.14 frames a second, one frame every 3.17 seconds. This
control validates a request 3 seconds after issuing it. A client that draws
once every 3.2 seconds cannot answer inside that window, so validation fails,
the retry re-issues, that fails too, and the request is refused. The plugin is
behaving as designed; the design assumes a client that draws faster than the
window it is given.

No bound inside a test can change that, and the three ways out are decisions
rather than fixes:

- **Make the validation window follow the client.** Time it in the client's
  own frames rather than in seconds - a request judged after, say, two commits
  or three seconds, whichever is longer. This is the only option that makes the
  feature work on a slow machine rather than merely stop testing it there.
- **Skip these cases where the machine cannot sustain the negotiation**, with
  the measured rate in the skip message. Honest, and it keeps the quality jobs
  covering the behaviour, but a regression could hide behind the skip.
- **Do not run these tests in package builds at all**, leaving them to the
  quality jobs. Cheapest, and it weakens what a package build verifies.

Jens's call. Nothing here should be widened further in the meantime: four
rounds of larger numbers each moved the failure to a different line, and the
timeout that was actually ending the runs was the harness's own.

### A reversible Wayland lever for Auto, 2026-09-20

Jens asked whether the effect can work out by itself which request a native
Wayland game needs. The answer that came back is that it cannot do so with the
advertisements - a falsified `wl_output.mode` is sent before the client has a
window and cannot be taken back - but that a different lever exists which is
sent *after* the window, aimed at one surface, and reversible.

Everything in this section was **read, not run**: the upstream sources of SDL 2,
SDL 3, GLFW, QtWayland, Godot, `winewayland.drv` and SuperTuxKart 1.4, and KWin
6.3.6 and master under `build/upstream/`, on 2026-09-20. The bench at the end is
what turns it into evidence. The client classification it rests on is recorded
with the settings model in
[application profiles](slice-application-profiles.md#what-a-wayland-client-actually-reads-source-review-2026-09-20).

#### Waiting and then advertising does not work

The first idea was to say nothing at bind, wait for the window, and only then
send the mode for the presentation we can now see. The sources say a running
client does not act on it:

| Toolkit | A `wl_output.mode` after the window exists |
| --- | --- |
| SDL 2 | Ignored. It processes only the `done` it was waiting for during initialisation and the counter saturates; even reprocessed, setting the desktop mode is a copy and no window geometry is recomputed |
| SDL 3 | The display is rebuilt and the application receives `SDL_EVENT_DISPLAY_DESKTOP_MODE_CHANGED`, but nothing re-runs the fullscreen update for windows already on that display. A game that does not handle the event itself does not change, and games rarely do |
| GLFW | `glfwGetVideoMode()` returns the new value; no callback and no window change |
| Qt | Irrelevant while `xdg_output` is present, which is how it takes screen geometry |
| Godot | Screen data updated, windows untouched |
| Wine | Every `done` re-registers the Windows display devices, so the game sees `WM_DISPLAYCHANGE`. Whether it resizes is the game's business, and if it does the result is class D's undersized surface unless the scale half is sent too |

#### The lever: a fractional scale below one

`wp_fractional_scale_v1.preferred_scale` is "the numerator of a fraction with a
denominator of 120" and the protocol states no lower bound, unlike
`wl_surface.preferred_buffer_scale`, which must be greater than zero and which
KWin sends as `ceil(scale)`. So a fraction below one is expressible where an
integer scale is not, which is exactly the gap on a 4K television at scale 1.

KWin already has the whole path. `SurfaceInterface::setPreferredBufferScale`
sends `round(scale * 120)`, driven by `Window::setNextTargetScale()`, and a
change schedules a new configure that carries the scale. An effect can reach the
window through `EffectWindow::window()`, which `eligibility.cpp` already does.

Three things to settle before building on it, in this order:

1. **Whether `setNextTargetScale()` is reachable from an effect in v6.3.6**, the
   minimum supported target, without patching KWin. If it is not public there,
   this route is closed for the supported target whatever master does, and
   `compatibility.h` is where any difference between the two would be handled.
2. **Re-assertion.** KWin re-applies the output's own scale in
   `updateNextTargetScale()` whenever the window changes output or the output's
   scale changes, so an override has to be re-asserted on
   `nextTargetScaleChanged` or it is silently undone.
3. **Rounding.** KWin uses the same value in `snapToPixels()` for configure
   sizes. It is exact for 1/2 and 2/3, so Performance and Quality are clean;
   1/1.3 and 1/1.7 introduce sub-pixel rounding that has to be measured against
   the aspect-ratio tolerance the scaler already applies.

Which clients act on it, from the same source reading:

| Acts on a preferred fractional scale | Does not |
| --- | --- |
| GLFW, by resizing the framebuffer; on by default in 3.4 | Qt, which clamps the value to 1.0 |
| SDL 3, but only for a window with high pixel density or scale-to-display | SDL 2 in exclusive fullscreen; outside it, SDL 2.32.4 acts on it for a window created high-DPI aware (corrected 2026-09-21, see [all six presentations](#supertuxkart-in-all-six-presentations-2026-09-21)) |
| Godot, which updates the window state | |
| Wine, which remaps the window - but only coherently if the mode half was falsified as well | |

The handbook's earlier note that a fractional scale hint failed was measured on
SDL 2 in exclusive fullscreen, which does not honour it, and the Qt result is
explained by the clamp. Neither says anything about the lever itself.

#### The ladder Auto would follow

For a profiled program on an unscaled output, with the slot on Auto:

1. **At bind, say nothing.** Auto never borrows a measurement from the other
   Wayland slot: review on 2026-09-20 rejected an earlier draft that did,
   because one program can be a mode-list client in one presentation and a
   configure-sized one in the next - SuperTuxKart is exactly that. Wine never
   gets the mode from Auto in any case, because it is class D and because it
   cannot be identified at bind at all: the connection belongs to the Wine
   loader and the game's name arrives later as the window's `app_id`.
2. **At the first commit**, with window, presentation and identity known and
   `upscalePresentation()` true, ask for the fractional scale equal to the wish
   and re-assert it on `nextTargetScaleChanged`. Then watch the next commits:
   - the buffer shrank and the surface still covers its output: success, and
     remember it for this session only;
   - the buffer is unchanged after a couple of configures: the client ignores
     the hint, so set 1.0 back and report that no method reached it;
   - the surface stopped covering: revert at once and report.
3. **Windowed presentations: never.**

**Why coverage is the input check as well, on this lever.** The handbook counts
three things as success: the buffer got smaller, the image still covers the
screen, and the pointer still lands where it looks. The third is checked
separately for the X11 resize, because there the effect changes the window's
size and has to map pointer input itself. The fractional scale changes nothing
input is measured in. Pointer events reach a Wayland surface in its own
logical coordinates, and the lever moves only the buffer behind that surface:
a client that honours it renders `logical × scale` pixels and declares the
viewport back to the logical size, which is what `wp_fractional_scale_v1`
requires it to do. So while the logical size stays the output's, input lands
where it looks by construction, and a client that changed its logical size
instead is exactly the one the coverage check catches. That argument is the
protocol's, not a measurement, and the bench below checks it with a pointer hit
test rather than taking it on trust.

#### Two other levers, and why they are not it

`ClientConnection::setScaleOverride()` already scales `xdg_output` size and
position, surface sizes, input and opaque regions, pointer and constraint
coordinates per client - but not `xdg_toplevel` configure sizes and not
`wl_output.mode`, because Xwayland needs neither. For an xdg-shell client the
result is therefore incoherent, and making it coherent is a change to KWin
rather than something an effect can do.

`xdg_toplevel.configure_bounds` steers only the initial floating size, which is
irrelevant to fullscreen and borderless and marginal for a windowed slot.
Viewporter is client-side; fifo, commit-timing and presentation-time carry no
size at all.

#### A defect this review found in shipped code

The advertisement is incoherent: `wl_output.mode` is falsified while
`xdg_output` continues to report the output's true size. SDL 2 believes the
falsified value only because `announce()` runs synchronously inside
`OutputInterface::bound`, so ours is the `done` it happens to process; had the
`xdg_output` one arrived first it would have derived a scale factor from the
disagreement instead. SDL 3 processes both and ends up with a mode list holding
the true and the falsified size together, which makes what its exclusive-mode
matcher picks unpredictable without running it. This is independent of Auto and
wants fixing on its own.

Fixed 2026-09-28 (item 15 of the open list; Jens: make `xdg_output` agree with
the told mode, and call in Fable if stuck). Fable read KWin 6.3.6, libwayland
1.23.1 and SDL 2.32.4 and 3.2.10 and found: only `AdvertisedMode` disagrees,
because the methods that send a scale already keep mode ÷ scale equal to
KWin's logical size; SDL 2 applies the first two `done` events and ignores
later ones, so it is unaffected either way, while SDL 3 reprocesses every
`done`, so a logical size sent after KWin's still takes effect; and KWin 6.3,
6.6 and master offer no hook where a program creates an `xdg_output`
(`XdgOutputV1Interface` is private to `xdgoutput_v1.cpp`). The lasting fix is
a small KWin change, a `bound` signal on the `xdg_output` global like
`OutputInterface::bound`, which the effect would use where KWin has it.

Until then `UpscaleLogicalSizes` (`logicalsize.cpp`), through libwayland's
public API only: a resource-created listener on each client the effect told a
smaller mode notices its `zxdg_output_v1` objects as they are made; for that
moment alone a protocol logger reads the `logical_position` KWin sends on the
new object, which says which output it is; an idle callback, which libwayland
runs after the round of requests and before KWin flushes, then sends the told
size - the mode divided by the output's own scale - and the `done` that
applies it (`wl_output.done` from version 3). `restore()` sends KWin's own
size back with the modes. Tested: the one-output session reads 85 × 85 from
the told client's `xdg_output` and 128 × 128 after the request is withdrawn;
the two-output session at scale 2 reads 43 × 43 from both outputs' objects,
told apart by position, and 64 × 64 after. Each assertion failed against an
effect that never told the size, never gave it back, or matched positions
wrongly.

#### The bench that settles all of it

Each application is run three ways - mode at bind, fractional scale after the
window, and both - with a late-mode negative control, recording the advertised
size, the committed buffer, whether the surface still covers its output, and
whether a pointer hit test still lands where it looks:

1. A GLFW 3.4 program fullscreen with a monitor, and undecorated at video-mode
   size: class A against class C, in one toolkit.
2. SDL 3 `testsprite --fullscreen`, with and without high pixel density, and
   with an exclusive mode, which also resolves the ambiguous mode list above.
3. SuperTuxKart 1.4 on OpenGL and on Vulkan, which is class B against class A in
   one program and tests the window-flag explanation directly.
4. A Godot 4.3 or later export with `--display-driver wayland`, fullscreen.
5. Wine 10 with `winewayland` and a DXVK sample, borderless and exclusive. Note
   that `ChangeDisplaySettings` fails there unless `EmulateModeset` is set.
6. vkmark with the mode plus a *fractional* scale in place of the integer one,
   to confirm the scale-1 gap actually closes for class D.
7. A Qt Quick fullscreen sample as the negative control for the clamp.

Beyond launch configurations, each of Auto's own transitions has an expected
result, so that a run can fail rather than only record:

| Transition | Passes when |
| --- | --- |
| The client honours the hint | the committed buffer shrinks within a few frames, the surface still covers its output, a pointer hit test at the centre and at one corner lands on the pixels drawn there, and the status reports the fractional scale as the method that reached it |
| The client ignores the hint | within `patienceInFrames` the preferred scale is back at the value the window had before, and the status says that no method reached the client rather than reporting a pending request |
| The surface stops covering its output | the preferred scale is restored on the next commit, not after the patience runs out, and the status names the lost coverage |
| KWin reapplies the output's scale | after moving the window to another output, or changing that output's scale, `nextTargetScale()` returns to the requested value within one configure |
| Configuration moves | after `reconfigure()` every window's preferred scale equals the value recorded before the request, with no request left standing |

The Qt sample is the natural source of the second row, since Qt clamps the hint
to one, and a GLFW program honours it, so it serves for the first, third and
fourth.

#### The bench, run 2026-09-29

Item 19 of the open list. Run in the conformance machine, each program in a
compositor of its own (KWin 6.3.6's virtual backend at 3840 × 2160, scale 1,
Mesa's llvmpipe and lavapipe), with the effect of the tree then current, All
applications checked, Quality, and one method for every slot of the global
profile: `Auto`, and `AdvertisedMode`, which is the mode at bind with the
surface scale where the mode did not reach the window, the bench's "both". The
pointer was moved by KWin's own input to three places, and a program that
reports where it sees the pointer was read. The runner and the probe programs
were scratch files under the ignored `build/auto-bench`; the table is what they
recorded.

| Program | Auto | Advertised mode | Pointer |
| --- | --- | --- | --- |
| GLFW 3.4, fullscreen on its monitor | told 2560 × 1440 at bind, which only sized the window it asked for; the window was made 3840 × 2160 and the surface scale shrank its framebuffer to 2560 × 1440 within 1.1 s; enlarged | the same, by the fallback | 1920,1080 read as framebuffer 1280,720, and so at 960,540 and 3000,1800: lands where it looks |
| GLFW 3.4, undecorated at the video mode's size | a plain 2560 × 1440 window from the told mode, presented windowed, left alone | the same | consistent inside the window |
| SDL 3.2.10 `testsprite`, desktop fullscreen | stays 3840 × 2160: neither lever | the same | – |
| the same with high pixel density | 2560 × 1440 by the surface scale; enlarged | the same | – |
| the same, exclusive at the listed 2560 × 1440 | 2560 × 1440 by the mode; enlarged | the same | – |
| Godot 4.7.2, `--display-driver wayland`, fullscreen | 2560 × 1440 by the surface scale (Godot reports scale 0.667); enlarged | the same | 1920,1080 read as 1280,720: lands where it looks |
| Wine 10.0 `winewayland`, a D3D11 sample, borderless and exclusive | the window sized from the told mode, 2560 × 1440, not covering the output | the same | – |
| vkmark 2025.01 | 2560 × 1440 from the mode, in a window that does not cover the output: refused | the same; mode and integer scale cannot say two thirds at scale 1 | – |
| Qt Quick 6.8 (`qml`), fullscreen | stays 3840 × 2160: Qt clamps the scale | the same | – |

What this settles, and what it found:

- The surface scale reaches GLFW 3.4, Godot 4.7 and SDL 3 with high pixel
  density, as the source reading said, keeps the window's logical size and so
  the pointer mapping, and is given back by Qt's patience: an animated Qt
  window had its scale back after thirty frames. A window that draws nothing
  new counts no frames, and its request stands until it does.
- SDL 3 without high pixel density and Qt are reached by neither lever; vkmark
  binds neither `wp_fractional_scale_v1` nor `wp_viewporter`, only an integer
  buffer scale, so the scale-1 gap stays open for it at Quality: only the mode
  and scale 2 of Performance reach it, as its shipped entry does.
- With the mode and the logical size told together, SDL 3 lists one coherent
  display of 2560 × 1440 and no 3840 × 2160 beside it, which resolves the
  ambiguous mode list the source review feared.
- The mode Auto tells at bind turns a window sized from the mode into a small
  plain window (GLFW undecorated, and Wine's Wayland driver): item 18, now with
  two programs to test it with.
- Wine's Wayland driver draws into a subsurface, which the effect refuses even
  at full size ("the window's surface has child surfaces"), and allocates its
  buffers with the height rounded up to a multiple of 128 (2176 for 2160, 1536
  for 1440). Both belong to item 35. DXVK from Debian's `dxvk-wine64`, a
  winelib build, did not load in Wine 10, so the sample ran on Wine's own
  Direct3D 11. `EmulateModeset` changed nothing: the sample never asked for
  another mode.
- Three defects in the effect, each fixed with a test that failed before:
  SDL 3.2.10 died with SIGFPE at start whenever it was told a mode at scale 1,
  because the told logical size arrived with a done of its own after KWin's
  had been applied (the division at `SDL_waylandvideo.c:1002`), now sent
  before KWin's done; the report asked the player to "select 2560 × 1440 in the game"
  for a program under All applications that Auto had reached, now the same as
  for a listed one; and a request standing when the output's scale changed, the
  fourth transition below, in its own section.
- Not run: the late-mode negative control, because the effect has no path that
  sends a mode after the window exists, and SuperTuxKart, measured under Auto
  in Jens's session on 2026-09-21 (above) and in all six presentations by the
  release check (item 16).

The transitions: honouring, as above; ignoring, as Qt; losing coverage, and
configuration moving, by `autoAsksTheWindowForAFractionalScale`; KWin
reapplying the output's scale, below.

#### Wayland Auto's supported scope, decided 2026-09-29

Item 19a. Jens decided that Wayland Auto enters the supported scope for the
programs that follow one of its levers: SDL's exclusive fullscreen through the
told mode, and GLFW 3.4, Godot 4.7 and SDL 3 with high pixel density through
the surface scale. The handbook's Auto row now says so, names Qt, vkmark and
SDL 3 without high pixel density as outside the scope with what the status
shows for them, and makes the bench above the scope's acceptance.

#### A window sized to the told screen, drawn over its output, 2026-09-29

Item 18, as Jens decided: the effect draws a normal Wayland window whose
surface has the size its program was told for its output over the whole
output, maps the pointer over the whole output onto it, and claims the pointer
beside it. How it works is in the handbook's section on telling one application
its screen is smaller and beside the code (`eligibility_over.cpp`,
`upscale_over.cpp`, `UpscalePictureInput`).

- GLFW 3.4's undecorated window came out decorated: GLFW asks libdecor for no
  decoration, libdecor found no plugins in the bench image ("falling back on no
  decorations"), and KWin 6.3.6 drew its title bar all the same, frame
  2562 × 1477 around the 2560 × 1440 client. So the rule measures the surface,
  and the picture leaves the decoration out.
- What the first build got wrong. Found by running it: the refusal chain still
  asked for a window covering its output and for a surface as large as the
  frame; and moving from beside the window onto it lost the first motion,
  because KWin's own hit test entered the surface again and set the seat's
  position before the filter mapped it. Found by reading KWin 6.3.6's input
  code: over a decoration KWin's pointer focus is empty and its decoration
  filter, which runs after the picture filter, takes the motion, so the filter
  now asks KWin's hover window and delivers a claimed pointer's motion itself.
  The same held for the X11 filter (item 18b), shown by
  `movesThePointerOverAHiddenTitleBar` with Aurorae's Plastik theme switched
  on: a presented game saw the first motion onto a hidden title bar, which
  arrives with the filter's re-entry, and not the next one along it (1302,611
  where 1322,611 was due) until the filter delivered the motion.
- Run in the conformance machine with `glfw_probe undecorated` under
  `AdvertisedMode` at Quality: the effect selected and scaled the window, a
  capture of the output showed the window's colour across all of 3840 × 2160
  with no title bar, and the probe read the pointer at 200,200 as 133.3,133.3,
  at 1920,1080 as 1280,720, at 3700,2000 as 2466.7,1333.3, at 640,370 (the
  hidden title bar) as 426.7,246.7 and at 1000,1000 as 666.7,666.7.
- `drawsAWindowOfTheToldSizeOverItsOutput` in the Wayland session covers an
  undecorated 85 × 85 window on the 128 × 128 screen: over the window, beside
  it, a click beside it, and back onto it.
- Not covered: Wine's Wayland driver, which draws into a subsurface the effect
  refuses (item 35). Which cursor KWin shows over a hidden decoration was
  looked at on 2026-10-06 and fixed: the decoration's, until the filters took
  its pointer away (K18 in the
  [known limitations](slice-known-limitations.md#progress)).

### Auto under test, 2026-09-21

Until this date no automated test drove Auto at runtime: every integration case
named its method. Two cases were added - `autoAsksTheWindowForAFractionalScale`
in the Wayland integration test, whose client now binds
`wp_fractional_scale_v1`, and `autoResizesAnUnmeasuredX11Window` in the X11
one - and the Wayland one found four defects, all in the Wayland half:

1. **A window drawing at full size was never asked.** Auto asked the candidate,
   and a full-size buffer is exactly what keeps a window from being the
   candidate. It now asks the window that qualifies in every respect but its
   buffer, `upscaleWindowAwaitingBuffer()`.
2. **Every release was undone at once.** `release()` gave the scale back
   before forgetting the request, and the `nextTargetScaleChanged` handler that
   re-asserts a standing request put it straight back - after the patience ran
   out and on lost coverage alike. The request is now forgotten first.
3. **An ignored request was asked again every thirty frames.** Released and
   forgotten, the next frame asked afresh. The request now stays, marked as
   ignored, until the window closes, the ratio changes or the settings do.
4. **Auto depended on something else keeping the effect active.** KWin calls
   only an active effect's paint hooks, which is where Auto asks and counts;
   with no candidate and no display showing, it never ran - which a Debug
   build's default frame rate display hid. `isActive()` now also holds while
   Auto has a window to ask or is waiting for an answer, and a window that
   stops qualifying - out of fullscreen, off its output, minimized, resized -
   gets its scale back from its own signals rather than from a paint that may
   not come.

The status also reports what Auto asked for: the surface scale on Wayland, and
the window size on X11, which it previously reported only for a method named
outright. Observed: both cases pass on Trixie. Jens's report of Auto working on
2026-09-21 is consistent with this: on X11 it was unaffected, and a Debug build
keeps the effect active. Which session it was is still to be recorded.

### Auto when the output's scale changes, 2026-09-29

The fourth transition in the bench's table, KWin reapplying the output's scale,
had no test, and reading `waylandscale.cpp` for the bench found it wrong. KWin
sets a window's scale to its output's again whenever that scale changes or the
window changes output. The effect took every such change for KWin undoing its
request and asked again of the scale the window had when first asked, and a
request that ended then gave that old scale back: a window asked at scale 1
kept being asked two thirds of scale 1 on an output now at scale 2, or got
scale 1 back there, drew a buffer smaller than the one asked for, and the effect
took that as reached. A change KWin makes is now the window's own scale from
then on, the one a ratio is asked of and the one given back.

Whether a request stands through the change or ends while the window has not
yet taken the output's new size depends on when the effect looks, so the new
case `aSurfaceScaleFollowsTheOutputScale` checks where both ways end: the
window, drawing at full size again, is asked four thirds at scale 2, and gets 2
back when the effect stops asking. It runs in both Wayland sessions, from scale
1 to 2 and from 2 to 1, through a scale switch added to the test driver. Against
the old code it failed 3 of 3 in each session; with the change it passed 5 of 5.

### The X11 request path on KWin 6.6, made deterministic, 2026-09-21

The X11 test on Ubuntu 26.04 failed intermittently: interleaved against
7f55154 on one machine, the tree then current passed 3 of 5 and 7f55154 5 of 5,
though 7f55154 also once took 144 s instead of 62. Traced by Fable on KWin
6.6.6, three defects in the X11 control, none reachable on 6.3.6, which never
reads the emulation property:

1. A client's ConfigureRequest that arrived during the withdrawal wait went to
   KWin, which answered with its stale cached geometry. The mirroring client
   set that as its mode, KWin enforced it, and the effect re-armed its
   withdrawal wait every 3 s for good. The filter now answers such requests
   with the true geometry.
2. A reconfiguration released a request the client had not answered yet, and
   the client's late answers then raced the new request. A release now waits
   for the client's answer or the end of the validation window, and
   `settled()` includes pending releases.
3. The withdrawal wait's fallback never made the request it promised. It now
   does, once, and validation judges the result.

The test's `lifecycle` also waited 100 ms after a client resize and asserted;
it now waits for the ConfigureNotify that answers it.

Observed by Fable on the fixed sources: 70 X11 iterations on 6.6.6 without a
failure (30 on the exact final sources), the full 26.04 suite 19 of 19 twice,
Trixie with GCC and with Clang 18 of 18 each, clang-tidy clean. Three
iterations in one pair of concurrent runs took 110-190 s and passed; their logs
were not kept, and the same wall-clock times in both runs suggest an outside
stall. Not established: the cause of the ~1 s stalls in the failing runs, and
why the Auto rework lost the race more often. Not exercised: the hosted runner
and a real session on 6.6.

## Remaining work on the X11 production integration

- [x] Watch how long the X11 test takes after the KWin 6.6 fix of 2026-09-21,
      agreed with Jens the same day. The pull request's CI runs it only on
      Trixie (KWin 6.3.6); Ubuntu 26.04 (KWin 6.6.6) runs it only in the
      nightly's resolute package jobs, amd64 and arm64. A normal run takes
      about 60 s. If runs there take markedly longer - Fable saw three passing
      iterations at 110-190 s, logs not kept - investigate the slow path:
      keep the full test output of such a run (`ctest --output-on-failure`
      drops it for a pass) and find what the X11 control or the session is
      waiting on. Jens's hypothesis, 2026-09-21: the slow local runs coincided
      with a language model running on this machine's GPU and CPU, so a slow
      run on CI's otherwise idle runners would be the telling one.
      Closed 2026-10-08: the nightly's Kubuntu 26.04 jobs (KWin 6.6.6) of
      2026-10-05 to 2026-10-08 report `upscale-x11-integration` at 74.0,
      75.8, 74.6, 74.2, 75.2, 73.9, 75.6 and 72.8 s, amd64 and arm64 alike
      (their `runtime-tests.xml`), where Trixie's KWin 6.3.6 takes 74 s for
      the suite as it now is; no slow path showed in four nights.

### Production X11 integration

Jens requested integration of the demonstrated mechanism into the actual effect
so that Tux Racer works without game configuration. Start state: the production
catalogue still gives Tux Racer no method; the proven controller exists only
in the ignored research build. End state for this implementation: a generic
profile-selectable X11 resize method, a shipped Tux Racer profile, truthful
requested/observed status, bounded negotiation and restoration on disable or
unload, with an automated X11 regression and the real-game isolation sequence.
Include selected borderless X11 and Wayland windows whose content exactly
covers one output. Preserve logical presentation and input mapping; a smaller
native window alone is insufficient. Arbitrary internal render targets and
universal game compatibility remain outside this implementation. No external
software patches or user game-setting changes are permitted.

Approach: separate X11 negotiation and native geometry ownership from rendering;
reuse existing profile matching and size calculation, restrict interception to
selected clients, preserve unrelated EWMH operations, and handle replacement
windows and output changes. Add the method to configuration and diagnostics,
exercise refusal and restoration as well as success, and verify the actual
production controller with Tux Racer plus an unrelated fullscreen X11 client.
The supported-scope gate requires both maintained compiler/container builds,
configured checks, virtual-backend runtime coverage and, decided by Jens on
2026-09-29 (item 94a), input checked on a real display for the supported
games. GPU import and real-TV acceptance remain the full-acceptance gate; HDR
and VRR are postponed to a later version (item 75).

Multi-output steering: use the selected window's output geometry and scale,
never the global active output. Test target and unrelated fullscreen clients
on separate outputs as well as on the same output. Xwayland's emulation is
per client connection and per server output, not a server per display. SFML
2.6.2 selects the primary RandR output when recreating a fullscreen window;
secondary-output and move cases must be measured and refused/restored when
the client's own mode selection does not match the target output.

Implementation progress:

- Added profile method `X11Resize`, separate requested/observed diagnostics,
  event interception and restoration, and the shipped Tux Racer profile. The
  controller uses exported KWin interfaces and XCB geometry operations.
- Added profiled full-output borderless eligibility for native Wayland and
  X11. The supplied surface must retain the whole logical destination. X11
  clients without matching emulation are restored after bounded negotiation.
- The maintained Trixie GCC build passed all 16 CTest entries. The X11 fixture
  uses separate connections and two 4K virtual outputs; fullscreen and
  borderless lifecycle cases passed on both outputs, alongside an unrelated
  fullscreen client. The native Wayland borderless case passed as well.
- Initial production-controller Tux Racer runs observed 1080p and 1440p
  supplied buffers with a 4K destination, normal restoration and an unrelated
  fullscreen glmark2 at 4K. These use the actual effect through the maintained
  test driver, which substitutes capture rendering for KWin's QPainter virtual
  backend. They do not validate physical GPU import or input.
- A traced startup found Tux Racer can discard a resize while changing game
  states, even after submitting a buffer. Initial requests wait for a supplied
  buffer; one failed negotiation restores normal geometry before retrying.
  Replacement windows already carrying the requested emulation remain eligible
  for early interception. A separate regression drops the first resize and
  confirms recovery; the non-cooperative fixture confirms bounded refusal.
- A two-output real-game run confirmed SFML moved Tux Racer from the secondary
  output to primary when recreating its window. Added the generic profile
  constraint `X11PrimaryOutputOnly`, enabled for Tux Racer, to refuse that
  request before touching geometry. Real-game rerun
  `run-production-secondary-1789814123` retained Tux Racer's original XID,
  secondary-output position and normal 4K buffer throughout. The additional
  regression passed; the generic fixture supports either output.
- Final traced production run `run-production-1789814425` passed the independent
  verifier. Actual Tux Racer viewport/swap phases were 4K/1, 1080p/171, 4K/14,
  1080p/868, 4K/2, 1440p/465, 4K/462, 1080p/475 and 4K/585. Short restoration
  and recreation phases remain in the observation, including the startup
  retry. Settled reduced buffers had a 4K destination and matching emulation.
  The unrelated fullscreen glmark2 kept a 4K viewport for all 7274 swaps and
  a 4K supplied buffer throughout. Both applications closed normally with
  status 0; no reconstructed trace state was counted as a rendering call.
- GCC and Clang builds succeeded on both maintained environments, warnings as
  errors. Trixie passed all 16 CTest entries and neon passed all 11 available
  entries. The latest X11 regression passed its fullscreen/borderless cases,
  both output positions, unavailable-mode refusal, primary-only restriction,
  bounded retry and disable/unload/reload restoration. Neon does not currently
  build the repository's QPainter integration driver, so these X11 runtime
  results remain minimum-version results, not a modern-KWin runtime claim.
- Both pre-commit stages passed; explicit new-file and final documentation
  checks supplement the tracked-file run. Plugin metadata passed its schema
  check. Static analysis passed all production translation units: the first
  pass crashed in LLVM's include sorter for `upscale.cpp`, whose stable-file
  rerun passed without changing the enabled checks.
- A Trixie amd64 snapshot package built through `debian/rules`, passed all 16
  package-build tests and Lintian, and passed installation, reinstallation,
  installed effect/settings factory loading, removal and purge in a fresh
  disposable container. Artifacts are under `build/x11-implementation-package/`.
  This is a local test package; no release or host installation was performed.

### Independent output policy and pixel threshold

Starting state: X11 requests belong to a window and output, but render
selection still rejects simultaneous candidates across different outputs.
There is no minimum output resolution, and a global preset can override a
profile's Native choice. The owner requires secondary outputs to participate
independently and clarified that the threshold compares total physical pixels,
not separate dimensions.

End state: each output independently selects its eligible fullscreen or
profiled borderless window. A global minimum pixel count defaults to Full HD
(2,073,600), with a per-application override. Equality and smaller outputs
bypass both requests and FSR; zero disables the threshold. Native application
rules explicitly bypass requests and rendering even with a global preset.
Existing restrictions on unsupported client behavior remain separate.

Scope: shared policy, settings, negotiation, per-output selection and regression
coverage. Exclusions: arbitrary internal game render targets, new launch
mechanisms, rotated-output support and closing physical acceptance by inference.
Dependencies: the controllers and borderless eligibility above. Supported-scope
gate: pixel boundary/ultrawide tests, settings persistence, Wayland policy tests,
two-output X11 isolation and simultaneous scaling, both maintained builds and
required checks. Full acceptance still includes real multi-output GPU rendering,
input and output movement on wzpc. Planned checks are not yet results.

Observed during implementation:

- Added shared pixel-count comparison with widened multiplication, global and
  per-profile settings, Native opt-out precedence and output-scoped selection.
  Requested Wayland sizes and rendered-buffer records also retain output/window
  identity instead of letting another display replace their diagnostics.
- Initial Trixie GCC passed all 16 tests, including threshold inheritance,
  equality, per-profile override and Native behavior for native Wayland. The
  X11 case exercises Native and threshold bypass on the second output while
  the first stays scaled, then observes scaler captures for both outputs.
- The first Clang run caught an existing fixture assumption that RandR monitor
  indices followed horizontal position. KWin 6.3.6 resolves EWMH fullscreen
  indices through `xcb_randr_get_monitors`; the fixture now resolves its intended
  origin through that list too. The corrected GCC suite passed all 16 tests.
- Both updated neon builds passed their 11 available tests. The corrected
  Trixie Clang suite also passed all 16 tests. Both pre-commit stages passed,
  including explicit checks of the new files. Static analysis found the added
  refusal messages pushed their switch beyond the function-size limit; those
  messages were split into a separate helper for the final focused rerun.
  That rerun passed static analysis; all four compiler/environment builds and
  their focused resolution/snapshot tests passed after the split as well.
- Real-game trace `run-production-1789815621` passed the independent verifier.
  Tux Racer's actual viewport/swap phases were 4K/1, 1080p/177, 4K/13,
  1080p/858, 4K/2, 1440p/464, 4K/452, 1080p/475 and 4K/588. Settled reduced
  buffers covered the 4K destination. The unrelated fullscreen glmark2 kept
  a 4K viewport for all 6694 swaps and a 4K supplied buffer throughout; both
  applications exited normally. This run used the new default Full HD
  threshold and retains the startup retry in the observation.
- The updated test package under `build/pixel-policy-package/` passed all 16
  package-build tests, installation/reinstallation, installed factory loading,
  removal and purge. Metadata validation passed. Lintian returned success with
  two long-snapshot-filename warnings for the `.changes` and `.buildinfo` files.
  The package contains the complete policy; it precedes the behavior-preserving
  split of the refusal-message helper. No host install or release was performed.
- Physical acceptance remains open: mixed-resolution/scale outputs, output
  movement, actual GPU import and input must still be exercised on wzpc.

- [x] Establish what a loaded effect can do to a game the user started, and
      implement the one mechanism that was observed to work.
- [ ] Accept it in the real session and on the television: input, pointer
      confinement, output and scale changes, restoration, HDR and VRR.
- [ ] Resolve the recorded compatibility and input gaps on both KWin targets,
      including Xwayland and the fullscreen-desktop clients this cannot reach.
- [ ] Complete the acceptance criteria and document supported limitations.

PR #14 review follow-up: Wayland advertisement history is now keyed by the
actual client connection and output. Another instance of the same executable
cannot replace the selected window’s reported request; client/output destruction
clears its records. Disabling control clears retained history even after a
previous reconfiguration restored the protocol resources. The integration test
starts another connection with a different target while keeping the first
window selected. The combined candidate passed both Trixie compiler suites and the new client-identity regression.

Combined PR validation found that sanitizer LD_PRELOAD propagated from KWin to
system Xwayland/xkbcomp. LeakSanitizer then failed xkbcomp before the X11 client
could run. The private test session now launches Xwayland through a temporary
PATH wrapper which drops only that preload for the distribution helper tree;
KWin, the plugin and the instrumented test client retain sanitizer coverage.
The initial sanitizer run failed; after this harness fix and fixture synchronization, all 15 instrumented runtime tests passed.
FreeBSD package mapping now includes the new XCB dependencies and Xwayland,
checked against the official ports inventory; no new BSD runtime result is claimed.

### Review and validation follow-up, 2026-09-19

The owner-supplied review identified four valid issues in the X11/output state
handling: ConfigureNotify's typed structure omits the final four wire bytes;
colour refusal was not invalidated by output changes; released requests could
remain in status; and repeated fullscreen entry on one window consumed the
replacement budget. These are corrected with a padded 32-byte event, output
change invalidation, request cleanup and distinct-window counting. Selection
and its signal watchers now live in their own source file to retain the file
size limit. Regressions exercise colour recovery without effect reconfiguration,
refused-request status and eight fullscreen transitions on the same window.

The separate claim that blocked geometry updates leave KWin's logical frame
unchanged does not match the inspected 6.3.6 and master implementation:
`moveResizeInternal()` assigns the frame/client/buffer rectangles before the
native configure guard. Retain the non-flushing pair and test the intercepted
fullscreen request from an initially smaller, already-emulated window. Its
logical full-output coverage and actual capture must succeed after settling.
The focused regression passed: eight fullscreen transitions completed in
about 4.6 seconds, with a 1920 × 1080 buffer, 3840 × 2160 logical frame and
viewport destination, a captured frame and no replacement-cap refusal.

Sanitizer testing also exposed a fixture timing issue: initial X geometry could
match before KWin had managed the window and acknowledged fullscreen. The
fixture now waits for management and the test waits for fullscreen state before
checking final monitor placement. Its corrected sanitizer runtime suite passed
before the review fixes, taking about 128 seconds, so instrumented integration
sessions have a bounded 300-second CTest timeout (ordinary runs remain at 100).
A fresh container also exposed missing `/tmp/.X11-unix` initialization: maintained
images now create the standard sticky socket directory because no tmpfiles
service runs there. Test-only Xwayland preload isolation does not change the
installed plugin's launch requirements.

The documentation audit covered all human Markdown documents, active slice
records, configuration, workflows and source claims. Corrected implementation
status, settings semantics, renderer formats, obsolete launch proposals and
acceptance claims; checked local links and anchors. The completed temporary
audit document was removed after both hook stages passed. The source-led tasks
above preserve the owner's requested compatibility investigations. Real-device
acceptance remains in its owning slices. The PR must still pass its hosted checks and exact-revision review after publication;
local results are recorded below.

Final local combined-candidate validation:

- Trixie GCC and Clang: all 16 CTest entries passed; the X11 suite includes the
  timing fix, both-output policy, bounded refusal, restoration and repeated
  fullscreen transitions. Neon GCC and Clang: all 11 available entries passed.
  Every build used warnings as errors and its own environment/compiler directory.
- clang-tidy and plugin metadata schema validation passed, including the new
  selection translation unit. Both pre-commit stages passed, and all 18 remaining
  Markdown documents passed the local file/anchor check.
- Address/undefined sanitizers: all 15 runtime entries passed, including all 12
  X11 test cases. One pre-commit wrapper invocation also noticed a concurrent
  documentation-only edit; that was not a runtime-test failure. The separate
  configured fuzzing hook passed its 60-second run after the tree settled.
- ThreadSanitizer passed all 15 runtime entries in the maintained container with
  CI's seccomp setting. Coverage passed at 93.8% of plugin C++ lines (2296/2449).
- FreeBSD dependency-name translation succeeded with the added XCB/Xwayland
  requirements. No new FreeBSD build or physical-output acceptance is claimed.

The earlier real-game traces and package checks remain the observed evidence for
negotiation and installation; they predate these review corrections. Hosted
package checks validate the submitted source revision separately. Do not treat
this local validation as a new physical Tux Racer or television run.

The follow-up handbook update makes the owner's isolation and broad game/Wine
compatibility goals explicit acceptance gates and corrects a stale single-output
rendering description. Its matrix is planned acceptance, not additional passing
game results. The source-led compatibility tasks above own the known reproducers;
new failures extend those investigations without claiming universal coverage.

The latest review identified stale refusal state when an operating system reuses
a departed client's PID. The fix retains state across prompt XID replacement,
then expires orphaned request/refusal/retry state after three seconds without
another managed window closing. A still-present matching window retains its
state. Validation tokens remain unique across expiry. The added regression
checks that immediate replacement retains refusal and a later same-key launch
can negotiate without reconfiguration. The follow-up passed all 16 Trixie tests
with GCC and Clang, all 11 neon tests with each compiler, focused clang-tidy,
and all 15 runtime tests under address/undefined sanitizers and ThreadSanitizer.
The X11 suite now passes 13 cases. The configured fuzzing hook passed; refreshed
coverage is 93.7% (2317/2473 plugin C++ lines). Hosted checks and review must
still validate the published revision; physical acceptance remains open.

Hosted run `35442425006` passed compilers, instrumentation, static analysis and
the binary package checks, but the source-archive test failed during initial
secondary-output placement. Initial geometry settled just beyond the
assertion's five-second timeout. Synchronize fixture setup with the
fullscreen acknowledgement before inspecting placement, with an explicit bounded
startup timeout. Repeat the virtual integration check and run the required
container/compiler and hook checks before publishing the correction.

The correction passed all 16 Trixie tests with GCC and Clang, warnings as errors,
and three additional consecutive X11 integration runs (68.87, 69.08 and 63.97
seconds). Both neon compilers built and passed all 11 available tests. These
checks exercise virtual sessions only; physical acceptance remains open.
Both full hook stages, clang-tidy and plugin metadata validation passed as well.
The source-archive validation and its environment limitations are recorded in the
[release pipeline](slice-build-release-pipeline.md#hosted-publication-filename-correction-2026-09-19).

The seven open review threads were checked against the current implementation
and resolved individually: non-null catalogue assertions, documented catalogue
count, asynchronous window picking, cleared output measurements, per-client/output
advertisements, plural-aware frame counts and departed-client state expiry are
present with regression coverage. The two earlier findings outside the diff
(historical rendering status and scoped GL allocation errors) are fixed too.
No review was dismissed and no approval override was requested. Every push still
requires a fresh approval for its exact revision.

- [x] ~~Implement the `UserConfigured` method~~: dropped by Jens on 2026-09-29
      (item 21). On/Off per presentation stands; a slot set to Off sends
      nothing, a smaller buffer the player chose is enlarged all the same, and
      the status names the size to choose.

### X11 integration tests on KWin 6.6, 2026-09-19

The two tests added with the per-application X11 rules,
`repeatedFullscreenTransitions` and `independentOutputRules`, failed the
nightly's Ubuntu 26.04 package jobs. They had been validated on Trixie's KWin
6.3.6 and on neon, whose eleven available entries exclude the integration
tests because they only register below KWin 6.7. Ubuntu 26.04 carries 6.6.6,
where they register and run. Both failures were in the tests, not the plugin.

`repeatedFullscreenTransitions` asserted the substring
`"true true QRectF(0,0 3840x2160)"` against the driver's window dump. Those two
booleans are `isNormalWindow()` and `noBorder()`, and the test is about neither:
its own comment is about KWin updating the logical frame to cover the output
while the native configure is blocked. On 6.6.6 the window reports `true false`
with the frame geometry already correct, so the assertion was pinning KWin's
decoration state by accident. The driver now labels the geometries it prints
and the test anchors on `frame QRectF(0,0 3840x2160)`. Labelling was needed
because the unlabelled dump is not stable across versions either: `geometryF()`
returns `KWin::RectF` from 6.6 and `QRectF` before it, which is the same
boundary `compatibility.h` already detects as `UPSCALE_REGION_API`.

`independentOutputRules` reconfigured, waited a fixed 500 ms and compared.
Reconfiguring restores every managed window before applying the rules again, so
a window the changed rule does not concern still leaves its reduced mode and has
to return to it, and 500 ms did not cover that on amd64. QtTest reported the
round trip precisely: "8100 ms would have been sufficient this time". The test
now waits for the window with a 15 s bound, and the fixed delay stays only after
it has settled, where it still serves its purpose of catching the changed rule
wrongly resizing the other window.

The 8.1 s is this control's own documented retry path, not a stall. A request is
validated 3 s after it is issued; a failed validation restores and reschedules
250 ms later; that request is validated 3 s later again. About 6.25 s of timers
plus round trips is what was measured.

Open question, not a test defect: on 6.6.6 the request issued after a
reconfiguration's restore does not pass validation and only the retry recovers
it, where 6.3.6 succeeds within the original 500 ms. It self-corrects, but it
leaves the game at the wrong resolution meanwhile.

**How long that is was measured again on 2026-09-20, and once is not enough to
know it.** The nightly's resolute jobs failed on both architectures with the
15 s bound above, and in the same container here QtTest reported that
`lifecycle(secondary-fullscreen)` needed **18350 ms**. So the wait is not the
8.1 s of a single retry: it varies between roughly eight and nineteen seconds
on the same build, which suggests more than one validation failing in a row
rather than a fixed path. Every bound in that case is now 30 s - chosen to
cover the worst seen with room, not to make a number pass - and the README
tells a user up to twenty seconds rather than about eight.

That variability is the part worth investigating: a user changing a preset on
KWin 6.6 waits an unpredictable time, and a retry path whose length depends on
how many validations fail is not something to leave undescribed in the
handbook once it is understood. Not investigated here.

Observed results, both from an isolated copy of the branch head under `build/`
so that another session's concurrent edits could not affect them:

- Ubuntu 26.04, KWin 6.6.6: `upscale-x11-integration` 100% passed, 66.65 s,
  all thirteen cases. Before the fixes, on the same image, `independentOutputRules`
  and `repeatedFullscreenTransitions` failed exactly as the nightly reported.
- Debian Trixie, KWin 6.3.6, warnings as errors: 100% passed, 54.72 s.

`upscale-check:local` on the development machine is stale and has no
`/tmp/.X11-unix`, which `containers/trixie/Containerfile` creates. Every X11
case fails there in about 210 ms with `kwin_xwl: /tmp/.X11-unix does not exist`
before any test logic runs. That is an image to rebuild, not a code failure.

### The arm64 package job refuses a slow machine, and a validation-window fix did not cure it

Where the evidence in this section comes from, because the two are not
interchangeable: the failures below were seen in **hosted** runs of the package
job, one scheduled nightly on `master` and the rest manual verify-only
dispatches of `nightly.yml` on the packaging branch. Everything under
**Reproduction** and **What was tried and rejected** is **local**, in a
container on a developer's machine, and is evidence about the mechanism rather
than about the pipeline.

The hosted `resolute arm64` package job fails one X11 integration case per run,
and never the same one: `repeatedFullscreenTransitions` on 2026-09-19,
`lifecycle(primary-fullscreen)` on 2026-09-20, and `repeatedFullscreenTransitions`
again on the re-run of that same commit. The suite's runtime moved with it -
88.6 s, 61.1 s, then 156.2 s for the identical thirteen cases - which is the
runner's speed rather than the change under test. `resolute amd64` passes.

**Reproduction.** `pipeline-resolute` (Ubuntu 26.04, KWin 6.6.6) with
`--cpus=1` reproduces it exactly: same case, same line 135, same refusal text.
Unconstrained on the same image it passes, which is why amd64 never shows it.
The image needs `/tmp/.X11-unix` created and the `debian/control` build
dependencies installed first; see the note at the end of this section.

**What is established.** `begin()` validates a request three seconds after
making it, and `unmetCondition()` then reads the client's buffer. A client
answers a resize on a frame it is given the chance to draw, and that runner
presents every 3.1 s, so the verdict can be reached before one frame carries
the answer. Every failing run logs the same refusal: "The application
repeatedly replaced its window without accepting the request."

**What was tried and rejected.** Deferring validation while the output had
presented fewer than N frames, bounded by a cap, frame-driven rather than
polled. Three variants were measured under `--cpus=1`, five clean sequential
runs each. All failed, and the failing assertions reported the same
32.5-33.4 s requirement against their 30 s windows whether the cap allowed 33 s
or 15 s - so the deferral was not what determined the outcome. Worse, the
one-frame variant failed 3/3 unconstrained, where the unmodified code passes
100%: the change regressed ordinary hardware and was reverted in full.

**The open lead.** `attempt.count` in `begin()` increments whenever the key's
`X11Window` differs from the last, and `m_attempts` is only cleared by a
successful validation. `repeatedFullscreenTransitions` legitimately replaces
its window eight times; where validations do not succeed promptly the count
passes six and the effect refuses, telling the user their application would not
cooperate when what failed to keep up was the machine. That is the refusal the
nightly logs, and it is untouched by any validation-window change. Not yet
investigated: whether the count should ignore a replacement the effect's own
restore provoked, decay with time, or reset on a deferred request.

**Consequence for the release.** `publish` depends on `package`, and
`tools/release_assets.py` requires the complete distribution x architecture
matrix, so a missing `deliverable-resolute-arm64` blocks the nightly release
entirely. There is no partial-matrix route that does not weaken that check.

Both maintained images are stale against `debian/control`: they predate
`libxcb-randr0-dev` and `libxcb-composite0-dev`, so a container build fails to
configure until the build dependencies are installed, and `pipeline-resolute`
has no `/tmp/.X11-unix`, so every X11 case fails in about 300 ms before any
test logic runs. Rebuilding them is outstanding and is not a code failure.

### What actually cured it: the client committed its buffer too late

The refusal counts window replacements without a successful validation, and the
validation reads the client's buffer. The test client was answering a resize in
the wrong order: on `ConfigureNotify` it called `mode()` first, which is several
synchronous RandR round trips, and only painted afterwards. On a slow machine
those round trips outlast the three-second validation window, so the effect read
the buffer from before the resize, refused the request as "the application
supplied a 3840 x 2160 buffer where 1920 x 1080 was requested", restored, and
retried - which is what drove the replacement count past six and produced the
refusal the nightly logged.

`X11Client::dispatch()` now paints the new size before anything that can block,
and paints again after the emulated mode is established, which is what a client
does anyway. Nothing in the plugin changed: the validation window, the retry and
the replacement counter are untouched.

**Observed, locally.** Ubuntu 26.04 with KWin 6.6.6, the image built from
`containers/package` on a developer's machine, not a hosted runner: before the
change the suite failed two cases, after it thirteen of thirteen pass. Repeated under the documented `--cpus=1`
reproduction, which is the constraint that reproduces the nightly: thirteen of
thirteen pass. Debian Trixie with KWin 6.3.6 natively: thirteen of thirteen
pass, as before, so ordinary hardware is not regressed - which is where the
rejected frame-deferral variant above failed.

This supersedes the timeout raise that was tried first. Raising the bound from
5 s to 30 s moved QTest's own verdict from "8250 ms would have been sufficient"
to "33250 ms would have been sufficient": the same 3250 ms - the validation
window plus the reschedule - measured from whenever the wait gave up. A bound
was never going to reach it.

**Hosted confirmation is outstanding.** No run of the package job has yet
carried this change. Until one has, the cure is established on the mechanism
and on a local reproduction of it, and not on the pipeline that reported the
failure.

2026-09-28: no hosted job could carry it any more. Since the pipeline's
reorganisation (#19) the package jobs build without tests and the package test
stage only installs, so the suite met KWin 6.6 nowhere. The nightly now runs the
checks, `run-checks.py gcc`, in a Kubuntu 26.04 container on both architectures,
for the target `tools/ci_targets.py` marks as checked; like KWin master it does
not gate publication. Run locally first, on KWin 6.6.6 with Xwayland 24.1.10,
nine X11 cases failed, none because of the effect:

- The Wine cases' stand-in was a renamed copy of `sleep`, which Ubuntu 26.04's
  multi-call uutils refuses to be under another name. And KWin 6.6 takes an
  X11 window's process from its connection through XRes, where 6.3 took
  `_NET_WM_PID`, so a window the test process made could no longer claim a Wine
  process. The window is now made by a process of its own under the Wine name,
  `autotests/x11_game_standin.cpp`.
- Xwayland 24.1.10 scales an explicit input shape with the viewport, where
  24.1.6 left it at the drawable's size. Motion and clicks land correctly
  without the effect's repair; the preconditions now accept both.
- KWin 6.6 leaves a window withdrawn right after mapping mapped, and its client
  hears no UnmapNotify, with or without the effect. `withdrawnWhileHeld` skips
  on 6.6 and later; 6.3 keeps it.

Observed after the changes, locally: `run-checks.py gcc` in the Kubuntu 26.04
image passed with every session, `upscale-x11-integration` in 62 s, the usual
time; Trixie GCC and Clang passed. Hosted: pending the first nightly with it.

The same change of source split the effect's own view of a window's process
on 6.6: its hold of a first mapping read `_NET_WM_PID`, everything after it
`window->pid()`, which 6.6 takes from XRes. A program that leaves
`_NET_WM_PID` unset was therefore recognized once KWin managed its window, but
not while its mapping could still be held. The hold now asks XRes itself where
`_NET_WM_PID` is unset (`mappingProcess()` in `x11resolution_startup.cpp`),
which the session proxy answers with the program's own PID. The new case
`anUnnamedProgramIsHeldAtItsFirstMapping` starts the X11 stand-in without
`_NET_WM_PID`: on KWin 6.6 its window was visible at 1024 × 768 before the
change in three runs of three, and at 1920 × 1080 after it in three of three.
It skips on 6.3, which cannot tell whose such a window is at all.

The first hosted run of the job, the verify-only nightly 36456685843 at
`7eac56e`, passed on arm64 and failed on amd64 in one case,
`repeatedFullscreenTransitions`, with "The application supplied a 3840 x 2160
buffer where 1920 x 1080 was requested"; the session took 154 s. Its log showed
a restore, the wait for the client to withdraw its emulated mode, and a new
request at once, with the withdrawal arriving only after it. The request came
from `fullscreenRequest()`, which begins one for the client's own fullscreen
message and did not look at that wait, unlike `ask()`. On KWin 6.6 the late
withdrawal sizes the window to its whole frame, validation fails the request,
and the one retry a program gets was spent on the first such transition, so
the third was refused. It needs only a client that re-enters fullscreen before
it has answered leaving it, which the runner's pace made of the test's own
transitions. `fullscreenRequest()` now leaves such a window to KWin, and
`apply()` asks once the withdrawal has arrived. The new case
`reenteringFullscreenAtOnce` (`x11_fullscreen_test.cpp`) sends both messages
back to back four times: on KWin 6.6.6 it failed eight runs of eight before the
change, with the runner's message and its order of events, and passed eight of
eight after it, with no validation failure and no retry in any log.

### The Kubuntu package job still fails, and could not be reproduced here

The hosted `resolute` package job fails on both architectures on `4ec65c3`,
which carries the buffer-ordering fix, while `trixie` passes on both and all
five distribution-package jobs pass. It is always `upscale-x11-integration`,
and always with QtTest's own verdict rather than a refusal:

    lifecycle(primary-fullscreen) ... the requested timeout (30000 ms) was too
    short, 33050 ms would have been sufficient this time.
    Loc: [./autotests/x11_integration_test.cpp(149)]

That figure is the signature worth keeping. QTRY re-runs its loop for twice the
bound after timing out and reports `timeout + elapsed-in-the-second-loop`, so
33050 against 30000 means the condition became true 3050 ms into the second
loop - and 8250 against 5000 meant 3250 ms into it. Three runs, three bounds,
the same ~3.1 s measured from wherever the first loop happened to stop. A
bound that is simply too small cannot produce that: the second loop polls
identically, so a fixed amount of work would complete at a fixed time.

**Not reproduced here, after four attempts**, all on `containers/package` built
from `ubuntu:26.04`, all passing:

| Attempt | Result |
| --- | --- |
| `upscale-x11-integration` alone | 13 of 13 |
| the same under `--cpus=1` | 13 of 13 |
| the whole suite at `CTEST_PARALLEL_LEVEL=4` | 17 of 17 |
| the same constrained to `--cpus=4`, as the runner has | 17 of 17 |

The package job runs the suite through `dh_auto_test`, which honours
`CTEST_PARALLEL_LEVEL` from `DEB_BUILD_OPTIONS`, so several nested KWin
sessions do share the runner. That was the most promising explanation and it
did not hold here.

**What was done instead of a claimed fix.** The waits that have failed in
hosted runs now report what they saw, what they wanted, and the effect's own
status, through `UPSCALE_TRY_GEOMETRY`. `QTRY_COMPARE` has no message form, so
three hosted failures in a row reported only that a wait expired, and each had
to be guessed at. The next one will say what the effect decided.

### What it was: KWin 6.6 undoes a request the client's withdrawal overtakes, 2026-09-21

Reproduced and fixed. **It was a real defect of the effect on KWin 6.6, not a
timeout and not a slow runner**, and it cannot occur on the minimum supported
KWin, which is why Trixie never showed it.

**The verdict had been misread.** QtTest's "N ms would have been sufficient"
counts the 50 ms steps of its polling loop, not time, and it is also printed
when a condition holds at one step and fails at the next: the first loop ends
early and the report adds the whole bound to the second loop's count. A probe
in the Ubuntu 26.04 image showed a 2000 ms bound at 100 ms per step reporting
"2800" while 5.9 s of wall time passed. So the 5 s, 15 s and 30 s bounds all
reporting "bound plus about 3.1 s" meant **the wait lasted about 3.1 s every
time**, and the hosted amd64 runner was fast, not slow: its whole X11 suite
took 59.5 s while "containing" a 33 s wait that never happened.

**Reproduced from the PR head `f8577f4`** in `localhost/upscale-package:resolute`
(KWin 6.6.6, Xwayland 24.1.10): the first run failed
`lifecycle(primary-fullscreen)` with "33100 ms would have been sufficient", and
`--repeat until-fail:6` failed on the third iteration, both fullscreen rows.

**The mechanism**, from a timestamped effect log with the geometry polled every
10 ms:

    after configure(true)                       geometry 3840x2160
    [+14 ms]   effect requests 1920x1080
    [+17 ms]                                    geometry 1920x1080
    [+35 ms]                                    geometry 3840x2160   <- undone
    [+3.1 s]   validation retry requests 1920x1080
    [+3117 ms]                                  geometry 1920x1080

KWin 6.6's `X11Window::propertyNotifyEvent` answers a PropertyNotify for
`_XWAYLAND_RANDR_EMU_MONITOR_RECTS` - the atom KWin calls
`xwayland_xrandr_emulation` - with `configure(m_bufferGeometry)`, and
`X11Window::configure()` sizes the client to the emulated mode the property
names, or to the whole frame when the property is gone. Present in KWin master
and in 6.6.0, absent in 6.3.6, 6.4.0 and 6.5.0; checked in the sources, not
assumed. Xwayland sets or deletes that property on every RandR mode change. So
the effect's restore sizes the window back to native, the client withdraws its
emulated mode as a real client does, Xwayland deletes the property - and the
effect's next request goes out before KWin has processed the notification.
KWin then sizes the client to the full frame, undoing the request; the client
answers that by withdrawing again, overwriting its own new mode too.
Validation fails three seconds later, the retry restores and re-requests
250 ms after that, and that one holds. The same mechanism explains the 8.1 to
8.3 s this document recorded on 6.6 as an open question - 5 s plus about
3.2 s - and the 18 350 ms case. A 50 ms poll sometimes sampled inside the 18 ms
the first request stood, which is why it only failed sometimes.

**The fix waits for the withdrawal before asking again.** `restore()` notes
whether the client held an emulated mode when the window was handed back and,
if so, the next request waits for the property to change, with a 3000 ms
fallback so that a client which never withdraws still gets its request and
validation says what happened. The event filter takes `XCB_PROPERTY_NOTIFY` for
it and schedules the request after KWin's own handling of the same event. The
test's `UPSCALE_TRY_GEOMETRY` no longer uses a QTRY loop: it polls every 10 ms,
records every geometry it saw, and on failure prints that trace and the
effect's status. No bound was raised, and none is needed.

**Observed on `f8577f4` with the fix**, all in detached containers: on Ubuntu
26.04 with GCC, `ctest -R upscale-x11-integration --repeat until-fail:8` passed
8 of 8, then the whole suite 17 of 17, the X11 suite about 5 s shorter than
before because the retries are gone; on Trixie, GCC and Clang, 17 of 17 each.
The same fix carried onto the settings redesign is verified separately.

**Not verifiable here: the hosted runner itself.** The next nightly or package
run on `resolute` is what confirms it; a failure there now prints the geometry
trace and the effect's status instead of a misleading bound.

### wzpc regression investigation, 2026-09-23

With candidate `94a6804`, Jens reports ETR's pointer confined to the upper
left, a racing image missing its right and bottom, then native 3840 × 2160.
The journal records repeated window replacement exhausting the request
limit at 21:54:50. That explains the final refusal, but does not establish
the cause of the clipping or confinement. ETR was initially tested with the
explicit smaller-X11-buffer method; Auto takes the same X11 resize path.
SuperTuxKart works in X11 mode according to Jens; this is not a Wayland
acceptance result. The previously documented real ETR run used its default
game configuration, and the nested tests do not establish physical-pointer
acceptance. Compare the working history and reproduce the transitions
before changing negotiation or input mapping. No geometry fix is yet
validated.

Jens subsequently tested SuperTuxKart launched with `IRR_DEVICE_TYPE=wayland`
on the wzpc session. The effect reported `windowsystem=wayland`, a 2560 × 1440
supplied buffer, 3840 × 2160 destination and active FSR. Jens confirmed the
test was fine. Both X11 and native Wayland STK runs now have his acceptance
for this candidate; ETR remains open.

An exploratory transition probe asked an already effect-presented X11 client
to establish its emulated mode later. Both the existing code and an attempted
handover change retained effect presentation. The probe did not establish
that Xwayland had committed a viewport, so this is not evidence of double
scaling. The attempted change and exploratory assertion were withdrawn from
the diagnostic build. Double input mapping remains a hypothesis to check
against actual emulation and surface-size transitions.

The first isolated ETR runs on the PR candidate and pre-PR `94d93e0` used
incorrectly escaped configuration text. Their smaller-buffer observations do
not establish behaviour with the intended settings and are not a valid
regression comparison. The attempted GLX swap hook did not capture the game's
viewport either. A virtual-backend `--scale 3` run enlarged its output pixels
without reproducing wzpc's logical desktop scale; do not call it a 300% test.

With corrected disposable configuration, actual ETR 0.8.4 reproduces the
replacement loop on the current candidate in Trixie's isolated KWin. Logging
X11 events read by SFML shows every smaller replacement receiving a native
3840 × 2160 configure, until six replacements exhaust the limit. The existing
fullscreen filter resolves eligibility from the window's state before KWin
processes the fullscreen request. A small replacement is still windowed then,
so it misses the filter which prevents precisely that native configure.

A new integration regression records all ConfigureNotify sizes rather than
checking only the final geometry. Before the fix it fails with 1920 × 1080,
1920 × 1080, 3840 × 2160, 1920 × 1080. Resolving the incoming fullscreen
request against fullscreen settings makes that focused regression pass
(3 QtTest cases including setup/cleanup). The full Trixie GCC X11 suite then
passes all 16 QtTest cases. Actual ETR now settles after one replacement at
2560 × 1440, presented by Xwayland; its direct glViewport call also reports
2560 × 1440. The smaller replacement receives no intervening native configure.
This does not yet establish the cause of the hardware cropping or restricted
pointer. No new coordinate transform has been added. Jens clarified that the
pointer defect may have existed undetected; there is no earlier positive ETR
pointer result establishing it as a regression.

The fix is included in the native Release build timestamped
2026-09-23T20:43:57Z, built with warnings as errors and installed through CMake.
The installed effect is byte-identical to the build output. At installation,
`org.kde.KWin` had no bus owner, so it awaits the next login. Hardware pointer
and race-image checks are requested. This is a developer try-build; finishing
checks, commit and push remain outstanding. PR #21 is still open and draft at
`94a6804`, with all hosted checks successful and review approval pending
(changes requested); the queued-maintenance review fix remains local.

A subsequent wzpc run confirmed the fullscreen-loop fix did not repair the
restricted pointer or race cropping. A temporary ETR-only preload records its
X11 ConfigureNotify and sampled MotionNotify events, glViewport/glOrtho calls,
and the viewport at glClear. The window receives 2560 × 1440, mouse events
reach 2559,1439, but ETR passes 3840 × 2160 to glOrtho and glViewport when the
race starts. This directly establishes stale internal rendering size despite
the smaller drawable. The trace does not alter event or rendering arguments.

Source inspection shows ETR 0.8.4 discards events while a state change is
pending, including the resize which would recreate its SFML window and update
Winsys.resolution. SFML suppresses subsequent same-size ConfigureNotify events.
A later reconfigure attempt happened after Jens had closed the traced game,
so it is not a recovery result. SFML grabs the fullscreen cursor; Xwayland uses
a pointer lock when that cursor is hidden. No compositor confinement adjustment
is justified by these observations.

Require ETR's expected emulated mode as confirmation of a handled resize,
using a measured profile property rather than requiring it from clients such
as L4D2 which never select a mode. Such profiles must not enter the effect's
presentation fallback. Missing confirmation uses the existing bounded
restore-and-retry path; rejection restores normal geometry if it still fails.
Strengthen the dropped-resize regression to check the mode was actually
established, and retain the no-emulation presentation/input regression.

The mode-confirmation fix is implemented as `X11RequiresEmulatedMode`, true
only for ETR's shipped profile. The strengthened dropped-resize test failed
before the implementation and now passes: logging confirms the missing mode,
one restore/retry, and acceptance with Xwayland presentation. The focused
no-emulation and fullscreen-entry cases pass as well (5 QtTest cases including
setup/cleanup); the application/profile test passes. File-size checks and
`git diff --check` pass. Native Release with warnings as errors built and was
installed, timestamp 2026-09-23T20:52:21Z. The installed effect and system
catalogue match their source/build counterparts byte-for-byte.

Plasma had stopped before the attempted unload (no `org.kde.KWin` bus owner),
so the candidate is installed but cannot yet be confirmed loaded. Launching
ETR with the trace again awaits the next login. The first trace is preserved
under build/pr21-etr-wzpc-render-trace.log; use a new file for the next run.
Physical pointer/race-image acceptance, full finishing checks, commit and push
are still outstanding. No extra pointer transform or confinement change was
made. The temporary preload is not installed and affects only explicitly
launched diagnostic ETR processes.

After an accidental reboot Jens logged in and started ETR normally. The live
build identity confirms 20:52:21Z. The journal at 22:55:40 records missing-mode
validation and one restore/retry; at 22:55:41 ETR replaces its window with a
confirmed 2560 × 1440 emulated mode. The committed surface now covers the
1280 × 720 logical frame on the 4K output, and FSR is active with Xwayland
presentation. Physical pointer and race-image confirmation has been requested;
these successful negotiation observations alone do not close that acceptance.

Jens confirmed pointer and race recovery after advancing past the first menu,
but reported that first menu enlarged/cropped after switching and its pointer
still limited. Captured the broken registration screen: the background fits,
while cached player/character controls extend off the right/bottom. ETR builds
those controls in CRegist::Enter; its resize handler recreates the window but
does not rebuild them. Enter advances to a newly laid-out menu. This is only
partial hardware acceptance, not a clean startup result.

On Jens's suggestion, investigate requesting the target size on the initial
fullscreen request, before the first rendered buffer and before menu layout.
Limit the experiment to clients whose profiles require emulated-mode
confirmation; generic clients retain the existing first-buffer negotiation.
The change is experimental until isolated and hardware tests establish that
the early resize is handled and does not race startup mode changes.

The first-fullscreen prototype passed six focused QtTest cases, including a
new case receiving no native intermediate configure. Actual ETR nevertheless
missed the first resize and required the same three-second recovery. A second
isolated run traced SFML WindowBase::pollEvent and confirmed delivery of the
2560 × 1440 resize before the retry; ETR did not establish that mode until the
retry. Its pending-state guard discards those events. The early-request change
and its exploratory test/header split were removed; the installed build was
not changed. The tested fullscreen replacement and mode-confirmation fixes
remain in the working tree.

Saved screenshots of the broken registration menu and the recovered main
menu after Jens pressed Enter. Both report 2560 × 1440 input and 4K output,
with Xwayland presentation. Cached controls, not only the image as a whole,
are misplaced; the current menu needs relayout in ETR. A repaint alone cannot
rebuild controls created by CRegist::Enter. An ETR-side fix would process resize
events even during pending state changes and notify the current screen to
rebuild layout while retaining selections. That is outside this plugin's
current implementation; full clean-start ETR acceptance remains open.

Jens requested comparison with the previously working implementation before
considering any ETR change. No ETR source was changed. On 2026-09-24 remote
master was verified as `94d93e0`; its archived sources under build match every
tracked file from that commit. A native Release build with warnings as errors
completed. Its effect binary was installed temporarily after saving the
previous installed candidate under build/pr21-master-live-backup. KWin's
runtime identity still reports the candidate dated 2026-09-23T20:52:21Z after
unload/reload, so master is on disk but is not yet verified running. A fresh
login is requested before the hardware comparison; restore the saved candidate
afterwards. No personal game or upscaler settings were changed for this swap.

The isolated Trixie comparison uses the same ETR fullscreen 1024 × 768 startup
configuration, a 2560 × 1440 request, and delayed Enter input. Master repeatedly
replaces windows, exhausts the replacement limit and returns to 3840 × 2160.
Archived `96e036c` (PR #14) and `db0009a` (immediately before PR #20) both finish
with a 2560 × 1440 buffer presented across 3840 × 2160. The latter uses the
effect's presentation fallback, which does not establish that ETR handled its
resize. The older configuration schema uses Method and Preset=3 for this
target, whereas master uses MethodX11FullScreen and Resolution=2. An initial
PR #14 probe incorrectly used Preset=2 and requested an unavailable
2954 × 1662 mode; that run is excluded from the comparison.

These are private virtual QPainter sessions, not wzpc's physical 300% desktop.
The captured traces establish configure and SFML resize events, but contain
no GL viewport records in these runs, so they do not establish correct game
layout or pointer behavior. Source comparison locates the fullscreen-entry
classification change in PR #20 (`94d93e0`): keyFor rejects the still-windowed
replacement before KWin processes its fullscreen request. The existing local
fullscreen-entry fix addresses this path. This identifies a regression path
already present on master, not the complete cause of the remaining first-menu
cropping. Physical master comparison and clean-start acceptance remain open.

The development reload shortcut subsequently loaded the verified master
binary without ending the session; runtime build time is 04:35:20Z. An initial
ETR launch occurred with the display off, a locked session and only a 1080p
mode, and exited without a testable window. Exclude it. After Jens restored the
display, KScreen reports 3840 × 2160 at 120 Hz and 300% scale, unlocked. Relaunched
ETR with the same configuration and temporary trace. Master reports a
2560 × 1440 buffer, effect presentation and FSR; the game trace records
glOrtho/glViewport at 3840 × 2160. The screenshot catches a cropped race.
This reproduces the rendering-size mismatch on master itself, whereas the
isolated run exhausted replacement attempts. Preserve both outcomes rather
than treating startup ordering as deterministic.

Build the archived PR #14 revision natively for the next comparison, before
the effect-presentation fallback and settings rewrite. It builds in Release
with warnings as errors against wzpc's KWin. Its older catalogue schema needs
Method/Preset defaults, with the same 2560 × 1440 target. Preserve current
catalogue/preferences and wait for ETR to close before switching; physical
PR #14 acceptance is not yet observed.

Jens confirmed master has correct-looking menus from startup but restricted
pointer movement and race cropping, and noted these may have been missed in
earlier acceptance. He requested syscall/X11 tracing and a solution entirely
inside the effect, with normal launching and no game-specific preparation.

Downloaded the matching Xwayland 24.1.6 sources, SFML 2.6.2 display-query code,
and Debian's exact ETR 0.8.4-1 packaging (no Debian source patches). The running
KWin reports 6.3.6; use this measured version for this comparison rather than
the 6.6 observations from earlier sessions. A scoped native startup run using
strace and an unpacked xtrace records ETR's initial RandR GetScreenInfo reply
as 3840 × 2160 before its main CreateWindow, SFML's SetCrtcConfig and confined
GrabPointer, then native/smaller ConfigureNotify and replacement windows.
The session had locked during setup; this run establishes protocol order, not
visual acceptance or uninstrumented timing. The trace group was stopped after
capture and its private authorization file removed.

Xwayland's xwl_randr_crtc_set selects GetCurrentClient(), and emulated modes
live in each connection's client-private storage. Changing the effect's own
RandR mode cannot preconfigure another connection. SFML advertises `WM_DELETE_WINDOW`
and `_NET_WM_PING`, but no `_NET_WM_SYNC_REQUEST` acknowledgement. A ping is answered
inside SFML's event processing, not after ETR consumes the resize. Inspect the
game's first event-loop boundary with matching debug symbols next; do not
replace protocol synchronization with an assumed startup delay.

Matching Debian debug symbols permit inspection of the installed, unchanged
game. Under the debugger, master repeatedly handles native/target resizes in
its first PollEvent and reaches registration at native size after exhausting
replacement attempts. A generic prototype starts negotiation on every eligible
first fullscreen request, not only replacements or profiles with an already
selected emulated mode. Its native build (05:25:53Z) reports 2560 × 1440 accepted
in the first PollEvent and registration built at that size. Three normal-speed
wzpc startups, inspected only after five seconds by attaching to the existing
process, also report rendering 2560 × 1440 and cached registration framewidth
525 matching the current scale. These runs have no startup debugger or preload.
The session is locked; visual pointer/race acceptance is requested, not passed.

The prototype passes all 16 original X11 integration cases in Trixie. Added a
data row exercising the first fullscreen request from a different initial mode:
before the change it receives a transient 3840 × 2160 configure and fails; all
other 16 cases pass. After the generic change all 17 cases pass. Move the test
fixture declaration into its header to keep the implementation under the file
size limit. The generic earlier-request change is now in the working tree;
finishing checks and hardware acceptance remain outstanding.

An isolated software-rendered comparison catches a remaining race: of three
normal-speed starts inspected afterwards, one has rendering 2560 × 1440 but
registration framewidth 280, where 525 is expected; the other two agree. That
run required the three-second restore/retry. Thus the prototype improves wzpc
startup but does not yet establish reliable first-menu layout. A temporary
read-only SFML pollEvent trace uses offsets from the exact Debian executable's
debug symbols to record pending state and rendering size without breakpoints.
It is diagnostic only, never part of the plugin or a proposed launch setup.

The read-only event trace catches the remaining failure directly: the first
PollEvent returns without a resize, then the splash requests the registration
state. The next PollEvent delivers both 1024 × 768 and 2560 × 1440 with the
pending-state flag set, so ETR discards them and builds registration at the old
scale (framewidth 280). The retry changes rendering to 2560 × 1440 but leaves
that cached layout unchanged. The other two starts receive the target before
the pending state and build framewidth 525 correctly.

An isolated prototype under build holds an eligible initial MapRequest for at
most 100 ms, accepting an immediately following fullscreen request before
letting the client complete its visibility wait. Mapping and the target
configure occur inside KWin's scoped X server grab; there is no asynchronous
wait while grabbed. This changes protocol ordering without a launcher, game
configuration or ETR patch. Three initial prototype starts and three starts
with profile matching and queued EWMH message replay all report rendering
2560 × 1440 and registration framewidth 525, without retries. These runs still
use read-only tracing; uninstrumented and hardware checks remain outstanding.
The guarded mapping transaction measured 11–93 ms in the software session;
its effect on other X11 clients and failure/cleanup behavior need review before
installation. The prototype is not in the main source tree or installed.

The first prototype regression run was invalidated by rebuilding/replacing its
executable while the process-identity case was running: 15 cases passed, the
executable-path match failed. Repeat serially. Moving the new test fixture into
a newly added header also needs CMake's source discovery refreshed; an initial
incremental link failed for missing MOC output, corrected by explicitly listing
the header in the prototype. A startup-specific test now checks geometry via a
client round trip immediately after MapNotify, before its application event
loop, on each of two outputs. Results are pending.

The scoped mapping candidate subsequently passed all 19 X11 cases, including
immediate post-mapping geometry on both outputs. Twelve normal ETR launches
across three fresh private compositors, with no startup debugger or preload,
all report rendering 2560 × 1440 and registration framewidth 525. Inspection
attaches only after five seconds. No restore/retry occurred in those runs.

The candidate is now in the working tree as x11resolution_startup.cpp, with
eligibility resolved from the same application matching/settings policy. Queued
EWMH requests are replayed in order; ordinary mapping, timeout, reconfiguration
and unload do not grab the X server. Only eligible early fullscreen transactions
do. Pending mappings contribute to the unsettled status. Added tests cover a
window that never requests fullscreen, effect unload, disabling the effect and
an unrelated window. All 23 X11 cases pass in Trixie (63.15 s); selected-file
pre-commit checks pass after formatting. The native Release build with warnings
as errors completed, and the candidate was installed and reloaded without
restarting KWin. Hardware acceptance and the full finishing matrix remain open.
The previous installed early-fullscreen build is backed up under
build/etr-startup-trace/before-map-upscale.so; earlier master/candidate backups
remain intact. No game configuration or personal upscaler settings were edited.

Follow-up compatibility checks exposed the newer workspace header's use of
std::expected, unavailable with the Neon image's Clang/libstdc++ pairing. Replay
now uses Application::dispatchEvent, with a scoped flag preventing this filter
from holding its own replay a second time. Store complete generic XCB events,
including their sequence field, for the dispatcher and other filters. The effect
target builds with GCC and Clang on both maintained images. All 23 focused X11
cases pass again (63.45 s including session startup; QtTest reports 58.209 s),
and focused Clang static analysis of startup control and diagnostics passes.
This is not the complete finishing suite or a new hardware acceptance result.

A private ETR run using the current dispatcher source records an actual OpenGL
viewport of 2560 × 1440 at buffer swap, alongside the same internal rendering
size, throughout registration, game-type selection, race selection, intro and
racing. Registration framewidth is 525. The diagnostic uses the exact Debian
binary's debug-symbol offsets and observes calls without modifying the game.
A follow-up absolute-pointer trial reaches the race with the same viewport but
only delivers its first mouse event: ETR's hidden cursor engages a pointer lock,
so absolute test input cannot establish reach at the four corners. That input
result is inconclusive. A separate diagnostic test driver under build is being
used to send relative mouse motion through KWin's input device interface.

The native candidate loaded for Jens remains build 2026-09-24T05:58:31Z under
upscale_reload_f534d2a864564b32833b971d72385cf6. Its installed hash matches the
native build. The desktop still reports a locked session, no running ETR, and
the usual 3840 × 2160 output at 120 Hz and 300% scale. Human menu, pointer and
race acceptance remain requested and unverified; no test is credited to Jens
until he performs it. No additional native reload was performed during this
follow-up review.

The relative-motion diagnostic reaches the near-right and near-bottom bounds
under the game's pointer lock. A compositor delta of 960 × 540 produces an ETR
motion from (15,15) to (655,375), exactly the 2/3 ratio for 2560 × 1440 presented
across 3840 × 2160. Further motion reaches (2555,1435), then (15,1435), then returns
to (15,15). The run continues into racing with a 2560 × 1440 viewport. This
supports correct input scaling and viewport size in the private session; it
still does not establish visual acceptance on wzpc's real 300% desktop.

A further isolated run starts ETR with its default automatic resolution
(res_type=0; the previous comparisons used 1024 × 768). It likewise builds
registration at 2560 × 1440 with framewidth 525, reaches the same pointer bounds
with the 2/3 motion ratio, and enters racing with a 2560 × 1440 viewport. These
are disposable test settings; no personal game settings changed. The current
reviewed source is being built natively for the pending human test so acceptance
can cover the dispatcher and logging compatibility changes as well.

Before Jens began testing, the desktop was rechecked as locked with ETR closed.
The reviewed native candidate was installed and reloaded, and its installed
file hash matches the native build. Runtime identity: build: upscale 0.2.0+git20260923.94a6804fe2-dirty (branch resolution/auto-and-wine-desktop), built 2026-09-24T06:24:38Z, Qt 6.8.2
Loaded instance: upscale_reload_02417880d35d47c9b4aead902efd7cab.
The previous 05:58:31Z candidate is preserved as
build/etr-startup-trace/before-compat-upscale.so. No game or personal upscaler
configuration changed. This is the candidate now ready for human acceptance.

Jens tested the installed 06:24:38Z candidate after logging in and reports ETR
works perfectly. The observed run used Auto as its effective method, Quality
resolution, a 2560 × 1440 buffer and 3840 × 2160 destination. This records his
menu, pointer and race acceptance for that candidate; it does not establish
every combination of settings on Auto.

He subsequently reports SuperTuxKart clicks at the bottom and right reaching
underlying windows instead of the game. The X11 STK log records a 2560 × 1440
buffer, 1280 × 720 logical presentation and an input region of only 854 × 480.
The request was accepted as presented by Xwayland. The existing input filter
claims only effect-presented windows, making that exclusion a candidate cause;
it is not yet a reproduced or repaired defect. Preserve the accepted ETR
startup behavior and examine the purpose of earlier reversed changes before
altering this path. Jens requests committing and pushing this candidate before
further input changes. STK acceptance and the overall PR remain open.

The follow-up requested by Jens should detect a concrete need for extra
handling and gate it on that evidence, keeping Auto generic wherever possible.
Input targeting and coordinate scaling must be judged separately: Xwayland may
already scale motion correctly while the compositor hit region remains small.
The earlier click-delivery and lock support is still present; its current
eligibility excludes Xwayland-presented windows. This is an investigation
constraint, not a claim that the STK correction has been implemented.

Before the requested checkpoint, full Trixie GCC and Clang builds with warnings
as errors each passed all 26 CTest suites. Full Neon GCC and Clang builds also
passed. Both pre-commit stages passed after correcting the reload launcher's
embedded SPDX line for the license scanner. Full production-source static
analysis found three issues: display eligibility can be static, added Wayland
logging pushed request() past the statement limit, and Qt ownership of the
pending helper call was not recognized. The display query is now static,
answer checking is a separate function, and the watcher sets its QObject parent
explicitly. Targeted static-analysis reruns clear all three findings. Plugin
metadata validation passes. Both Trixie compilers rebuild the corrections, and
the affected Wayland integration and two display suites pass again (3/3).
These maintenance corrections do not change the accepted X11 startup path.

Both Neon compilers also rebuild the final maintenance corrections successfully.

The accepted checkpoint is f59f04a, pushed to PR #21. The next investigation
adds a generic emulated-mode client above another X11 window and checks motion
and click delivery outside the smaller drawable on both outputs. A correction
must retain Xwayland's coordinate mapping, respect intentional input shapes
and windows above the game, and release its intervention with the request.
The initial test is run against the unchanged checkpoint input implementation.

The new generic client reproduces the missing lower-right motion on both
virtual outputs before the correction. It selects an emulated mode and sets
an explicit rectangular X11 input shape. Source inspection finds that Xwayland
24.1.6 forwards the shape without its viewport scale, although it scales
absolute and relative motion. Its initial pointer-enter path also lacks that
scale; a real subsequent motion is needed before judging coordinates.

The candidate extends existing focus/click handling only when the committed
surface fills the frame, its buffer matches the request, and its input region
is precisely the full smaller drawable rectangle. Xwayland keeps a unit
compositor transform, so its own coordinate scaling is not duplicated. A
motion suppressed by KWin immediately after pointer entry is forwarded with
the real surface position; engaged pointer locks are excluded. Withdrawing
coverage restores the surface KWin actually focuses, rather than leaving the
seat unfocused over that underlying window. Tests pass on both outputs for
correct motion, click ownership, and withdrawal after an intentional inset
input shape. Existing startup/lock regressions and native STK/ETR acceptance
are pending for this correction. The accepted startup checkpoint remains
f59f04a on the PR.

The input correction passes focused static analysis, both Trixie effect builds,
and both Neon effect builds with warnings as errors. The X11 regression sessions
pass 25 startup/input cases and 10 prepared-window cases, including mouse lock
and focus behavior (72.12 s total). The first static-analysis attempt overlapped
a comment edit and read a partial header; an unchanged-source rerun passes.
This is focused validation for a hardware trial, not the full finishing matrix
for the uncommitted input correction. No ETR or STK process is running; the
wzpc desktop currently reports locked. Native build/install is next.

The native trial is installed and loaded as build 2026-09-24T08:49:09Z under
upscale_reload_1c778ac64e9f408380f18dc79075c5c3. Its installed hash matches the
native build; the accepted ETR binary is preserved as
build/etr-startup-trace/before-input-upscale.so. No game settings changed. Jens
has been asked to return to the unlocked desktop for the STK edge-click trial.
Later review cleanup of export and pointer logging is not in this runtime yet.

Jens tested this native candidate at the unlocked desktop. STK's bottom-right
Quit button now works, confirming click delivery in the formerly excluded area.
The subsequent ETR run also passes: menus and pointer are correct immediately,
and the race view is complete. These are X11 hardware checks of the generic
input-region gate; STK Wayland and the remaining game matrix still need their
final-candidate checks.

Both full Trixie compiler runs pass all 26 CTest suites after the export and
logging corrections. Both pre-commit stages and targeted static analysis pass.
CI on f59f04a reports a static eligibility query still called through the display
instance; the call now names UpscaleDisplay directly. Final rebuilds include
that correction and declare the Shape extension used by the X11 test client
as a test-only build dependency.

The refreshed maintained images build the final source with GCC and Clang on
both Trixie and Neon. Both pre-commit stages pass after removing a duplicate
test-driver source entry and completing the dependency's distribution mappings.
Seven affected Trixie suites pass again, including both X11 sessions, application
storage and display checks. Static analysis of the corrected display caller and
plugin metadata validation pass. This is the checkpoint Jens requests before
testing L4D2 and Wreckfest; those hardware results are still pending.

Jens subsequently reports L4D2 works flawlessly. Its native Linux X11 run uses
X11Resize and Quality, supplies 2560 × 1440 and is accepted with effect
presentation. The physical output remains 3840 × 2160 at 120 Hz and 300% scale.
Jens then reports L4D2's pointer clicks the wrong menu items. Input acceptance is withdrawn pending a coordinate trace; the later GL trace
below also withdraws the assumption that its smaller window proves smaller
internal rendering.
He asks to finish the Wine guard first and investigate L4D2 afterwards.
The ETR objective is demonstrated by the earlier source/tracing comparison,
twelve normal isolated starts, the wzpc startup/menu/pointer/race acceptance,
and the successful ETR rerun after STK's generic input correction. This does
not close the broader resolution-control slice or PR acceptance. Wreckfest's
request to avoid resizing before preparation belongs to the
[Wine preparation slice](slice-proton-smaller-screen.md#leave-unprepared-wine-runs-alone-2026-09-24).

### L4D2 menu-coordinate trace after the Wine checkpoint, 2026-09-24

The Wine guard is committed and pushed as cd0b993, with the matching effect
and helper installed. The next supported result is an explanation backed by
coordinate samples before changing generic input handling. Full acceptance
requires correct L4D2 menu clicks and mouse look on wzpc, plus repeat ETR/STK
acceptance for any shared-input correction. No game configuration edits or
permanent launcher changes are part of this investigation.

The installed native i386 game uses SDL_PollEvent in launcher.so and
SDL_GetMouseState in vguimatsurface.so. Reading the menu library's relocation
table and disassembly shows a conversion from SDL window coordinates to the
render viewport. A temporary GDB sampler under build/l4d2-input-trace validates
the two SDL relocation offsets before sampling mouse position, SDL window size,
viewport and converted position, then detaches. This has not run against a live
game yet: the session is locked, L4D2 has exited, and unlock has been requested.

The preceding compositor journal confirms 2560 × 1440 supplied to an effect-
presented 3840 × 2160 output, with pointer scale 2/3. SDL 2.32.4 source updates
its cached dimensions on ConfigureNotify and returns those dimensions from
SDL_GetWindowSize; the library actually loaded by this game must still be
identified. The menu conversion is a candidate explanation, not a demonstrated
double transform. Compare the live surface/emulated-mode state and coordinates
before choosing between a missing resize acknowledgement and an input mapping
correction.

On the next unlocked run (PID 347049), Jens reports the highlighted menu item
is above the visible pointer. The active-window screenshot shows Add-ons
highlighted with the cursor near the screen bottom. X geometry is 2560 × 1440,
with no _XWAYLAND_RANDR_EMU_MONITOR_RECTS property. KWin's cursor is (312, 707)
in logical coordinates on the 300% output; SDL receives (624, 1413), matching
the effect's 2/3 mapping after Xwayland's desktop scale. The menu polling path
reports a 2560 × 1440 SDL window and 3840 × 2160 viewport, converting that
position to (936, 2119). The launcher separately multiplies SDL motion/button
coordinates by stored factors of (1, 1). Its fullscreen setup computes these
factors from engine dimensions divided by SDL_GetDesktopDisplayMode. The game
loads its own bin/libSDL2-2.0.so.0, not the host SDL inspected earlier.

The decisive GL trace resolves the real entry points through SDL at a swap,
after tracing libGL's unused export stubs produced no samples. Across nine
complete sampled frames, glViewport is 3840 × 2160 and glBlitFramebuffer copies
(0,0)-(3840,2160) to (0,1440)-(2560,0). Thus this menu run still renders at 4K
and downscales into the smaller X11 drawable before our effect enlarges it
again. A changed compositor buffer alone did not establish the intended
rendering reduction. This is neither original smaller rendering nor accepted
input, and it must not be presented as a successful L4D2 result.

The successful debugger samples detached. However, the initial GL probe was
terminated on timeout, and the game later exited with a trace/breakpoint trap
at 16:09:21 local time. A breakpoint left by that interrupted probe is the
likely cause; debugger timeout termination is unsafe here. No game
configuration or production input code was changed. The next useful experiment
must establish control of the engine's internal render size and its matching
input coordinates, not tune
a compositor mouse multiplier to hide the mismatch. Standard resize handling
is insufficient in the observed run; whether an effect-only generic stimulus
can make this engine reinitialize remains unproven. ETR/STK acceptance does
not prove that other clients honor such resizes.

### L4D2 startup resolution sources, 2026-09-24

A fresh diagnostic launch uses the installed Scout-on-Soldier runtime and the
game's normal `-game left4dead2 -steam` arguments. Its supplied `hl2.sh`
`GAME_DEBUGGER` hook starts strace, filtered to reads of `cfg/video.txt`, plus
a temporary i386 SDL/GL logging library compiled in the Trixie container.
The wrapper forwards calls and return values unchanged. There are no debugger
breakpoints, game configuration edits or persistent Steam launch-option edits.
This is an instrumented launch, so elapsed times are not performance results.

The trace and compositor journal agree on this sequence, in local time:

| Time | Observation |
| --- | --- |
| 16:18:46.154 | The launcher creates a hidden 640 × 480 SDL window. |
| 16:18:48.459 | strace records reading `video.txt`, including `setting.defaultres=3840` and `setting.defaultresheight=2160`; the file is read again at .484. |
| 16:18:48.487 | `SDL_GetDesktopDisplayMode` returns 3840 × 2160 at 120 Hz; the launcher passes that mode to `SDL_SetWindowDisplayMode`. |
| 16:18:48.500 | The launcher requests a 3840 × 2160 window and sets a matching GL viewport. |
| 16:18:48.501 | The effect first holds the window's mapping. |
| 16:18:48.612 | The effect issues its first 2560 × 1440 request. |
| 16:18:49.810 | Following several fullscreen transitions, SDL still reports a 3840 × 2160 current display mode. |
| 16:18:49.895 | SDL reports a 2560 × 1440 window; GL still blits from a 3840 × 2160 source to the smaller destination. |

Thus both saved settings and SDL supply 4K, and the launcher sets a 4K viewport
before the effect receives the first MapRequest. This does not establish which
of the two inputs controls the engine's choice: both contain the same value,
and the diagnostic does not intercept SDL's earlier X11 display enumeration.
The bundled SDL identifies its revision as `hg-14525:e52d96ea04fc`.

The current X11 path resizes windows; its Wayland output-mode override
explicitly excludes the shared Xwayland connection. Moving the existing
mapping intervention slightly earlier therefore cannot, by itself, change
these already-consumed inputs. A generic way to make the engine renegotiate
its internal render size remains unproven. Do not compensate for this solely
by changing the compositor's pointer multiplier or report a smaller drawable
as proof of reduced internal rendering.

Diagnostics remain under ignored `build/l4d2-input-trace`: `startup.strace`,
`startup-sdl.log` and `startup-compositor.log`. The live startup result
reproduces the earlier mismatch without debugger breakpoints. No new effect
binary or production input change was installed for this investigation.

### Consistent per-client X11 display investigation, 2026-09-24

Jens requests establishing an effect-only mechanism rather than accepting the
current L4D2 limitation. Preserve normal launching, other applications' display
information, and game configuration. Investigate existing Xwayland/KWin
interfaces and targeted display-change events. Separately test whether
substituting smaller SDL display-query answers at startup is sufficient for
this engine; any such temporary instrumentation is diagnostic only, not an
implementation that satisfies normal launching.

The supported investigation gate is a reproducible explanation of the control
boundary and an experimentally checked candidate. Full acceptance remains a
normal L4D2 launch with reduced internal rendering and correct pointer input,
plus ETR/STK regression acceptance and unrelated-client isolation. Do not ship
an injected library, private launcher or patched server as satisfying the
existing effect-only requirement.

The first controlled startup experiment (PID 359791, 17:17 local time) succeeds
in selecting smaller rendering. A temporary i386 preload substitutes
2560 × 1440 for SDL desktop/current modes and display bounds, and caps larger
mode-enumeration entries. It does not change window-size requests or GL calls.
The game starts with the original 3840 × 2160 saved resolution. The engine
queries display bounds before its first mode setup, then asks for a
2560 × 1440 window and creates a matching GL viewport. The final blit is
2560 × 1440 to 2560 × 1440, without the previous 4K intermediate copy.
The journal records client-owned Xwayland presentation and an accepted buffer
at that size. An independent `xrandr --current` still reports 3840 × 2160.
This proves that the display information can influence this engine, not that
the effect can supply the information through the existing X11 interface.
Pointer acceptance has been requested from Jens and is pending.

The game itself rewrites only the two saved resolution values to 2560 × 1440
during this startup. The original file is backed up under build, and those
values must be restored after this diagnostic exits. Do not describe the
configuration as unchanged while that restoration is pending.

Interface audit against KWin 6.3.6 and Xwayland 24.1.6: the RandR and VidMode
mode setters both use `GetCurrentClient()`; the compositor's own X connection
cannot select a different client's mode. The Xwayland-shell v1 protocol has
surface association and destruction requests but no display-policy events.
KWin's Xwayland launcher controls the server and its listening descriptors,
not individual clients' replies. X11 connection setup already contains root
screen dimensions before `ClientStateRunning` callbacks run. Fully consistent
startup virtualization therefore needs a control point earlier than window
mapping, including connection setup and subsequent display queries.

The game's bundled revision string matches SDL 2.0.14. Its upstream X11 event
handler has no RandR display-refresh handling; initial desktop/current modes
are built from RandR enumeration in `SDL_x11modes.c`. Synthetic screen events
are not a demonstrated means of replacing those cached values. No such event
experiment was run and no production hook was added.

A concrete next candidate is a trusted per-client display-policy interface in
Xwayland, with policy supplied by the effect before the client's first screen
information is sent. It must cover core geometry, RandR, Xinerama/VidMode as
applicable, matching window/input presentation, and multiple connections from
the same application while leaving other clients unchanged. This is a server
extension, outside the currently authorized effect-only implementation scope.
Jens has been asked whether to permit a companion Xwayland prototype. No
server patch or desktop-server replacement has been made.

Jens approved the companion Xwayland prototype. Work remains in ignored build
output, with no branch creation or desktop Xwayland replacement. The first
checkpoint uses a private controller descriptor: after authentication, hold a
client before connection setup, report its server-resolved PID to the controller,
and resume with a per-client size or native fallback. A bounded timeout and
controller disconnect must resume pending clients. Test selected and unrelated
clients concurrently in a private compositor; use the game's unmodified SDL
for a later rendering test. This is permission to prototype the server support,
not evidence that the existing package or stock Xwayland already supports it.

Jens subsequently withdrew permission for modified Xwayland after clarifying
that this meant a rebuilt server, not a loadable add-on. The server prototype
was stopped before patch integration, compilation or installation. Stock KWin
and stock Xwayland remain requirements. The current work compares existing
launch notifications, process observation and execution gates; no new launch
hook has been installed. Earlier approval above is historical, not current
authorization. The SDL diagnostic's saved-resolution restoration remains
pending while its game process is running.

### Launch-notification timing experiment, 2026-09-24

Jens authorized measuring existing launch hooks, including direct consumption
inside an effect. Compare KDE application launching with Steam's own launch
path, observing startup notifications, process appearance, X11 connection
setup and display requests. A temporary passive effect connects to KWin's
startup signals and KStartupInfo; a separate XRecord observer resolves client
PIDs through XRes. A temporary Linux process sampler records names and
executable paths, not arguments or environment. These diagnostics live under
ignored build output and are not a production implementation. No launch gate,
modified server or game-specific preparation is authorized by this experiment.

The experiment closes against an observed timing and coverage comparison;
normal-launch reduced rendering and pointer acceptance remain outstanding.
The previous SDL override run exited after its locale-warning dialog was
acknowledged. Its saved resolution was restored, with the complete resulting
video.txt matching the original backup exactly. The passive diagnostic effect
loaded alongside the existing upscaler; its temporary plugin discovery file
was immediately removed. An xrandr probe verified XRecord connection and
RandR request/reply capture before game samples began. The installed ETR
application entry explicitly has StartupNotify=false, which must be retained
when describing the normal KDE-launch result.

The first control uncovered an API limitation: KF6 6.13 KStartupInfo returns
without connecting its listener when the containing application is not using
Qt's X11 platform. Constructing it inside Wayland KWin therefore does not
observe legacy X11 startup messages. The experiment added a separate Qt/X11
listener; production integration would need a helper or direct XCB handling.
KWin's own EffectsHandler startup signals remain connected in the diagnostic
effect. Do not describe KStartupInfo alone as a working in-process listener
for this Wayland session.

KDE launches through kioclient with the installed ETR desktop entry produced
no startup notice. A temporary copy with StartupNotify=true, launched through
kioclient's X11 platform, validated the legacy notification observer: startup
notice at 1790272090.426, PID update at .431, X11 connection setup observed at
.455307, and first RandR GetScreenInfo request at .499105. This is about 29 ms
of notice before connection setup in that one control, not a launch barrier.
The temporary entry was not installed as a user application or game setting.
A repeat using the unchanged installed entry, with both listeners active,
again produced no startup notice and recorded a 3840 × 2160 setup screen.
Across five ETR samples the nominal 10 ms process sampler first observed the
game 1.5–4.0 ms after its X11 setup reply, already too late for that reply.
All times above are observer receipt times, not an assertion of zero tracing
overhead. Early failed kstart service-resolution attempts are excluded.

The desktop locked before the Steam Play-button sample. Jens was asked to
unlock it; the sample is pending. The passive observers remain running for
that continuation. No ETR or L4D2 sample is left running at this checkpoint.

### Stock Xwayland shared-display advertisement experiment, 2026-09-24

Jens stopped the Steam-launch-path investigation because games can be launched
by other means, and requested the independent display-mechanism experiment.
The launch observers have been stopped and the temporary launch effect
unloaded. Test whether stock KWin can advertise 2560 × 1440 to stock Xwayland
while its physical output remains 3840 × 2160, including fresh and existing
X11 connections and the corresponding native Wayland output view. The live
output currently runs at 4K/120 Hz and scale 3. First inspect KWin's existing
Xwayland scale API, then use a temporary diagnostic effect with automatic
restoration. All experimental sources and artifacts remain under build.

This test intentionally examines shared Xwayland display state. It does not
establish per-game isolation, game rendering correctness, input acceptance or
a production implementation. Preserve physical display settings and restore
any temporary shared advertisement before handing back the desktop.

The live shared-advertisement test succeeded on stock KWin 6.3.6 and Xwayland
24.1.6. The temporary effect called only the existing Xwayland
ClientConnection::setScaleOverride API, changing its value from 3 to 2 and
back. It did not call Application::setXwaylandScale, which would also write
settings and run font/style reinitialization. The diagnostic implements a
30-second restoration timer and restores on unload; this run explicitly
restored after about four seconds, so timer expiry was not tested.

| Observation | Baseline | During override | After restoration |
| --- | --- | --- | --- |
| Physical KScreen output | 3840 × 2160 at 120 Hz, scale 3 | Unchanged | Unchanged |
| Independent native Wayland output view | 4K mode, 1280 × 720 logical | Byte-identical report | Physical state checked unchanged |
| Fresh X11 setup and root geometry | 3840 × 2160 | 2560 × 1440 | 3840 × 2160 |
| Fresh RandR CRTC/current screen, Xinerama, VidMode | 3840 × 2160 | 2560 × 1440 | 3840 × 2160 |
| Largest advertised X11 mode | 3840 × 2160 | 2560 × 1440 | 3840 × 2160 |
| Existing X11 probe handling screen events | 3840 × 2160 | 2560 × 1440 | 3840 × 2160 |
| Fresh bundled SDL desktop/current modes and bounds | 3840 × 2160 | 2560 × 1440 | 3840 × 2160 |
| SDL initialized before the change, pumping events | 3840 × 2160 | Still 3840 × 2160 | Still 3840 × 2160 |

The SDL probe directly loads the game's unmodified i386 library, revision
hg-14525:e52d96ea04fc. It creates no game window, injects no replacement query
answers and changes no game files. Its 14-second existing-client run covered
both transitions. Native Wayland advertisements and KScreen output snapshots
were compared byte-for-byte. The diagnostic was unloaded and independent fresh
queries verified restoration. Evidence and temporary binaries are under
build/xwayland-advertisement-trace. The diagnostic effect and X11 probe were
compiled in the maintained Trixie container; the i386 SDL probe used the
existing Trixie multilib diagnostic image. This was a focused experiment,
not a production build or human game/input acceptance.

The mechanism can change stock Xwayland's display information consistently
for fresh clients without a launcher hook. It changes that information for
unrelated X11 clients too. Existing SDL caches, per-game isolation, surface
presentation and pointer mapping remain separate unresolved requirements;
changing only the connection scale is not a validated complete game-scaling
implementation. No Steam Play-button sample is required by the latest scope.

### Local X11 forwarding proxy prototype, 2026-09-24

Jens authorized a bounded proxy prototype after discussing installation and
settings integration. Keep the forwarding core independent of resolution
policy: opaque traffic and descriptor forwarding by default, with only the
necessary X11 framing and display messages interpreted for selected clients.
Use a separate diagnostic socket and temporary authentication copy, never
replace the desktop listener or distribution Xwayland. First verify unchanged
hardware acceleration through the proxy, then give a selected SDL client a
smaller display view while another client on the same proxy retains 4K.

This checkpoint closes against transport/acceleration and per-client display
query evidence. Full acceptance still requires game rendering/input, robust
application identity across Wine and containers, session integration, recovery,
packaging and regression tests. No claim of Wine/Flatpak/Snap/Docker support is
made by a successful native diagnostic. The prototype and its test artifacts
remain under build; no production source, installed session settings or game
configuration is changed by this checkpoint.

The bounded native prototype passed its initial transport and display-query
checks on wzpc. It listens on a separate Linux abstract X11 socket (:91),
forwards to the existing stock Xwayland (:1), and uses a temporary private
copy of the current X authentication record. The normal desktop DISPLAY and
Xwayland listener remain unchanged. Diagnostic selection uses the kernel peer
PID and executable basename for named test binaries; this is not a production
identity implementation for Wine, sandboxes or non-Linux systems.

The forwarding module knows only Unix stream transport and SCM_RIGHTS. For
unselected connections it forwards bytes without X11 parsing. Selected
connections add X11 framing, including setup, byte order, BIG-REQUESTS and
variable-length generic events, and interpret extension discovery plus the
required display replies. Real RandR mode IDs and timing records are retained;
mode lists are filtered to the requested limit. No requests are injected, so
sequence numbers do not need translation. Unknown messages pass unchanged.
This is a one-output static display-query prototype, not complete virtualization
of mode changes, hotplug, window geometry, work-area properties or input.
VidMode current timing currently requires prior RandR enumeration.

Observed checks:

- Direct and opaque-proxy glxinfo report direct rendering, acceleration and
  the same AMD Radeon hardware renderer. The proxy forwarded all ten file
  descriptors observed in its glxinfo connection.
- glmark2 build/VBO and texture validations pass directly, through opaque
  forwarding, and with the selected-client policy enabled. These validations
  force 800 × 600 and are not evidence of fullscreen-size selection.
- A separate one-second off-screen fullscreen glmark2 run automatically
  chooses 3840 × 2160 directly and 2560 × 1440 through the selected policy.
  Both use the AMD renderer. These short runs are not a performance benchmark
  or evidence about a game's internal render targets.
- The selected X11 probe sees 2560 × 1440 in connection setup, root geometry,
  current RandR screen and CRTC, Xinerama and VidMode. Its largest enumerated
  mode is 2560 × 1440. The original probe on the same proxy sees 4K.
- A direct load of L4D2's unmodified bundled SDL reports 2560 × 1440 for
  desktop/current modes and bounds, with 33 modes capped at that size. Its
  connection forwards seven received descriptors successfully.
- Concurrent four-second selected SDL and unselected X11 samples retain
  1440p and 4K respectively while the policy-enabled GPU validation also runs.
- Container tests exercise one MiB in each direction with deliberately small
  send buffers, descriptor delivery/content and close-on-exec state, half-close
  behavior, queued-descriptor cleanup, little/big-endian fragmented setup,
  ordinary and extended requests, and variable-length generic events.

Artifacts are under build/x11-proxy-prototype. The transport/policy prototype
is Python for this feasibility checkpoint, not a production dependency or
installed helper. Actual L4D2 and Wreckfest rendering and mouse acceptance,
Vulkan/presentation synchronization, proxy overhead, session-start integration,
settings, packaging and container compatibility remain untested. The result
establishes selective startup display information with accelerated native
OpenGL forwarding, not a finished replacement for existing resolution control.

All four focused transport/framing tests passed in the Trixie container,
including a malformed selected-client request being confined to its own
connection. The diagnostic proxy was then stopped, its temporary authentication
copy deleted, and an independent connection to the normal desktop verified
3840 × 2160 across the queried X11 interfaces. No proxy or diagnostic effect
remains installed or active in the session.

### Stock Plasma session integration audit, 2026-09-24

Production proxy and launcher code must be C++23. The Python transport above
remains a diagnostic. Jens asks whether KDE mechanisms can provide portable
session installation before proceeding with production integration.

Source inspection finds a candidate, not a tested installation:

- Plasma 6.3.6 startplasma-wayland runs environment scripts before starting
  the session. Its common startup code reads plasma-workspace/env/*.sh from
  QStandardPaths configuration locations, synchronizes the launch environment,
  and supports both systemd and classic startup. Current Plasma master retains
  these mechanisms, with the Wayland entry point moved into startplasma.cpp.
- KWin 6.3.6 and inspected master locate Xwayland using
  QStandardPaths::findExecutable. A private directory containing only our
  Xwayland-named launcher, prepended through the Plasma environment hook, is a
  candidate interception point. This uses executable lookup, not a dedicated
  KDE proxy plugin API. Distribution binaries would remain untouched.
- KWin's existing wrapper allocates public X11 listening sockets and
  authentication, passes them to KWin, and publishes DISPLAY/XAUTHORITY through
  KUpdateLaunchEnvironmentJob. The proposed launcher would retain these public
  listeners for the proxy and give stock Xwayland private backend listeners.
  Preserve the direct window-manager channel, Wayland connection, authentication
  and readiness handshake. Applications would keep KDE's normal endpoint.
- Newer KWin also passes an initfd, absent from the inspected 6.3.6 launcher.
  Its initialization path must stay functional; blindly substituting every
  socket is not a compatible design. Process exit, shutdown and restart
  supervision also need integration tests.

The environment hook is a better cross-platform candidate than requiring a
systemd-only service override. It does not establish BSD runtime support or
uniform distribution packaging. Resolve install paths at build/install time;
use runtime descriptors and Qt standard locations rather than fixed display
numbers, user IDs or Linux abstract sockets. Executable lookup must avoid
recursing into our launcher. Ordinary desktop autostart cannot guarantee that
the proxy is present before the first X11 client connects.

Next integration gate: exercise this launcher in private stock-KWin sessions
on the maintained Trixie and Neon environments, including disabled startup,
authentication, accelerated clients, teardown and failure recovery. Then test
the actual Plasma startup hook. Installing the hook is expected to take effect
on next login; changing policy in an already proxied session is separate from
inserting/removing the transport. Do not promise transparent recovery of
existing X11 connections after a proxy crash.

Inspected upstream files: KDE/kwin src/xwayland/xwaylandlauncher.cpp and
src/helpers/wayland_wrapper/kwin_wrapper.cpp; KDE/plasma-workspace
startkde/startplasma-wayland.cpp and startkde/startplasma.cpp, at v6.3.6 and
master where present. Downloaded research copies are under
build/x11-proxy-prototype/session-research. No session hook, service override,
proxy binary or package change was installed during this audit.

### C++ session-start experiment, 2026-09-24

Jens authorized testing the startup integration. His physical display is in a
Kodi GBM session, so this checkpoint uses only private container displays and
software rendering, with no host display devices, session environment changes
or installed hooks. Diagnostic sources and results live under
build/x11-proxy-prototype/session-cpp; private session logs/configuration are
under build/sx-*. The launcher and byte/descriptor relay are C++23. Python is
used only to drive and inspect the experiments; the Plasma environment hook
contains the shell assignments that Plasma sources.

The C++ launcher receives KWin's public listening descriptors, replaces only
the stock server's listenfd arguments with a private filesystem Unix socket,
and preserves auth, displayfd, wm, WAYLAND_SOCKET and the newer initfd. It
supervises stock Xwayland with QProcess and forwards termination. The relay
uses nonblocking POSIX sockets, Qt event notifications, bounded byte/descriptor
queues, SCM_RIGHTS, partial writes and half-closes. It applies no resolution
policy and is not a production installation or complete portability review.

Observed results:

- Builds with GCC and Clang, warnings as errors, in Trixie and Neon. Two
  focused transport cases pass for each build: simultaneous one-MiB streams in
  both directions with descriptor content checks and small socket buffers,
  half-close with a surviving reverse direction, and abrupt peer disconnect.
  Neon initially routed Qt informational logs elsewhere; explicitly enabling
  console logging fixed the test's log assertion, with byte/descriptor checks
  unchanged.
- Trixie KWin/Plasma 6.3.6 with Xwayland 24.1.6 successfully launches the
  proxy through actual startplasma-wayland environment-hook processing and
  classic session startup. An XDG-autostart client sees the hook marker and
  KDE-published DISPLAY/XAUTHORITY. Both public filesystem and Linux abstract
  listeners accept authenticated setup. Incorrect authentication is rejected,
  and subsequent valid clients work. RandR queries, llvmpipe OpenGL context
  creation and an X11 window work; this is not hardware acceleration evidence.
- Direct startup and the launcher's disabled exec-to-stock path pass on
  Trixie. Normal wrapper exit forwards termination and the backend exits.
- Killing only the private Xwayland backend causes KWin to launch a new
  proxy/backend pair and new clients can connect again. Existing connections
  are not restored by this recovery.
- Killing the proxy initially revealed an orphaned backend: Xwayland could
  reset after losing its clients rather than exit. Adding stock Xwayland's
  documented -terminate option prevents that reset. The repeated proxy-kill
  experiment verifies both a new working connection and termination of the
  old backend. No patched Xwayland or Linux parent-death API is involved.

Neon KWin 6.7.5 development build (2026-09-23), Plasma workspace development
build (2026-09-12), and Xwayland 24.1.8 reach both the launcher and autostarted
client, including the additional initfd path. However, current KWin's virtual
backend supports only OpenGL and requires a render device absent from this
device-free container. KWin reports unavailable compositing and the full
Plasma run crashes. A direct, unproxied control reproduces unavailable
compositing. Therefore the early successful connection probes do not count as
a passing Neon session test; their stored aggregate assessments were corrected
after examining compositor health. Complete Neon runtime validation remains
open until a suitable render device is available.

The test harness must preserve the kwin_wayland executable basename when
copying the distribution binary to avoid file capabilities in containers;
the first differently named copies failed QPA initialization before reaching
the proxy. These failed harness runs are not proxy startup evidence.

Still open: the systemd-managed Plasma login path, real-session GPU forwarding
with this C++ implementation, BSD/runtime portability, package install/remove
and persistent settings, application identity, resolution policy and game
acceptance. The normal Linux user's login configuration remains untouched.

**The systemd-managed login path, 2026-09-28.** Jens: what the packages need
is a route through each system's default login, not anything particular to
wzpc. Read at plasma-workspace 6.3.6 (Trixie) and 6.6.6 (Kubuntu 26.04),
`startkde/startplasma-wayland.cpp` and `startplasma.cpp`: both versions source
`<config dirs>/plasma-workspace/env/*.sh` first (`runEnvironmentScripts()`,
called at line 56 in 6.3.6 and 66 in 6.6.6), then hand the whole environment
to the D-Bus activation environment and to the systemd user manager
(`syncDBusEnvironment()`, line 67 and 77, through
`KUpdateLaunchEnvironmentJob`, which in kdbusaddons 6.13 sends
`org.freedesktop.systemd1.Manager.SetEnvironment` and passes any variable with
a POSIX name and no control characters, `PATH` and
`UPSCALE_X11_SESSION_ROUTED` included), and only then start the session, whose
`plasma-kwin_wayland.service` inherits that environment. Without systemd, as on
the BSDs, KWin is started by startplasma itself and inherits it directly. The
installed hook, `KDE_INSTALL_CONFDIR/plasma-workspace/env/`, is therefore on
the default path of both. Observed on wzpc, a Trixie system logging in through
SDDM with the systemd boot: the journal of `plasma-kwin_wayland.service` shows
"Upscale X11 backend started" at each of three logins on 2026-09-27. Not yet
observed on another distribution; the package installation VMs (item 2f of the
open list) test it on each.

### Isolated C++ resolution policy and quality status, 2026-09-24

Jens requested resolution and input validation before further login integration,
and explicitly asked to continue isolated checks while Kodi owns the display.
The diagnostic C++ proxy under ignored build output now includes a bounded,
single-output display-query policy. It is not production source, packaged or
installed. Application selection and persistent settings remain open.

In Trixie's private 3840 by 2160 virtual session, the SDL diagnostic reads
2560 by 1440 before window creation and retains that GL viewport while its
drawable is also 2560 by 1440. The effect presents it across the 4K output.
With policy disabled, the control instead caches a 4K viewport while the
effect obtains a smaller drawable, reproducing the mismatch being investigated.
This establishes startup-resolution behavior for this SDL probe, not L4D2
acceptance or hardware rendering performance.

Input remains unresolved: the first injected pointer movement updates KWin's
global position but produces no SDL motion, also with policy disabled. The
client continues rendering. Temporary test-driver logging confirmed movement
from (1919,1079) to (240,240); Xwayland's Wayland trace shows a pointer frame
without motion at that step. Those temporary source log statements were removed
after capture. No production coordinate correction follows from this result.

The diagnostic policy compiled in both maintained containers with GCC and
Clang, warnings as errors. An additional Trixie Clang build with AddressSanitizer
and UndefinedBehaviorSanitizer completed. Its two opaque transport tests passed
with leak detection and halt-on-error enabled: simultaneous partial writes
with descriptor passing and half-close, and destination disconnection. These
tests do not exercise the display policy, session launcher, or full effect;
they do not establish absence of memory or descriptor leaks in those paths.

The proxy uses Qt's event loop without explicit worker threads. ThreadSanitizer,
signal/shutdown review, repeated connection and descriptor-leak stress checks,
dedicated C++ protocol-policy tests, and full lint/static-analysis validation
of the new implementation remain outstanding. Diagnostic connection, policy,
and failure logs exist; production logging coverage is not complete. The
prototype is neither complete nor ready for installation or PR acceptance.

**Signals, shutdown and descriptors, 2026-09-28.** The signal path, reviewed:
SIGTERM and SIGINT write one byte into a socket pair from an async-signal-safe
handler that saves `errno`; the session reads it in its event loop, sends
Xwayland SIGTERM and starts a 1.5 s timer that kills it; when Xwayland ends,
the session leaves its event loop with Xwayland's status, closes its relays
and descriptors, and its temporary socket directory goes with it. SIGPIPE is
ignored for the whole process. One defect: every further signal restarted the
timer, so signals arriving more often than every 1.5 s postponed the kill of an
Xwayland that ignored them for as long as they kept coming. The first signal
now starts the grace period and later ones leave it alone. SIGHUP is not
handled; KWin stops Xwayland with SIGTERM, and a KWin that dies closes the
Wayland connection, which ends Xwayland and with it the session.
`autotests/x11proxy_shutdown_test.cpp` runs the production `Session` in front
of the session test's stand-in server: SIGTERM to a session with an open
connection ends the server and the session with a normal exit, closes the
connection and removes the socket directory; a server that ignores SIGTERM is
killed after the grace period while SIGTERM keeps arriving every 200 ms; and
500 connections opened and closed leave the session's descriptors as they were,
counted with `fcntl(F_GETFD)` below `_SC_OPEN_MAX` rather than through `/proc`.
Each case was shown to fail against a session broken on purpose (no SIGTERM
handler; the old timer; one `dup()` per connection). It runs in every pull
request with GCC, Clang, coverage, AddressSanitizer and ThreadSanitizer: 23 s
on Trixie, 24 s under AddressSanitizer, 23 s under ThreadSanitizer, where a
server's slow start first raced the case and the stand-in now says when it
ignores SIGTERM.

### Retire the installed Wine helper and prepare proxy testing, 2026-09-24

Jens explicitly requested removing the Wine helper from the installation and
disabling its build and installation before further proxy testing. The default
build now leaves src/winescreen out entirely, including its five dedicated
tests. UPSCALE_BUILD_WINE_HELPER is an explicit, default-off development option;
Debian packaging explicitly keeps it off. The retained effect-side optional
interface does not find or activate a helper in this installation.

The three manually installed helper files on wzpc had no dpkg owner. Their
copies are under build/wine-helper-retired; the executable and the D-Bus and
systemd activation files were removed. No helper service was loaded and no
helper process remained. The user manager's definitions were reloaded. No Wine
prefix was edited or reset by this removal. A fresh staged CMake install has
exactly the effect, settings module and shared application defaults; the native
candidate was installed with the same contents.

The input stall above is fixed by extending the existing entered-position
confirmation to effect-scaled presentation. KWin can reclaim pointer focus on
a surface the effect already focused. Its seat records the entered position,
while wl_pointer can suppress the same-surface enter and the subsequent motion
at that position. Previously the correction applied only to unit transforms
used with Xwayland's emulation. The mapped confirmation now also applies to
the effect's transform, while respecting an active pointer lock. No extra
coordinate multiplier was introduced. The X11 regression test now moves from
the effect-owned area back into KWin's hit region and checks the first motion.

The isolated SDL test now passes: cached startup mode, drawable and viewport
are all 2560 by 1440, while presentation covers 3840 by 2160. Motion and clicks
at physical (240,240), (1920,1080) and (3600,2010) arrive at (160,160),
(1280,720) and (2400,1340). A separate native connection still reports 4K.
The complete probe also passes with the proxy instrumented by AddressSanitizer
and UndefinedBehaviorSanitizer, leak detection enabled, and successful proxy
shutdown checked. Stock SDL/graphics code is not instrumented in that run.

Additional diagnostic C++ tests cover fragmented setup in both byte orders,
root and unrelated-window geometry, ordinary and BIG-REQUEST framing, generic
input events, and malformed lengths. They exposed and fixed acceptance of a
BIG-REQUEST smaller than its eight-byte header. Protocol tests and the two
transport tests pass under address/undefined-behavior and thread sanitizers.
This remains bounded testing, not a proof of absence of races or leaks.

The tracked candidate builds with Trixie Clang and Neon GCC and Clang, with
warnings as errors. All 22 remaining Trixie Clang test suites pass. Both lint
stages pass, and clang-tidy reports no source diagnostics in x11input.cpp.
Trixie GCC was rebuilt after clearing an old copied Neon's cache that referred
to the Trixie directory; all 22 suites then passed there too.
The normal lint hooks do not include ignored diagnostic sources.

Jens authorized reading only upscaler-related entries in his two configuration
files after automatic approval review initially refused that access. No
preferences were changed: the current settings inherit the package's quality
resolution, consistent with 1440p on the 4K output. Kodi and its display were
not touched. The private-game-test versus complete normal-launch integration
question remains unanswered; no session hook or game launch change is installed.

Jens clarified the intended settings after successful compatibility testing:
On/Off per X11/Wayland presentation, with the implementation chosen internally.
This planned interface is now recorded in the handbook; no premature UI or
stored-setting migration was made. The diagnostic proxy's own static analysis
found arithmetic readability/conversion issues, oversized functions and use of
strerror. These are being corrected separately from the already clean tracked
input change; the ignored prototype is not covered by normal repository lint.

After the static-analysis cleanup, the diagnostic proxy builds and its protocol
and transport tests pass with GCC and Clang in both maintained containers, in
Trixie address/undefined-behavior and thread sanitizer builds, and in the native
live-test build. The inspected forwarding, policy, display-reply and standalone
endpoint sources now pass clang-tidy with the repository configuration. The
session-start launcher was not included in that static-analysis run and still
belongs to the unfinished normal-launch integration. No production proxy or
session hook was installed by preparing the native diagnostic binary.

### What the proxy costs, and what goes through it, 2026-09-29

Item 23 of the open list. Measured in the conformance machine: two KWin
sessions at 1920 × 1080 with the effect loaded, identical but for X11 routed
through the session proxy, each running `x11perf` with three repeats of three
seconds; the proxy relayed every connection as an unidentified client, which
is what it does for a program no profile names. Twice each with every request
synchronous, once each without:

| Per request | Stock Xwayland | Through the proxy |
| --- | --- | --- |
| Round trip, synchronous `NoOperation` | 0.024 ms | 0.053 ms |
| `GetProperty`, asynchronous | 40,000 per second | 18,600 per second |
| `GetImage` 100 × 100, asynchronous | 34,600 per second | 15,900 per second |
| `PutImage` 100 × 100, asynchronous | 189,000 per second | 55,700 per second |
| `NoOperation`, asynchronous | 101 million per second | 35.3 million per second |
| 10 × 10 rectangles, asynchronous | 29.9 million per second | 33.0 million per second |

The proxy adds about 30 microseconds to each round trip here and passes bulk
image data through the core protocol at about a third of the rate; drawing
requests cost nothing measurable. A game presents through DRI3 and Present,
whose buffers travel as descriptors rather than as data, and waits for the
server a few times a frame, so its cost is a fraction of a millisecond per
frame; a program that moves pictures through `PutImage` pays the most. These
are figures from a virtual machine with six cores and no GPU, not from wzpc.

Vulkan and presentation through the proxy: the SuperTuxKart check's Xwayland
Vulkan cells, borderless and exclusive, ran through it with lavapipe on
2026-09-29 and passed, as did its OpenGL cell. A GPU driver's DRI3 path, with
buffers from the GPU, went through it on wzpc on 2026-10-03: the same three
Xwayland cells on its AMD GPU presented GPU buffers through the proxy and were
enlarged, and a minute's race through it held 120 frames a second with no
frame longer than 8.3 ms. Container identity (Flatpak, Snap, Docker) needs those runtimes in a
machine and belongs with the package machines (item 2f) and the Flatpak and
Snap identities (51); the BSDs need a FreeBSD session, likewise item 2f.

### Normal-launch routing implementation, 2026-09-24

Jens explicitly requires completing normal launching now. The supported
implementation gate is packaged, system-wide Plasma startup routing through
stock Xwayland, selected native X11 applications obtaining the effect's current
policy before setup, unrelated clients retaining their display view and PID,
and bounded failure/shutdown behavior. Full acceptance retains the real-game,
Wine/container identity, multi-output and physical-session checks already open.

Use the existing KDE environment hook before KWin starts, without game launch
changes or replacement of distribution binaries. The effect supplies policy
through its existing session-bus interface. The proxy obtains peer credentials,
preserves XRes process attribution (including KWin's WM channel), and uses
unchanged display replies when identity or policy is unavailable. No home
configuration or Kodi session change is needed to install the system-wide hook.

Jens additionally requires ordinary user permissions at runtime and actual proxy
removal when either the effect or its proxy setting is disabled. An always-running
opaque relay does not satisfy this requirement. The diagnostic launcher's
disabled branch already uses execv to replace itself with stock Xwayland, but
production settings integration and active-session transitions are not implemented.
Existing relayed connections depend on the proxy; stopping it disconnects those
clients, as the earlier crash experiment demonstrated. Requested and active
routing state must be distinct. Jens accepted a restart requirement: apply the
routing change at the next login, show Restart required until then, and explain
that effect reload alone is insufficient. This transition is not implemented.
No desktop restart is authorized by this settings discussion. Add acceptance
checks for both disable controls, direct startup with no resident proxy,
ordinary runtime credentials, truthful reporting of a pending transition, and
re-enabling from a session that started directly. Disabling the effect must still
stop upscaling immediately even while transport removal awaits the next login.

2026-09-28, these two covered: re-enabling from a session that started without
the proxy is `config_test.cpp`'s `proxyRestartStatus`, which reports "without
the proxy" and then "Restart required", while the effect's X11 paths without
the proxy are what every X11 session runs. Switching the effect off while the
proxy runs is `x11proxy_session_test.cpp`'s `effectSwitchedOffMidSession`: with
the effect's object gone from KWin's bus name, a program connecting is told its
screen unchanged ("policy unavailable"), a connection made before goes on being
relayed, and once the object is back the next program is answered again. A
proxy that closed such a connection instead fails it.

Production integration is now under src/x11proxy, with a CMake-installed Plasma
environment hook and an Xwayland-named launcher in a private libexec directory.
The hook snapshots routing at login. Disabled routing execs stock Xwayland;
enabled routing supervises it using KWin's inherited sockets. The runtime refuses
root or mismatched real/effective credentials. The WM channel also passes through
identity-only forwarding, restoring XRes QueryClientIds results from original
local peer PIDs rather than attributing every client to the proxy. The effect
provides an asynchronous connection policy via its existing session D-Bus object.
Explicit X11ConnectionExecutable catalogue identities select ETR, STK and L4D2
before WM_CLASS exists; Wine and unidentified clients still pass unchanged.
Settings expose the session switch and pending restart message; the proxy also
notifies when saved settings disable either control. No active-session removal
or host login restart has been performed.

The first production Trixie GCC build and its then-current 24 CTest suites passed.
Unprivileged virtual-session tests passed ordinary authenticated X11 access,
bad-cookie rejection, filesystem/abstract listener access, software OpenGL and
direct disabled startup. The resolution run used the ordinary session endpoint:
SDL's first display query, drawable and viewport were all 2560x1440 on a 4K
output; three pointer positions and clicks matched, including the lower right;
an unrelated client retained 4K. Results are under
build/proxy-routing-check/runtime/sx-k87y9zwq (enabled), sx-r5znlfsj (disabled),
and sx-d_k0cv6e (resolution/input). An earlier UID-1000 harness run failed because
that container had no passwd entry for UID 1000; rerunning as its existing nobody
user resolved it. These are software-rendered checks, not hardware acceptance.

Subsequent review added mode-availability validation and the real target timing
to the initial policy, avoiding a dependency on RandR enumeration before VidMode
or current-CRTC queries. Only the requested size is advertised. The mode-query
code is shared with existing X11 resizing in x11modes.cpp. New tests cover helper
identity preservation, oversized opaque request streaming, both startup switches,
peer credentials, profile export, and restart-required settings. These latest
changes are still being built and checked. Earlier Clang/Neon attempts overlapped
source changes and failed linking intermediate states; neither is a passed final
build. Both lint stages have run; the remaining reported findings were type
annotations in the newly ported transport test, now corrected but awaiting rerun.
No production proxy, hook, or new effect from this integration is installed on
wzpc yet. Packaging, complete validation, review, commit/push and live-game
acceptance remain open.

The subsequent test candidate was built natively and installed on wzpc, including
the effect, settings module, catalogue, private proxy and Plasma environment hook.
Installed binaries matched the build; the proxy has neither set-ID bits nor file
capabilities. Eight focused Clang settings/application/proxy tests passed, as did
the three proxy suites under address/leak plus undefined-behavior sanitizers and
under ThreadSanitizer. Actual isolated Plasma logins passed with routing enabled
and disabled; the disabled run used stock Xwayland without a resident proxy.
These focused checks establish a human-test candidate, not completed PR validation.

After logging into KDE, Jens reported "ETR ok". The host journal confirms the
ordinary-user backend (UID 1000) and ETR's connection policy: profile
extremetuxracer, 2560x1440, reason "connection display advertisement", PID 519905.
This result used the installed proxy path. L4D2, STK and Wine acceptance of this
candidate remain open; ETR's success alone does not establish those results.

Jens also accepted STK in native Wayland, then reported Steam quitting. The
22:58:15 host journal shows the proxy closing a connection with "Truncated XRes
client ID", immediately followed by Steam's XCB_X11_TO_PID failure. The parser
and its original fixture incorrectly treated each XRes ClientIdValue length as
four-byte units. Xwayland's ConstructClientIdValue sends a byte length (4 for a
PID); only the outer reply uses four-byte units. Correcting the fixture first
reproduced the same failure. The corrected parser passes both byte orders,
mixed zero-length XID and PID records, unrelated PID preservation and truncated
payload rejection. All three focused proxy suites pass, with the policy suite
also passing address/leak and undefined-behavior sanitizers. Real XRes queries
against stock Xwayland through the corrected proxy pass for PID-only, combined
XID/PID and XID-only masks, with the querying process's original PID restored
(build/proxy-routing-check/runtime/sx-joyfq8a0). Steam's live retest remains open
and needs a fresh session to load the replacement proxy.

Jens authorized systematic upstream-suite testing after the Steam failure.
Compare isolated stock Xwayland with the proxy using XTS, rendercheck and relevant
Piglit graphics tests, recording baseline failures and skips separately from new
proxy failures. Exercise rewriting separately because advertised dimensions are
intentional differences. Keep the existing real-XRes probe and add coverage for
the modified display interfaces; local parser fixtures alone are insufficient.
All suite preparation and execution uses containers and ignored build output,
without disrupting the physical desktop. Upstream-suite results are pending.

The first comparative suite runs used Trixie Xwayland 24.1.6, software rendering,
Piglit 0.0~git20250409.af62c0dea-2 and rendercheck 1.6. All 120 GLX outcomes agree
case for case between stock, unchanged proxy forwarding and actual display
rewriting: 64 pass, 46 skip, 9 fail, 1 warning. Those baseline failures remain
failures, not proxy passes. Rendercheck passes all 23 cases in all three modes.
The rewritten runs log 2560x1440 connection policies. The first rootless XTS
comparison completed 4,858 cases on both paths but contains window-manager
notification differences; it is unsuitable as a clean protocol regression
verdict. A second comparison places a rootful Xwayland inside private KWin,
claims WM_S0 only to release the listener, and leaves the inner X11 windows
unmanaged. Its full XTS results are still pending. The XTS source is pinned to
12a887c2c72c4258962b56ced7b0aec782f1ffed, matching upstream Xwayland CI.

The independent Xlib display probe exposed a first-client readiness race:
before any other X11 client had initialized Xwayland, the effect's mode query
returned no target and the connection received native dimensions. The effect now
marks a missing mode retryable, and the proxy retries without forwarding setup
bytes within the existing 500 ms decision interval. Two fresh sessions pass
without an xdpyinfo warm-up (sx-koh496j5, sx-q17n7gm8). A deliberately unavailable
71% target falls back to native forwarding in 0.517 seconds (sx-wsndwa4o). The
three focused proxy suites pass with Clang and address/leak plus undefined-
behavior sanitizers. The actual retry and deadline paths also pass in isolated
sessions with the instrumented proxy (sx-fyiysezr, sx-28txfe_x), without sanitizer
diagnostics. Static analysis passes after simplifying the callback. This change
is not installed in the physical session; the full build matrix remains due.

After the session restart Jens reported L4D2 mouse click-through and Wreckfest
starting at 4K. L4D2 was selected for 2560x1440 at connection setup and supplied
that buffer, but its committed input region remained 214x160 logical pixels,
consistent with its initial 640x480 window at 3x output scale. Repeated
fullscreen transitions are logged. No input fix has been applied based solely
on that correlation. Modern SDL and L4D2's actual bundled 32-bit SDL
(hg-14525:e52d96ea04fc) pass isolated 3x-scale probes with small startup windows,
hidden startup ordering, repeated fullscreen transitions, preserved 2560x1440
viewport/drawable and correct top-left, centre and bottom-right clicks. The
bundled-SDL passes are sx-6temq0rm and sx-szoz5z0l. They do not reproduce the
physical failure. During later inspection the physical output changed to 1080p;
a new 4K input/shape sample is awaited, with L4D2 left running and no game settings
changed. Wreckfest's connections log "unidentified client": early Wine/Proton
identity is not implemented, so it retains native display information. Later
window-class recognition does not repair that startup gap. Both acceptance
failures remain open; the README and handbook now state those scope limits.

The rootful XTS comparison is complete: all 4,858 cases ran on both paths.
Stock has 3,183 pass, 767 fail, 894 skip, 13 timeout and one crash; proxy forwarding
has 3,184 pass, 766 fail, the same skips, timeouts and crash. No completed case
regressed. The sole difference is XtResolvePathname-20 (stock fail, proxy pass);
the stock record also contains a UnicodeDecodeError while Piglit reads its
journal. These are comparative results, not a claim that Xwayland passes all
XTS cases. Roots are sx-17f5z4jo and sx-btkvlax4. Rootful rendercheck separately
passed all 23 cases through stock and the proxy.

A closer bundled-SDL probe now reproduces L4D2's small input region: enter
fullscreen directly from the initial 640x480 window without first resizing the
window itself. At settled 2560x1440 drawable/viewport, its input region remains
214x160 and pointer coordinates are wrong (sx-mtan4ujx). The suppressed KWin
native configure also suppressed its input-shape propagation to the frame.
After configuring the older KWin frame/wrapper/client hierarchy, call KWin's
public updateShape() to propagate client input through its existing machinery.
This retains intentional client shapes and adds no title-specific rule. The
same bundled-SDL probe now passes all three pointer/click positions with the
correct buffer and viewport (sx-x5p2tb20). A permanent regression enters
fullscreen from a small mapped X11 window without a ShapeNotify that could hide
the omission. The complete X11 integration suite passes, including the existing
intentional-shape test; clang-tidy passes for the correction. The native effect
and proxy were built and installed atomically with matching SHA-256 checksums;
previous binaries are in build/proxy-conformance/pre-input-install. This is a
focused human-test candidate, not completed PR validation. Live L4D2 acceptance
at 4K, early Wine/Proton identity, full current-revision matrix and review remain
open.

2026-09-28: Jens ran L4D2 live at 4K with the fix and reports it correct,
mouse look included. That is his report, not a recorded measurement. Early
Wine/Proton identity is no longer pursued through `SteamAppId`: the Proton
slice's route of 2026-09-25 recognizes the game by the program path Wine names,
with the prefix as the unit and no new `/proc` exception.

The reload utility loaded the installed effect in the existing session without
restarting KWin: upscale_reload_c22f265b76c74ff8a8c6e32c306e777a reports build
2026-09-24T21:52:08Z. The display still reports 1920x1080, so live acceptance is
awaiting restoration of the normal 4K output. The running proxy remains the
previous binary until the next login; the input-shape correction is in the
reloaded effect and does not require that proxy restart.

On the next live inspection, L4D2 PID 786258 was still running and the corrected
reload instance remained active. KWin's own supportInformation reports zero
screens, despite the effect retaining its last 1920x1080 destination status.
The session is unlocked. kscreen-doctor reports no Wayland outputs and times
out, so the physical input test cannot be judged from this state. Requested the
TV/PC input be restored before taking the 4K sample; no game settings changed.

The Wine isolation work continued while the physical display was unavailable.
Debian Wine 10.0~repack-6 in a fresh private prefix reports 3840x2160 through
GetSystemMetrics, EnumDisplaySettings and GetDeviceCaps with unchanged forwarding
(sx-_9k_bc1y). Advertising 2560x1440 to all Wine connections makes all three APIs
and a newly created client window agree on 2560x1440 (sx-naad488k). Rewriting only
the Windows application's own connection leaves all three APIs at 4K
(sx-cyk_eybe), despite its X11 setup being rewritten: the explorer helper has
already initialized the shared display state. KProcessList exposes the Windows
executable name at connection time, but Wine helpers detach with independent
parent, process-group and session IDs, so ancestry cannot associate them with
the initiating game (sx-o7j42c5w).

An isolated diagnostic reused the existing wineProcess metadata reader and
selected an inherited SteamAppId. A selected test ID gives 2560x1440 in all
three Windows APIs and the client (sx-27s2yf0a); a different ID retains 3840x2160
(sx-yeviyutw). No live prefix or game settings were edited. Production integration
is awaiting Jens's answer to the requested narrow exception to the conventions'
"no /proc" rule: outside the plugin, read only SteamAppId for Wine connection
identification on Linux, with native forwarding if unavailable. No production
metadata reader, catalogue Steam-ID selector or Wine preparation service has
been enabled by these diagnostic experiments. The full current-tree compiler
matrix is running independently while that decision and the physical display
are awaited.

The simultaneous Wine control also passes (sx-ircpcaz7): on the same private
Xwayland, separate fresh prefixes report 2560x1440 for the selected inherited
Steam ID and 3840x2160 for an unrelated ID, through all three Windows APIs and
the client window. This remains diagnostic evidence, not installed Wine support.

The current tree builds with warnings as errors under GCC and Clang in both
Trixie and Neon. All 25 CTest suites pass with each Trixie compiler, and both
pre-commit stages pass. Whole-tree static analysis and complete address/leak,
undefined-behavior and thread sanitizer checks are now running. Live inspection
still reports zero KWin screens. L4D2's client, wrapper and frame input shapes
cover their full current 5760x3240 geometry, but Xwayland's root is 0x0; this
disconnected-output state cannot establish correct 4K presentation or input.

The configured thread-sanitizer run passes all 24 suites. The address/leak run
initially fails compositor shutdown on 67 allocations (5118 bytes) under
GlobalShortcutsRegistry::loadSettings(). A private stock KWin run with a trivial
exit client, never loading the effect, reproduces the exact allocation count,
size and startup stack (noeffect-leak-baseline.log). Added a suppression for that
specific upstream stack, consistent with the existing compositor suppressions;
project allocation stacks remain checked. Both affected sessions pass on rerun
(21.48 seconds Wayland, 95.38 seconds X11); the other 22 configured address/leak
and undefined-behavior suites passed the initial run. Whole-source clang-tidy,
plugin metadata validation and both lint stages pass. The configured resolution
fuzz hook passes with all 16 workers completing their 60-second runs. Physical
input and production Wine acceptance remain open; the final live screen check
still reports zero connected screens.

A Windows OpenGL fullscreen/input probe extended the Wine display-query proof
at 4K with output scale 3. ChangeDisplaySettings failed with RRSetScreenSize
BadMatch (sx-tfiwkq93): Wine sets its advertised size, while Xwayland's core
screen-size validation still checks containment of the physical 4K CRTC.
For selected connections only, an exact, valid request to set the advertised
root size now becomes one NoOperation, preserving sequence numbers and avoiding
global desktop mutation. A new fragmented/endian/BIG-REQUESTS regression fails
before the correction and passes afterwards, including unrelated-client,
different-size and invalid-argument controls. All three focused proxy suites
pass with Clang. This protocol correction has no Wine-specific predicate.

With that correction, the Windows mode call succeeds and OpenGL starts at
2560x1440. Fullscreen presentation is still wrong (sx-d8159h3_, sx-wrofjh_w):
the initial 2560x1440 window becomes 3840x2160, then increases by 1280x720 on
successive size notifications, at a constant Windows DPI of 96. A native-display
control remains 3840x2160 (sx-4pb4nn99). The input assertion is not reached.
A private diagnostic effect, using copies of two sources under build/, tests
whether the legacy Wine guards prevent correct generic presentation. Production
Wine guards and the installed physical-session effect are unchanged; metadata
integration still awaits the requested exception.

**No longer grows, 2026-09-29** (item 14 of the open list; Jens: reproduce with
the current code first, and close if it no longer grows). The probe was gone
with its temporary directories, so it was written again: a Windows program in C,
built with MinGW, that asks `ChangeDisplaySettings` for 2560 × 1440, opens a
popup of that size with an OpenGL context and logs every `WM_SIZE`,
`WM_DISPLAYCHANGE` and client size while it draws for 60 seconds. Run with
Debian's Wine 10.0 in the conformance machine, in a fresh prefix, in a session
at 3840 × 2160 and scale 3 with X11 through the session proxy and an entry
naming the probe. Wine was told a 2560 × 1440 screen, the mode change succeeded,
and the window was 2560 × 1440 once and stayed so for 1,148 frames at a DPI of
96. The effect presented it over the whole output all the while (a 2560 × 1440
buffer to 3840 × 2160, a 1280 × 720 logical frame, pointer scale 0.667). Input
landing is not checked here; it stays with real Wine input at scale 3 (item 29).
The probe and its runner are scratch under `build/wine-probe/`.

### Release conformance through the installed package, 2026-09-27

The X11 pair ran against the installed package, not a build tree: a Debian 13
guest under KVM with its own vgem render device (the desktop GPU is never
used), the conformance image with the `.deb` installed through apt, one KWin
session at 3840x2160 with software OpenGL, and the full X Test Suite (4,881
cases) against the session's own Xwayland. Three arms run together: bare (no
package), idle (the proxy relays every connection, the effect acts on
nothing) and acting (All applications on, a profile naming the suite's
programs in `X11ConnectionExecutable`; 5,745 connections were told
1920x1080). The harness is under `build/release-conformance/` and is not part
of the repository. Earlier results in the same guest: nested X11 rendering
356/356 and GLX over the proxy 7,891/7,891 in every arm.

Relaying failed four protocol cases (`pgetgeometry` 2/3, `pqueryextension`
2/3): the relay read past the end of requests of the wrong length and closed
the connection. It now forwards any request as received, never reads past a
frame, follows the server's BIG-REQUESTS framing exactly (`os/io.c`,
`Xext/bigreq.c` of Xwayland 24.1.6), stops interpreting a connection it can
no longer frame with certainty, and bounds its buffers without dropping a
valid frame. `upscale-x11proxy-hardening` covers both byte orders; the four
cases pass through the proxy.

The remaining differences were races with KWin, not protocol changes. XTS
assumes no window manager; KWin places, reparents and focuses each test
window about a millisecond after it is mapped, and a bare client finishes
most cases first. Measured in the guest: a round trip takes 33 µs bare and
78 µs through the relay, and a window is reparented 0.4 ms and focused 1.1
ms later. A reproducer of `ConfigureNotify-1` and `XUngrabButton-1` shows
KWin's reparent inside the case (a reparent releases an active grab); a bare
client paused 1.5 ms fails the same way; with XTS's own
`XT_DEBUG_OVERRIDE_REDIRECT` all four isolated cases pass through the relay.
Two changes narrowed the window: the relay writes through without an event
loop pass (78 → 71 µs), and a process is asked about once while one of its
connections is open (a second connection took 7.5 ms, once 527 ms at the
D-Bus deadline; now 0.87 ms against 0.66 ms bare; `upscale-x11proxy-session`).
Measured against the 3,029 cases bare passed in three runs, the verification
mode then failed 4 in idle and 8 in acting, all of the window-manager kind and
varying between runs; bare itself changed 58 cases between its runs.

Without the window manager in the suite (override redirect in every arm),
idle passed 3,626 of the 3,627 cases bare passed; the one it lost also flips
in bare. Acting lost `XtCallbackPopdown-3` and `XtPopdown-2` in every run.
Cause: the effect holds a selected window's first mapping for up to 100 ms,
and an Xt popup withdrawn within that time was mapped afterwards by the stale
request, visible to the user and never unmapped for its client. A held
mapping is now released before KWin handles its withdrawal
(`withdrawnWhileHeld` fails before, passes after).

KWin 6.3.6's own integration tests found a second defect of the same hold:
34 X11 activation, transient and stacking cases failed in the acting arm and
none without the hold. A mapping released from the timer left the FocusIn it
caused in XCB's queue, where KWin's event loop would have handled it before
returning. The release now finishes that loop; the 34 cases, and the X11
shade, Plasma window and shortcut cases, pass.

Final X11 pair with the package carrying both fixes, 2026-09-28. Without the
window manager in the suite's own windows, acting passed all 3,625 cases bare
passed in both such runs, and idle 3,623: `XSetInputFocus-2` and
`XtAppNextEvent-1`. The second received KWin's ConfigureNotify for the Xt
program's top-level between the two key events it sent itself; Xt shells are
not the suite's own windows, so the switch does not keep KWin from them, and
in acting the effect's hold happens to delay KWin past the case. Both failed
in some earlier runs of other arms as well. With the window manager
managing every window, idle passed 3,021 and acting 3,022 of the 3,025 cases
bare passed in all four of its runs; the Xt popdown cases pass. What remains
is the window-manager race above, which any relay widens a little because
it adds latency to every round trip; whether the gate is judged with the
suite's windows kept from the window manager is Jens's decision.

## Proxy review corrections, 2026-09-28

The review reproduced three failures: a read completing a frame near the
8 MiB limit could lose bytes or end the connection; a changed output list or
missing advertised mode ended a selected connection; and an unselected Wine
component waited nearly ten seconds for a game that did not exist.

The transport now drains bounded input between frames and preserves the unread
tail when it falls back. Unsupported display replies permanently withdraw that
connection's display rewriting, while framing and XRes process attribution
continue. Legacy indices remain mapped until a native size table replaces the
advertised one. Borderless coverage accepts the current output as well as a
historical smaller screen. Wine components first ask whether resolving their
prefix could select an eligible profile. The shipped native connection patterns
explicitly match absolute native paths, retaining every installation directory
and root-level paths. Custom broad expressions retain their matching semantics
and may still require the bounded wait.

Observed validation in the maintained `trixie-a0` and `neon-unstable-a0`
containers, whose dependency stamps match this checkout:

- Trixie GCC and Clang built with warnings as errors; all 29 runtime CTests
  passed with each compiler, followed by installation into each build's staging
  directory. The new regressions cover both byte orders, frame boundaries,
  output/mode changes, retained XRes identity, legacy index transitions,
  unselected and delayed selected Wine startup, and production policy decisions
  in one-output and two-output KWin sessions.
- Neon GCC and Clang built with warnings as errors against KWin master, using
  separate build trees. These were the maintained build-only jobs.
- The full clang-tidy scan found four diagnostics in `display.cpp`: an inhibited
  move, the RandR dispatcher's statement count and two arithmetic parentheses.
  The existing output-info filtering was extracted unchanged into a helper;
  the corrected file passed its clang-tidy recheck and the metadata check
  passed. Both Trixie compiler trees then rebuilt and all seven proxy CTests
  passed with each compiler. The unchanged full runtime suites passed before
  these tidy corrections.
- Both Neon compiler trees also rebuilt successfully after the tidy corrections.
- Both pre-commit stages passed; the final documentation record is included in
  the concluding lint run.

Physical output hotplug and real Wine/Proton acceptance were not run. The
historical per-process served-screen cache remains; consolidating its ownership
with live connection state belongs to the later maintainability work, not these
protocol fixes. No branch, commit, push, pull request or native installation was
created for this review correction.

## Explicit frame preparation, 2026-09-28

Starting state: `candidate()` is a const query that also resolves paint
settings and calls `askForSmallerBuffer()` while painting. Its cache is spread
across mutable members. Paint, activation and status therefore reach the
resolution controller through the same query.

The end state is an explicit, non-const frame-preparation step. Candidate and
status queries only read selection; the selection, refusal and resolved settings
for a paint pass live together. Preserve the existing selection rules, request
ordering, cache invalidation, renderer fallback and per-output behavior.

This step owns only frame preparation in the existing effect. X11 controller
state consolidation and program-identity changes remain separate follow-up
work. The concurrent edit in `x11resolution_present.cpp` is outside this step.
The existing resolution controllers and integration driver are dependencies.

Planned acceptance: keep preparation before the downstream screen pass, refresh
an invalidated selection before subsequent drawing and display observation,
and keep queries outside paint free of resolution requests. Exercise Auto with
the display disabled, request withdrawal and reconfiguration, color fallback,
multiple outputs and normal rendering through the existing runtime suite.
Run both lint stages, both compiler/container builds and clang-tidy.

The supported-scope gate for this refactor is unchanged observable behavior in
those automated cases and clean maintained-container checks. It adds no new
supported client or graphics path. Full acceptance of the resolution-control
slice still requires its outstanding physical-display, Wine/Proton and HDR/VRR
checks; this refactor cannot close them.

Implemented `prepareFrame()` at the existing screen-pass entry and at drawing
and display refresh points after cache invalidation. `candidate()` now reads
the prepared selection or inspects current windows, without issuing resolution
requests. `FrameSelection` owns the selected window, refusal and settings, and
the five mutable selection/settings members are gone. The request method is
non-const as well. No selection rule, profile matching or controller timeout
was changed.

Observed validation: both lint stages passed; Trixie GCC and Clang built with
warnings as errors and each passed all 29 runtime CTests and staged install.
The extended Auto test passed with each compiler: with the display disabled,
turning Auto off before the client answers restores its scale, and turning it
on again requests the smaller scale from that same window. Both Neon builds
against KWin master passed with warnings as errors. The full clang-tidy scan
and metadata validation passed. Physical-session acceptance was not run.

## X11 negotiation ownership, 2026-09-28

Starting state: requested sizes, failures, replacement attempts, retries and
validation revisions share the same profile/output/PID key and lifetime, but
are stored in five hashes. Reconfiguration, Xwayland teardown and expiry must
clear all five independently. Window requests and withdrawal/release waits
have a different lifetime and must survive or end independently of that history.

Consolidate the five keyed collections into one negotiation record per key.
Preserve the six-window replacement budget, one retry, validation revisions,
generation checks, three-second expiry and all request/restore ordering.
Keep window-owned requests and waits separate, and leave the concurrent
`x11resolution_present.cpp` edit alone. No game-path or protocol-policy changes
are part of this step. This depends on the existing X11 controller and tests.

Planned supported-scope acceptance: replacement windows retain their budget,
different output keys remain independent, departed clients expire, and
reconfiguration and late callbacks retain current behavior. Run the maintained
compiler/container matrix, lint, static analysis and runtime suites.

Jens additionally requires the full X11 Test Suite after the rework, before
calling it complete. Compare baseline and acting results on the same KWin and
Xwayland, including the idle-proxy arm so regressions caused by relay alone
remain visible. Use the project VM and conformance environment described in
the handbook; retain per-case failures and investigate regressions. Ordinary
proxy CTests do not satisfy this requirement. The project's VM connection
details were recovered below; the full suite has now run for this step.
Full acceptance still includes the resolution slice's physical-display and
Wine/Proton requirements; no new hardware support is claimed by this refactor.

### Proxy framing ownership

Jens clarified that the next cleanup must return to the proxy itself. Its
`Policy` currently combines buffering and protocol frame boundaries with
request tracking, identity correction and display rewriting. Extract the
framing state into `Framer`: byte order, setup, BIG-REQUESTS, bounded buffers,
streaming and transparent fallback. Keep the existing `Policy::feed` interface
and request/reply decisions, using one frame handler for completed frames and
oversized-frame headers. Framing must process each frame before reading the
next, because BigReqEnable changes how the next request is framed.

Acceptance includes existing fragmentation, coalescing, invalid lengths, byte
orders, descriptor transport and transparency regressions, the full maintained
build/check matrix and the full XTS comparison above. No extension behavior,
buffer limit or game-specific policy is added.

Recovered the prior VM launch from the stopped `upscale-vm` container. Its
bind-mounted disk and startup script had been removed. Restored the Debian 13
KVM guest under `build/release-conformance/vm`, reusing the existing
`upscale-vm-host:trixie` and `upscale-conformance:trixie` images. The replacement
container is `upscale-complexity-vm`; SSH is `tester@127.0.0.1` port 2223 with
the key and known-hosts file in that directory. The project is mounted at
`/src` through virtio 9p. Only `/dev/kvm` reaches the host container; the guest
loads `vgem` for its own render node. No desktop GPU is passed through.

KWin's virtual backend selects vgem's primary node to allocate buffers; the
render node alone is insufficient. Pass the guest's `/dev/dri/card1` and
`/dev/dri/renderD128` with their supplementary groups (44 and 991 in this
guest). The initial attempts without usable vgem access were stopped and kept
under `complexity-xts-no-render-access` and `complexity-xts-no-primary-node`;
they are invalid comparisons. The current run is under
`build/release-conformance/complexity-xts`. The scratch `run-xts.py` derives
from the tracked runner, adds a bare arm using stock Xwayland with the effect
disabled, and runs each arm in a separate container. XTS override redirect
is not enabled. Logs confirm the effect loaded in idle and scaling, no
advertisement in idle, and 1920x1080 advertisements in scaling.

Implementation now separates framing from reply policy. The existing
BIG-REQUESTS regression also feeds the enable request and the next extended
request in one read, in both byte orders. The controller regression additionally
checks that refusing one output leaves the same PID/profile free to negotiate
on another output. Both Trixie compilers passed all 29 runtime CTests, and
both Neon builds passed with warnings as errors. Whole-tree lint and both
hook stages explicitly covering the two new source files passed. The 65-file
clang-tidy scan found one new complexity warning in `validate()`; an early
return flattened the success path. The focused rerun and metadata validation
passed, as did both compiler/container builds and both runtime suites after
that change.

The full XTS verification run completed 4,858 cases in each arm, with all arms
confirmed engaged and no missing cases between them:

| Arm | Pass | Fail | Skip | Timeout |
| --- | --- | --- | --- | --- |
| Bare KWin/Xwayland | 2,980 | 986 | 881 | 11 |
| Refactored proxy idle | 3,005 | 961 | 881 | 11 |
| Refactored proxy scaling | 3,025 | 943 | 880 | 10 |

The ordinary gate is **not green**: 21 cases passed bare and failed idle, 20
passed bare and failed scaling, and 10 passed idle and failed scaling. The
full case lists are in `complexity-xts/verdicts.json`. These counts must not
be replaced with the larger total pass count in a proxy arm.

Investigated the 27 cases in the union of bare-to-proxy differences with
ordinary-mode repeats and a control proxy built from committed `c7020b8` in
`build/proxy-before/`, using the same current effect in each proxy arm. Sixteen
of the 27 failed on the first bare repeat after passing its full run. The
control and refactored proxy also changed outcomes between repeats. After
three idle repeats and two scaling repeats, no case consistently passed its
committed-proxy controls and consistently failed its refactored-proxy repeats.
In particular, `XChangeProperty-5` failed the first two idle repeats with extra
PropertyNotify events, then passed the third. This is evidence of timing
sensitivity, not a waiver of the gate.

A separate override-redirect diagnostic passed 25/27 bare, 24/27 idle and
25/27 scaling. It cleared the property-event failures; `KeyPress-1` still
failed in both proxy arms, and it also failed in ordinary bare/control
repeats. XTS explicitly excludes this switch from verification, so these
results are diagnostic only. The six additional idle-to-scaling differences
all failed in a bare repeat and in the second committed-proxy scaling control;
the current proxy passed two of them in its second scaling repeat. No
consistently new failure was established by these controls. The ordinary XTS
gate remains unresolved, rather than being marked passed from diagnostic or
variable results. Physical-display acceptance and the existing decision about
the XTS window-manager assumptions remain open.

Decided by Jens, 2026-09-28: the XTS release gate is judged with the suite's
windows kept from the window manager, override redirect in every arm. The run
with KWin managing them is reported beside it for information, with its known
window-manager races named; a failure there beyond those is still looked at.

### XTS runner correctness, 2026-09-28

Jens requested that the unresolved XTS result be fixed. Inspection of the VM
image found that no `tetexec.cfg` exists: the image defers generation until a
display is available, but the runner never performs it. Piglit supplies only
a few environment defaults. Assertions needing the remaining parameters can
therefore report unresolved setup instead of testing the server. The runner
also accepted partial results when an arm timed out, and its comparison did
not fail on missing cases.

The repair generates XTS's execution configuration against the running
display, saves it per arm, stops before running tests on setup failure, and
requires successful runner completion with identical case inventories. Three
regression tests cover configuration failure, interrupted runs and missing
cases. They pass, as do both hook stages, strict typing and the complete tool
regression suite in the maintained Trixie image.

The configured ordinary pair completed all 4,858 cases per arm. Idle recorded
3,078 pass, 847 fail, 922 skip and 11 timeout; scaling recorded 3,075 pass,
852 fail, 921 skip and 10 timeout. The comparison has 27 regressions and 24
repairs, with no missing or added cases. Its results are under
`build/release-conformance/complexity-xts-configured-vgem/`. After the VM
reboot, vgem is `card0`; an initial attempt using the old `card1` number could
not load the effect and was stopped. That attempt is not a comparison.

A separate diagnostic launcher under `build/release-conformance/protocol/`
links the current production Session and transport code, with the live effect
providing its connection policy, to a rootful Xwayland display. Its startup
connection claims `WM_S0`, which Xwayland requires before accepting ordinary
clients, but selects no window-management events. The XTS root's event mask
is empty, and `XT_DEBUG_OVERRIDE_REDIRECT=No` in the generated configuration.
All 33 disputed assertions passed unchanged in each of the bare, relaying and
1920x1080-advertisement arms. The subsequent full protocol runs completed
4,858 cases in every arm, with the effect loaded and the intended connection
policy verified:

| Protocol arm | Pass | Fail | Skip | Timeout |
| --- | ---: | ---: | ---: | ---: |
| Bare Xwayland | 3,642 | 276 | 927 | 13 |
| Relaying | 3,643 | 275 | 927 | 13 |
| Reduced display | 3,647 | 272 | 926 | 13 |

There are zero regressions and zero missing or added cases in all three
comparisons: bare to relaying, bare to reduced display and relaying to reduced
display. Results are under `complexity-xts-protocol-full/`,
`complexity-xts-protocol-present-full/` and
`complexity-xts-protocol-scaling-full/` in `build/release-conformance/`;
`protocol/verdicts.json` records the comparisons.

The complete pre-cleanup effect and proxy from `c7020b8` were also built in
Trixie with GCC and warnings as errors. Focused managed-window controls on
the new 27-case difference set varied in both builds and both execution
orders. Four assertions initially passed in both old-build controls and
failed in both current-build controls: `XSetDeviceFocus-7`, `XGrabButton-4`,
`XGrabKeyboard-11` and `XMapWindow-3`. When those four ran without the preceding
cases, all four failed in both builds. Crossed old/current effect and proxy
combinations also reproduced the focus, grab and visibility failures. The
result depends on test history and window-manager timing; it does not establish
a new functional regression. The ordinary gate still reports its differences.

This isolates the protocol from KWin's reparenting, focus and property updates.
It does not exercise the effect managing the individual XTS windows.

### Separate protocol acceptance, 2026-09-28

Jens explicitly approved using isolated XTS protocol acceptance alongside the
required KWin managed-window and rendering integration tests. The full results
above establish the protocol comparison for this cleanup. The managed-XTS
differences remain recorded as diagnostics, not an acceptance blocker. No XTS
assertions are excluded, and override-redirect debug mode remains disabled.

The maintained runner now starts the isolated display for XTS, links the test
entry point to the unchanged production Session implementation, and compares
bare, relaying and reduced-display arms. The entry point is not installed and
does not relax the desktop launcher's KWin-parent requirement. The runner
checks the nested proxy's policy separately from the outer effect's presence,
saves all three arms, and rejects incomplete or mismatched case inventories.
Render and GLX retain their managed-display setup. Real-game, hardware and the
remaining full-release acceptance requirements remain open.

The maintained launcher replayed the original 33 disputed assertions in all
three arms: every assertion passed, with normal completion, the intended
connection policy and no missing cases. Results are under
`build/release-conformance/complexity-xts-maintained/`. These are focused
launcher checks; the complete 4,858-case comparisons above were not rerun.
The updated Python regression tests and both hook stages pass. The final test
entry point builds with GCC and Clang in Trixie and Neon, with warnings as
errors; focused clang-tidy is clean. Both Trixie runtime runs passed all 29
tests without skips. GCC's hook initially reported files changing during its
successful test run because runner edits were still in progress; its final
compilation and the subsequent Clang check completed normally. The VM has
been shut down.

### Report prepared for KDE: a window withdrawn at once stays mapped (item 2e), 2026-09-29

Agreed with Jens on 2026-09-28 to report this to KDE; filing is his. The text,
for bugs.kde.org, product kwin, component xwayland:

> **Title:** X11 window withdrawn right after mapping stays mapped (regression
> since 6.3)
>
> An X11 client that maps a window and withdraws it at once, as ICCCM 4.1.4
> describes (UnmapWindow, then a synthetic UnmapNotify sent to the root with
> SubstructureRedirect | SubstructureNotify), expects the window to end up
> withdrawn and to receive the UnmapNotify for it. A toolkit popup shown and
> hidden in one go does this.
>
> KWin 6.3.6 (Debian 13, Xwayland 24.1.6) withdraws the window, 3 runs of 3.
> KWin 6.6.6 (Kubuntu 26.04, Xwayland 24.1.10) and KWin master of 2026-09-28
> with Xwayland 24.1.10 and 24.1.8 leave it mapped, 3 of 3, and the client
> receives no UnmapNotify. Reproduced in a nested session with QPainter
> compositing (`KWIN_COMPOSE=Q`) and no third-party effect:
> `dbus-run-session -- kwin_wayland --virtual --xwayland --width 1920
> --height 1080 --no-lockscreen --no-global-shortcuts --no-kactivities
> --exit-with-session ./withdraw`.
>
> Reproducer (C, xcb): create a 640 x 480 window with StructureNotify, map it,
> unmap it, send the synthetic UnmapNotify to the root, flush, then collect
> events for two seconds and report the window's map state and the number of
> MapNotify and UnmapNotify received. Expected: map state Unmapped, one
> UnmapNotify. Actual on 6.6: map state Viewable, no UnmapNotify.

The reproducer is `build/withdraw-repro/withdraw.c` with `run.sh`; its source
goes into the report as an attachment. The second finding of 2e, a
QPointingDevice and an OffscreenQuickView leaked per crashing X11 client on
6.3.6, is not reported, as agreed; it stays suppressed in `autotests/lsan.supp`.

### Proposal prepared for KDE: telling effects when a client makes its `xdg_output` (item 15), 2026-10-03

The lasting fix for item 15, written up for KDE beside 2e's report; filing is
Jens's. The text, for bugs.kde.org, product kwin, component wayland, as a
wishlist entry:

> **Title:** Let an effect learn when a client creates its zxdg_output_v1, as
> OutputInterface::bound does for wl_output
>
> An effect that tells one client a different output mode, through
> `OutputInterface::bound` and the `wl_output` resource it hands over, cannot
> keep that client's `zxdg_output_v1` consistent with it: KWin 6.3, 6.6 and
> master create the client's `xdg_output` in `xdgoutput_v1.cpp`, whose
> `XdgOutputV1Interface` is private, and no signal says a client made one. The
> client then sees a `wl_output.mode` and an `xdg_output` logical size that
> disagree. SDL 3 processes both and keeps both sizes in its mode list, which
> leaves its exclusive-fullscreen choice to chance.
>
> `ClientConnection::setScaleOverride()` scales a client's `xdg_output` but
> not `wl_output.mode`, so it cannot say the same thing in both.
>
> Proposal: a signal on `XdgOutputManagerV1Interface`, carrying the client and
> the new resource, emitted when a client creates its `zxdg_output_v1`, as
> `OutputInterface::bound` is for `wl_output`; or, more generally, a per-client
> mode override that KWin applies to `wl_output.mode` and the `xdg_output`
> logical size together.
>
> Today the effect works around it through libwayland's public API: a
> resource-created listener on the told client, a protocol logger that reads
> the `logical_position` KWin sends on the new object to learn its output, and
> an idle callback that sends the told logical size and `done` after KWin's.
> It works on 6.3.6 and 6.6, but it reads KWin's own traffic to find out what
> KWin could say.

The workaround is `src/plugins/upscale/logicalsize.cpp`, with the session tests
named in [the fix of item 15](#a-defect-this-review-found-in-shipped-code).

## SDL 1.2, 2 and 3 against the effect's levers, 2026-10-11

Jens asked for this review after Quake II RTX (SDL 2 desktop fullscreen) was
refused on pcjensd at scale 1.45, as recorded in the
[FSR slice](slice-fsr1-hdr-vrr.md#round-2-with-the-effect-2026-10-11). Read in
source, nothing run unless stated: SDL `release-2.32.10` (`5d24957`, the
commit Quake II RTX pins), SDL `release-3.4.18` (`829a65d`), SDL 1.2
`release-1.2.15` (`457d4e5`), sdl12-compat `release-1.2.68` (Debian 13's
`libsdl1.2debian`) and `release-1.2.78`, Xwayland 24.1.6 and KWin v6.3.6.
Clones are under `build/hdr-apps/src/`.

**Which driver runs.** SDL 2 tries X11 before Wayland (`SDL_video.c:78-83`),
so an SDL 2 game in a Plasma session uses Xwayland unless
`SDL_VIDEODRIVER=wayland`. SDL 3 prefers Wayland only on a compositor with
`wp_fifo_manager_v1` (`SDL_waylandvideo.c:494-501`); KWin 6.3.6 has none
(`wayland-info` on pcjensd), so SDL 3 games use Xwayland there too.
sdl12-compat runs on SDL 2 and inherits its X11 default. The X11 levers are
therefore the default path for every SDL generation on the target.

**Wayland, SDL 2 and 3, by case.**

| Case | Buffer from | Advertised mode | Fractional scale | Smaller configure |
| --- | --- | --- | --- | --- |
| Exclusive fullscreen with a mode | the mode | reaches it | ignored | destination only |
| Desktop fullscreen, high-DPI | configure × fractional scale, rounded | ignored | follows, live | follows, live |
| Desktop fullscreen, not high-DPI | configure × 1 | ignored | ignored | follows, live |
| Borderless window at display bounds | bounds × scale or × 1 | via bounds only | high-DPI only | resizable only |

SDL rounds `configure × scale` half up (`lroundf`, SDL 2
`SDL_waylandwindow.c:138-140`; SDL 3 `PointToPixel`), so KWin 6.3.6's
fullscreen configure of 2648 × 1490 at 1.45 gives a 3840 × 2161 buffer: one
row past a 2160 output on the unmodified path.

**X11, SDL 2 and 3.** The drawable is the X window size from ConfigureNotify,
live; high-DPI has no effect. Exclusive modes go through RandR
(`XRRSetCrtcConfig`), which Xwayland emulates per client. Resizing the window
and the session proxy's smaller screen both reach it.

**SDL 1.2.** Classic 1.2.15 has no Wayland backend; on X11 it switches modes
through XF86VidMode, which Xwayland 24.1.6 emulates per client with a
viewport, so a 1280 × 720 request already presents a 1280 × 720 buffer. With
no switch it centres the game in a full-size black window. sdl12-compat, what
Debian 13 ships, maps fullscreen to SDL 2 desktop fullscreen and scales the
game's own image into the full window itself (renderer logical size, or an
FBO blitted to the drawable on every swap), except for quirked OpenGL games.
Its drawable follows the X window size per frame, so the X11 resize reaches it.

**Findings and status.**

- Quake II RTX's window was 2648.28 × 1491.03 logical (3840 × 2162). From the
  sources an unmodified SDL 2 window would be 1490 high and 2161 pixels; a
  logical 1491 came from somewhere, possibly the effect's own advertisement.
  Answered the same day by a `WAYLAND_DEBUG=1` run, recorded in the
  [FSR slice](slice-fsr1-hdr-vrr.md#round-2-with-the-effect-2026-10-11): the
  1491 came from KWin. SDL's 2161-row buffer made the window 1490.34 logical,
  and the configure KWin sent at the lowered target scale rounded it up
  (`snapToPixels`, `xdgshellwindow.cpp:726`); it then held at 1.45.
- Coverage refused a window running past the output by rounding. Fixed on
  2026-10-11 in the working tree: `upscaleReachesFarEdge()` and
  `upscaleFrameCovers()`, used by the coverage gate, X11 validation (whose
  frame and destination comparisons were exact) and the smaller-configure
  rung (whose geometry comparison was exact). Jens's principle: whole buffers
  cannot always match a fractional output, and the effect copes with that
  instead of refusing.
- Observed on pcjensd on 2026-10-11, among the
  [unattended runs](slice-fsr1-hdr-vrr.md#round-2-with-the-effect-2026-10-11):
  Quake II RTX through its default X11 path, told 2560 × 1440 as its window
  size, enlarged, pointer input translated. Open, to observe: an SDL 3 game
  through Xwayland, and an sdl12-compat game through X11 resize.
- Not handled, optional: classic SDL 1.2's centred image inside a full-size
  window, which would need the effect to crop a known region.
