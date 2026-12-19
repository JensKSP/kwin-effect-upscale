<!--
SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Slice: Scaling methods

## Status

Opened on 2026-10-29 on Jens's instruction to offer the other scaling methods
as options, so that a user can choose a method and its sharpening globally and
for each game. He decided the scope the same day: the classic filters
(bilinear, bicubic, Lanczos), Snapdragon GSR 1, NVIDIA Image Scaling and xBRZ
join FSR 1 and nearest neighbour. Each method sharpens with its own sharpener
under the existing sharpening switch and strength. The work goes on branch
`scaling/methods`, pull request #40. All six methods are implemented with
their settings, status and rendered-pixel tests, pass in the containers and
in the conformance machine's production run; what remains is the full
acceptance on hardware. See
[progress](#progress-and-remaining-work).

## Start state and evidence

- **Two filters.** `Filter` (`UpscaleSetting::Filter`, `upscaleconfig.kcfg`
  0 to 1, written `FSR` or `Nearest` in `kwinupscalerc`) chooses FSR 1 or
  nearest neighbour, globally and as a sparse per-game override like every
  other preference (`settings.h`).
- **Sharpening drives RCAS alone.** `Sharpening` and `Strength` (0 to 100 %)
  are global and per game. `UpscaleSettings::sharpening()` gives the RCAS
  strength and zero for nearest neighbour, which replicates pixels exactly.
- **The scaler** (`scaler.cpp`) captures the surface at buffer size in the
  destination's encoding: `GL_RGB10_A2` filtered directly for sRGB, gamma 2.2
  and PQ, `GL_RGBA32F` folded into the bounded working encoding
  (`workingcolor.glsl`) for a linear destination. EASU draws to the destination,
  or to an intermediate that RCAS sharpens. Nearest is a plain copy.
- **The picture rules** (`picture.h`) give FSR more than one and at most two
  times, and under Integer exactly two; nearest any factor, one included.
- The handbook's [scaler table](../upscaling.md#scalers) lists the other
  methods as usable or as candidates, with their licences.

## End state

A user chooses one of eight methods on the settings page's Scaling tab, as the
global default and for any game. The sharpening switch and strength apply to
each method through its own sharpener. The status, the heads-up display and
the settings page name the method that drew the picture. A combination a method
cannot honour is refused by name and the window is drawn by KWin.

| Method | Source and licence | Enlarges | Sharpened by | Filter domain |
| --- | --- | --- | --- | --- |
| FSR 1 | AMD reference, MIT (implemented) | more than 1 and at most 2 times; Integer 2 | RCAS after EASU | as implemented |
| Nearest neighbor | own (implemented) | any factor, a whole one of one included | never | copy |
| Bilinear | own, GPL-2.0-or-later | any factor above 1 | RCAS after it | as EASU |
| Bicubic | own, GPL-2.0-or-later | any factor above 1 | RCAS after it | as EASU |
| Lanczos | own, GPL-2.0-or-later | any factor above 1 | RCAS after it | as EASU |
| Snapdragon GSR 1 | Qualcomm reference, BSD-3-Clause | any factor above 1 | its edge sharpness | as EASU, shifted as RCAS is |
| NVIDIA Image Scaling | NVIDIA reference, MIT | more than 1 and at most 2 times per axis; Integer 2 | its own sharpness | its SDR, PQ and linear modes |
| xBRZ | KWin's zoom effect, GPL-2.0-or-later | any factor above 1 | never | decoded for its colour distances |

- **Sharpening.** With the switch off or the strength at zero, a method draws
  unsharpened, and every method with a separate pass skips it, as RCAS does
  today. Otherwise the strength maps onto each sharpener's own range: the RCAS
  lobe as today, GSR's `EdgeSharpness` from 1 (its unsharpened filter) to 2
  (Qualcomm's default), NIS's sharpness from 0 (NVIDIA: "no-sharpening") to 1.
  Nearest and xBRZ never sharpen. The filter's tooltip says so, and the
  sharpening controls stay editable: every value on the global page is a
  default that a game choosing another method takes, which is why that page
  greys nothing out (`UpscaleEffectConfig::updatePreview()`).
- **Integer.** Each method takes the whole factors its range allows. A method
  with an unlimited range takes a whole factor of one as nearest does today,
  and draws that copy unfiltered and unsharpened. The status says so instead of
  naming a filter that did nothing.
- **Storage.** The new values are appended to `UpscaleFilter`, so a stored `0`
  or `1` keeps its meaning. `kwinupscalerc` spells them `Bilinear`, `Bicubic`,
  `Lanczos`, `GSR`, `NIS` and `xBRZ`.

## Supported scope and full acceptance

**Supported scope**, which this slice can close and a release can ship against:
every method draws in the containers' builds against KWin 6.3.6 (Trixie) and
KWin master (neon), with GCC and with Clang, and passes its rendered-pixel tests
on llvmpipe: a constant colour comes through unchanged in each destination
encoding, a pattern lands in its place and orientation, the clipped and
scissored regions and the bars stay untouched, and sharpening rises with its
strength and is a true bypass at zero. The picture rules refuse what a method
cannot do. The settings round trip and the per-game override hold for every
method, and the status names each. The conformance machine's production run
covers one session per kind of pass: classic, GSR, NIS and xBRZ.

**Full acceptance**, which keeps the requirement open until it is met: on wzpc
with Jens at the TV, the methods are compared on identical input
(SuperTuxKart, a pixel-art game for xBRZ, text and a HUD), on HDR PQ and scRGB
outputs and with VRR, and the cost of each method is measured in the A0/A1 form
of the [rendering slice](slice-fsr1-hdr-vrr.md#required-acceptance-matrix).
A method whose HDR picture fails there stays offered only for SDR, and the
status says so.

## Scope and exclusions

In scope: the six new methods, their settings, texts in every shipped language,
status and tests, and the handbook's description of what each method does.

Excluded, each with its reason:

- **A sharpener chosen separately** from the method, such as GSR followed by
  RCAS as gamescope runs it. Jens chose each method's own sharpener.
- **Sharpening at native size** and **supersampling**: the handbook's proposed
  [processing modes](../upscaling.md#processing-modes), each a slice of its own.
- **AMD CAS**: RCAS is the implemented sharpener, and CAS expects linear input.
- **Compute shaders.** KWin's shader abstraction compiles vertex and fragment
  programs, and OpenGL ES 3.0 has no compute stage. NIS is ported to a
  fragment program.
- **Gamescope's modified SGSR**, NIS's NV12 input and its viewport support.

## Dependencies

The colour path, geometry and HDR/VRR acceptance procedure belong to the
[rendering slice](slice-fsr1-hdr-vrr.md); this slice reuses them and adds no
second colour conversion. Obtaining a smaller buffer belongs to
[resolution control](slice-resolution-control.md). The hardware runs need
Jens and the TV, and never run at the same time as container checks.

## Approach

1. **Settings and plumbing.** Extend `UpscaleFilter`, its stored names, the
   `kcfg` bounds, labels and tooltips, and the picture rules for each range.
   Map the sharpening strength for each sharpener. Name the method in the
   status and the heads-up display, with translations.
2. **Classic filters.** One fragment program, its kernel chosen when it is
   compiled: bilinear over two by two texels, Catmull-Rom bicubic over four by
   four, three-lobe Lanczos over six by six. Each fetches texels as EASU does
   and filters inside the picture's own rectangle. Lanczos and bicubic
   overshoot is limited to the bounded working range, which a linear destination
   needs in order to decode at all.
3. **Snapdragon GSR 1.** Qualcomm's single-pass program keeps its licence
   header. Its `textureGather` and its bilinear base tap become texel fetches,
   because the capture is sampled nearest and OpenGL ES 3.0 has no gather. Its
   absolute thresholds, `8/255` for an edge and `23/255` for the largest
   correction, assume a signal that fills zero to one. In the working encoding
   they run in the `2 * value - 1` domain that RCAS uses, for the same reason.
4. **NVIDIA Image Scaling.** `NVScaler` keeps NVIDIA's licence header and
   becomes a fragment program. Each output pixel reads its own six by six luma
   neighbourhood, where the compute shader shared a tile, and derives its four
   edge maps from it. The two coefficient tables, 64 phases of six taps each,
   are loaded as constants. `NVScalerUpdateConfig` becomes a C++ function the
   tests can call. The destination chooses NIS's HDR mode: none for sRGB and
   gamma 2.2, PQ for PQ, and linear for a linear destination, decoded to
   NVIDIA's 80-nit unit.
5. **xBRZ.** KWin's zoom shader keeps its author's header. Its colour
   management, written against KWin master's `colormanagement.glsl`, is
   replaced by the effect's own decode, because KWin 6.3.6 has no such include.
6. **Lifecycle.** A method's programs are compiled when it is first used, so a
   session that never chooses NIS pays nothing for it. A program that fails to
   compile refuses that method by name and draws with KWin, as an unsupported
   colour description does now.
7. The handbook's scaler section, the settings page's tooltips and the
   [third-party notices](../third-party-notices.md) describe what was built.

## Progress and remaining work

- [x] Settings, picture rules, sharpening map, status and translations, for
  the filters implemented so far; each later filter adds its own.
- [x] Bilinear, bicubic and Lanczos, with rendered-pixel tests
  (`render_filter_test.cpp`: a constant colour in all four destination
  encodings with and without RCAS, the corners at a whole and a fractional
  ratio, every pixel against the kernel computed in double precision, a ramp
  reproduced by bilinear and Catmull-Rom, an edge held within its two levels
  and drawn steeper than bilinear, RCAS and clipping). Passed in the Trixie
  container with GCC on OpenGL and OpenGL ES on 2026-10-29.
- [x] Snapdragon GSR 1, with rendered-pixel tests. Qualcomm's shader cannot
  run here as written (it gathers), so `render_method_test.cpp` holds the port
  to what it computes exactly: below the edge vote, its bilinear base tap at
  any strength; past it, one correction for all three channels, never more than
  23/255, and larger with the edge sharpness on a ramp. At a step both
  strengths already reach the range the result is clamped to, so a step shows
  no difference. GSR also joins the constant-colour, corner, sharpening and
  clipping tests of `render_filter_test.cpp`. Passed in the Trixie container
  with GCC on OpenGL and OpenGL ES on 2026-10-29.
- [x] NVIDIA Image Scaling, with rendered-pixel tests. NVIDIA's shader is a
  Vulkan-style compute shader that cannot run here, so `render_method_test.cpp`
  holds the port to NVScaler's arithmetic where it finds no edge: every pixel
  the six-tap filter of luma with NVIDIA's bank, read from the shader's own
  resource, and the bilinear colour moved by the difference, within 2e-5 at
  both strengths. A position exactly on one of the 64 phase boundaries, which
  some pixel always is at a ratio of whole sizes, comes out of the single
  precision interpolation on either side, so both phases are accepted there.
  Past an edge, sharpness raises the total variation and nothing leaves zero to
  one; `NVScalerUpdateConfig`'s values are checked against NVIDIA's numbers.
  NIS also joins the shared tests. Passed in the Trixie container with GCC on
  OpenGL and OpenGL ES on 2026-10-30.
- [x] xBRZ, with rendered-pixel tests: a one-pixel diagonal is redrawn with
  blends between its two colours, never outside them, while pixels three
  source pixels from the line stay their source pixel's; xBRZ also joins the
  constant-colour and corner tests. On OpenGL ES, KWin's own shader draws a
  nearest-neighbour copy at lower precision (0.09998 for 0.1), so the test
  compares with the input rather than with such a copy. Passed in the Trixie
  container with GCC on OpenGL and OpenGL ES on 2026-10-30.
- [x] Builds in both containers with GCC and Clang, both lint stages, tidy.
  On 2026-10-30, at the head of the series: the Trixie suite with GCC and with
  Clang, every `upscale-` test passing, the render tests on OpenGL and OpenGL
  ES; builds against KWin master in the neon container with both compilers;
  clang-tidy; and both lint stages. Tidy found NVIDIA's variable names and a
  metrics function one line over its size, both changed before the push.
- [x] Production run in the conformance machine, one case per kind of pass
  (`kwin_filter_test.cpp`): a fresh machine on 2026-10-30, KWin 6.3.6 from
  Debian's source package, llvmpipe on vgem. All 27 cases passed, among them
  `drawsWithEachKindOfFilter` for Lanczos, GSR, NIS and xBRZ: a fullscreen
  256 × 144 buffer drawn onto 384 × 216, the metrics line naming the filter
  asked for, and the output differing from KWin's own enlargement.
- [x] Handbook, notices and README updated, each with the method that needed
  it: the handbook's scaler table and picture rules, the README's feature
  lists, and Qualcomm's, NVIDIA's and KWin's notices in the shaders,
  `doc/third-party-notices.md` and `debian/copyright`, which the release SBOM
  reads.
- [x] First review of #40, 2026-10-30. The automated review's three findings were
  valid and are fixed: the developer information named RCAS as the sharpener
  for GSR and NIS as well; a frame-time summary named only the last filter
  of a run that a factor of one had partly drawn with nearest neighbour; and
  `prepare-kwin-tests.py` reported success when the registration it rewrites
  was not found. The Trixie suite passed with GCC and Clang (38 tests each),
  the neon builds with both compilers, tidy, and both lint stages.
  The review approved; CI's address job then timed out in
  `upscale-render-filter` on a runner where every render test took twice as
  long as the day before. Its time is llvmpipe compiling every filter's
  programs (75 s under the sanitizers on a normal runner; dropping a third of
  the rows changed nothing without a shader cache), so the test has a 300 s
  bound of its own instead of the runner's default of 120 s.
- [x] Second review of #40 before its merge, 2026-12-19. Found valid and fixed,
  each with a test that fails without the fix where none is said to be missing:
  - In linear light a step near the end of the working encoding is an enormous
    amount of light. GSR's one correction for all channels could take a bright
    channel there, and RCAS a bright pixel, after the classic filters and after
    FSR as it had since before this slice: one pixel of five times reference
    white came out at ten million times. GSR now keeps each channel between the
    four texels around the sample, and RCAS draws nothing brighter than it
    read. Destinations with an encoding of their own are unchanged.
  - NIS's linear mode divided by a luma that a negative channel, or a negative
    texel beside a positive one, can cancel. It divides by the luma of the
    magnitudes the colour was interpolated from, NVIDIA's own number where none
    is negative.
  - NIS at zero sharpening still limited its empty mask, by a luma that
    overshoots below zero beside an edge, and moved the picture by it.
  - One shader the driver refuses stopped the whole effect. Now nearest
    neighbour draws the picture where a program of the chosen filter is missing,
    its own or the one RCAS sharpens it with: KWin has that shader, the size and
    place stay as they were, and the developer information and the log name the
    filter it replaces. Refusing only the windows that chose the filter was
    tried first and dropped, because everything a client had been asked for or
    told then had to be taken back, on Wayland and on X11.
  - A window the effect finds it cannot draw, for its output's colours or a
    failed allocation, kept the smaller size Auto had asked for and stayed in a
    corner of its screen. It gets its size back, is not asked again there, the
    status goes on naming the colours, and the pointer's mapping ends. Moved to
    another output it is asked again: the refusal was kept for the window alone,
    although the handbook said otherwise. There is no test that the mapping ends
    at once, that a failed allocation does the same as unsupported colours, or
    that the status and the log name the filters of the last frame; the fallback
    and its one warning were seen in a session made to refuse FSR.
  - A refusal by a filter's range names the filter, the heads-up display the one
    that is off, and a frame-time summary the samples that were not scaled.
  - The RPM, Arch and FreeBSD packages name BSD-3-Clause, and the README and the
    conventions every licence the shaders have.

  Considered and kept: a client's rounding of half the output, 1919 for 1920,
  fills it, as it has with FSR.

  Run on the resulting code, with #34 and #45 in it: both lint stages; the
  Trixie suite with GCC and with Clang (38 tests each); the builds against KWin
  master with both compilers; tidy on the changed files; the sessions of
  crashing games, on Wayland and on X11; and in the conformance machine the 27
  production cases and SuperTuxKart's six presentations.
- [ ] Full acceptance on wzpc with Jens: image comparison, HDR, VRR, cost.

## Sources

Reviewed on 2026-10-29; citations below name these versions.

- Snapdragon GSR, `sgsr/v1/include/glsl/sgsr1_shader_mobile.frag`, commit
  `d926f074bcb9d714e179f1ce0fcb9ee2eeb5074e`
  (<https://github.com/SnapdragonStudios/snapdragon-gsr>).
- NVIDIA Image Scaling, `NIS/NIS_Scaler.h` and `NIS/NIS_Config.h`, commit
  `35e13ba316c98eeecf16f37eae70ce88019911f6`
  (<https://github.com/NVIDIAGameWorks/NVIDIAImageScaling>). The 1 to 2 times
  range is `NVScalerUpdateConfig`'s check on `kScaleX` and `kScaleY`.
- KWin, `src/plugins/zoom/shaders/upscaler.frag`, commit
  `5b9013c50870c699ee29525e5349c7c1a1a95522`
  (<https://invent.kde.org/plasma/kwin>).
