<!--
SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Pipeline modules: build, test, release

## Start state

The pipeline works and publishes, but it is composed of workflows that each
carry a whole stage rather than one step, and two of them do the same work with
different tooling.

- `package.yml` builds the Debian and Ubuntu packages and the source archive;
  `distribution-packages.yml` builds the Fedora, openSUSE and Arch packages.
  Both run *environment, build, install into a clean container, upload* with
  their own copy of each step. `package.yml` is called by `ci.yml`,
  `nightly.yml` and `release.yml`; `distribution-packages.yml` by the latter
  two.
- Job names do not say what a job does. The nightly shows `Build / trixie amd64`
  beside `distribution-packages / opensuse amd64`, although both build a
  distribution package.
- The target list exists three times: the matrix in `package.yml`, the matrix
  in `distribution-packages.yml`, and `DISTRIBUTIONS`, `ARCHITECTURES` and
  `DISTRIBUTION_ARCHITECTURES` in `tools/release_assets.py`.
- Every package is built twice and compared, which only the reproducibility
  requirement needs, and each of those two builds runs the test suite again.
- The nightly calls `ci.yml` in full, on a commit whose master push already ran
  it. Measured on nightly run `35516606893`: 126 runner minutes, of which the
  repeated check leg is about 42 (`tidy` 17, `address` 14, the rest ~11) and the
  second package builds about 15.
- FreeBSD builds and runs two tests through `portability.yml` and produces no
  package, although `tools/distribution_packages.py` already translates
  `debian/control` into FreeBSD package names.

## End state

One set of named modules, composed by the three event entry points into the
stages *build, test, release*, with each target built once.

- Composite actions do one thing each: build a container image, run a check
  group, build one package, test one installed package.
- `build-packages.yml` and `test-packages.yml` take a target list as input.
  A pull request passes one target, the nightly and a release pass all of them.
  `package.yml` and `distribution-packages.yml` are gone.
- Job names read `<Verb> <Target> <Object>`, with the calling job supplying the
  stage: `Build / Debian Trixie amd64 Package`, `Test / Fedora arm64 Package`,
  `Release / Nightly Assets`.
- `tools/ci_targets.py` is the only list of targets. It supplies the CI matrix,
  the display labels, the container base images and the release inventory.
- A package is built once. Only Debian is built twice, for the reproducibility
  comparison, and neither of those builds runs the test suite: the tests run
  once, on the installed package.
- FreeBSD produces an installable `pkg` package, built and installed in the same
  virtual machine.
- Publication depends on the test stage, not on the build stage.

## Scope and boundaries

Owns the composition, naming and cost of the GitHub Actions pipeline, the
target table, the FreeBSD package, and the regression coverage for all of it.

Explicitly excluded:

- **What the checks themselves do.** `run-checks.py` and its modes are moved and
  renamed, not rewritten.
- **Which distributions are packaged.** The set is what the handbook's
  [which release of each distribution](../upscaling.md#which-release-of-each-distribution)
  names; this slice does not add or drop one, except for adding FreeBSD as
  instructed.
- **Publication mechanics**: attestation, the checksum manifest and the draft
  comparison stay as the
  [build and release pipeline](slice-build-release-pipeline.md) specified them.
  This slice changes what `publish` depends on, not what it does.
- **Hardware acceptance.** No new acceptance host appears here.

## Dependencies

The [build and release pipeline](slice-build-release-pipeline.md) owns release
gates, attestation and publication; this slice re-wires which jobs those gates
wait for. `debian/control` remains the only build-dependency list, and every
target keeps translating it through `tools/distribution_packages.py`.

## Gates

**Supported scope this can close against:** the reorganised pipeline produces,
for every target in the table, the same deliverables the current one produces,
verified by a nightly run in which each package is built once, installed in a
clean environment of its distribution and tested there, and by the regression
tests over `ci_targets.py` and the release inventory. For FreeBSD: a package
that `pkg add` installs in the build VM and whose effect and configuration
factories load.

**Full acceptance that stays open:** real-device acceptance on anything but
Debian. FreeBSD in particular has no acceptance host and no second
architecture, so its package is a container-grade artefact and the README and
release notes must continue to name it as untested on hardware. This slice
cannot close that gate.

## Approach

1. `tools/ci_targets.py` with one record per target: id, label, package family,
   container, base image, architectures, whether it is built twice, and which
   tests its package receives. `release_assets.py` imports it instead of
   keeping its own lists. Regression test covers both.
2. Composite actions, renamed to their verb: `build-container-image`,
   `run-checks`, and the new `build-package` and `test-package`.
3. `build-packages.yml` and `test-packages.yml` over the target matrix, plus
   the FreeBSD virtual-machine jobs, which cannot share the container steps.
4. Callers updated: `ci.yml` passes one target, `nightly.yml` and `release.yml`
   pass all of them, and `publish` waits for the test stage.
5. No test runs in a package build; the installed package is tested in a clean
   container of its distribution. The suite stays in the pull request checks:
   see the finding below.
6. FreeBSD packaging: a `pkg create` manifest template under
   `packaging/freebsd/`, filled from `debian/control`, installed and probed in
   the same VM.

## Open decisions

- **The nightly's check leg: decided by Jens on 2026-09-29 (item 81),
  implemented the same day.** `tools/ci-conclusion.py` reads the commit's CI
  runs through the API. A finished green run stands for the check leg, and the
  nightly then runs only the instrumented tests with its longer, 600-second
  fuzzing; a commit without a finished run has CI run as before; one whose CI
  failed stops the nightly. Checked against the API on 2026-09-29: `51e56ff`
  passed, `2cbb162` failed, and `d801766`, whose run a later push cancelled,
  is missing. The scheduled nightlies 36847353917 on `312c07c` and
  36991809754 on `3e1245c` found their commit's master CI green and ran only
  the instrumented tests; 37053891266, started by hand before the master CI
  of `3c574c6` had finished, ran CI itself.
- **openSUSE: found and fixed on 2026-09-29 (item 82).** Not a report of
  Jens's but a failure found here: the nightly 35519298024 of 2026-09-20 on
  master, green overall because its rerun passed, failed `opensuse amd64` in
  its first attempt. Building the image, `zypper refresh` got 403 Forbidden
  from `download.opensuse.org` for the Tumbleweed repository metadata and
  exited with 4. openSUSE fetches everything from that one host, and libzypp
  takes an HTTP error from it as final, where apt and dnf try again
  themselves and pacman moves on to another mirror. So each openSUSE step that
  downloads is now tried up to four times, after 30, 60 and 120 seconds: the
  image's `zypper` calls, the clean-distribution test's bootstrap (for every
  target, in `.github/actions/test-package`), and the first installation in
  `tools/test-package.py`, which fetches the dependencies. The retries were
  tested against a command that fails twice and one that always fails, under
  bash and dash; the image built locally with them. The nightly shows them
  under real conditions.
- **neon: the same kind of failure, fixed on 2026-09-29.** The nightly
  36545995686 built and tested both openSUSE packages; its one failure was the
  neon Clang image. `apt-get update` fetched neon's indexes 80 seconds after
  the archive had written a new Release file, got "File has unexpected size ...
  Mirror sync in progress?" for three of them, and failed without trying
  again. The neon image now tries `apt-get update`, the tool installation and
  `mk-build-deps` up to four times, after 30, 60 and 120 seconds. Checked
  under dash with a failing and a passing command; the image itself is rebuilt
  by the next nightly, not here.
- **neon's servers: worked around on 2026-12-28, not yet seen in a hosted run.**
  The nightlies of 2026-12-23 to 2026-12-28 on `e0a92fb` were red with every
  other job green: nine of their twelve neon jobs failed while building the
  image. Six got 403 Forbidden for the registry token from `invent.kde.org`,
  two of them within a minute of the other compiler's job getting one. One timed
  out at `invent-registry.kde.org`, and two got 502 Bad Gateway from
  `archive.neon.kde.org` through all four tries. The retries of 2026-09-29 do
  not outlast that. The job `Get KDE neon unstable's image` now builds the image
  once for both compilers and keeps it for a week as an artifact; where it
  cannot, `tools/kept-image.py` finds the newest one a scheduled nightly kept.
  The image is no longer in the Actions cache, which held 11.2 GB of its 10 GB
  that day, 3.0 GB of it one layer of neon's base. An artifact is not part of
  that limit. There is nothing to fall back on until one scheduled nightly has
  built the image, so the first one still depends on KDE's servers.
- **openSUSE mirrors: fixed on 2026-10-02 (item 97).** The retries above did
  not help when download.opensuse.org sent the arm64 runners all day to
  mirrors with missing or mismatched aarch64 packages: zypper aborts on a
  wrong checksum instead of trying another mirror. The image and the clean
  test's bootstrap now take the repositories from openSUSE's origin,
  downloadcontent.opensuse.org; the retries for an HTTP error stay.

## Progress

Implemented, and exercised by hosted runs: verify-only nightlies first, then on
2026-10-02 nightly 37053891266, which published from master.

**The target table.** `tools/ci_targets.py` holds every target with its label,
family, container, image, architectures, whether it is built twice, whether its
package receives the suite, what a clean image needs bootstrapped and what a
nested session needs. `--targets`, `--architectures`, `--only-virtual-machines`
select a matrix. `tools/release_assets.py` derives `DISTRIBUTIONS`,
`ARCHITECTURES` and `DISTRIBUTION_ARCHITECTURES` from it, and carries FreeBSD's
binary pattern; a target that is built but not published now fails a test
rather than a release.

**One entry point per stage.** `tools/build-package.py <target> <version>` and
`tools/test-package.py <target> <package-or-directory>` dispatch on family, so
no workflow branches on packaging. Under them: `build-deb-package.py` (single
build, `DEB_BUILD_OPTIONS=nocheck`, second build only where the table says
reproducible), `build-recipe-package.py` (RPM, Arch and now FreeBSD through
`pkg create` from a staged install), and the two former install tests merged
into one lifecycle check covering all six package managers.

**Four composite actions**, one job's work each and no policy:
`build-container-image`, `run-checks` (now with `build-only`, which is what a
platform that is built but not tested receives), `build-package`, `test-package`.

**Three stages.** `build-packages.yml` and `test-packages.yml` take a target
list; `ci.yml` passes `trixie`/`amd64`, the nightly and `release.yml` pass
everything. `publish` now depends on the test stage. `package.yml`,
`distribution-packages.yml` and `portability.yml` are deleted;
`instrumentation.yml` became `run-instrumented-tests.yml` and `publish.yml`
became `release-assets.yml`, whose provenance check names itself as the signer
workflow. Jobs read `Build / Debian Trixie amd64 Package`,
`Test / Fedora arm64 Package`, `Release`. `Quality gate` keeps its name,
because branch protection requires it by name; `tools/quality_gate.py` and its
test now expect the two package stages instead of `package-smoke`.

**Stable download names.** A release page carries forty files, and the one a
person installs is not the one with the shortest name. Each installable package
is now published a second time under a name carrying neither the version nor the
distribution's release — `kwin-effect-upscale-debian-amd64.deb`,
`kwin-effect-upscale-freebsd-amd64.pkg` — so a link in the README survives both
of them moving. `ci_targets.download_name()` names them,
`release_assets.write_download_aliases()` creates them after validation and
before the manifest, so the checksums and the attestation cover them like
everything else. The README's new Downloads table links them for the latest
release and for the nightly; `publish-release.py`'s guide gained the FreeBSD row
it was missing.

### Observed results

- `python3 -B -m unittest discover -s tools`: **151 tests, OK.**
- Commit stage, `pre-commit run --all-files` in `containers/trixie`: **passed**,
  after one ruff D401 fix in the FreeBSD recipe code.
- Push stage, `pre-commit run --all-files --hook-stage pre-push` in the same
  container: **exit 0, 27 hooks passed**, after two mypy fixes.
- **The first green run did not mean what it looked like.** `pre-commit
  run --all-files` only sees files Git knows about, and the new tools were still
  untracked, so they were skipped. Staging them first produced four real
  findings in them. Every result below is from a run with the whole change set
  staged.
- One of those mypy findings was a real defect, not a typing complaint:
  `run-integration-test.py` reused the name `installed` for both the
  `--installed` flag and the compositor path `shutil.which` returned, so the
  later assignment always won and `QT_PLUGIN_PATH` was dropped on every run,
  including the check jobs that need it to find their own driver module. The
  compositor path is now `system_compositor`.

### Finding: the suite cannot test an installed effect

The test stage first ran the two session tests against the installed effect.
It cannot: `UpscaleEffect::supported()` requires OpenGL, KWin's virtual backend
needs a DRM device for it and a container has none, so the nested session
composites with QPainter and `isEffectSupported("upscale")` is false.
Established by asking a nested session over D-Bus, where `upscale` is listed
among the known effects, reports `supported: false` and fails to load, while
`upscale_test_driver` in the same session reports `supported: true`. That
module exists for exactly this reason, as its own comment says.

Two attempts before that were wrong for smaller reasons and are recorded so
they are not tried again: the tests name the effect `upscale_test_driver`, not
`upscale`, so pointing them at an installed package finds nothing; and
`DEB_BUILD_OPTIONS=nocheck` makes debhelper pass `-DBUILD_TESTING:BOOL=OFF`,
which drops `autotests/` from the package build entirely, so the probe the
clean-container test needs was never built.

What the test stage does establish is that the package installs into a clean
container of its distribution, that both plugins load with every symbol
resolved, and that it reinstalls, removes and purges. The suite keeps running
in the pull request checks on both architectures, where `run-render-tests.py`
drives it through CTest.

### Established by the nightly of 2026-10-02

Nightly 37053891266 on `3c574c6` passed every job and published. That meets the
supported-scope gate above; the full-acceptance gate stays open.

- **Every target was built once and tested in a clean environment** of its
  distribution: Debian and Kubuntu on amd64 and arm64, Fedora and openSUSE on
  both, Arch, and FreeBSD in its emptied machine. Debian was built twice for
  the reproducibility comparison, as the table says.
- **The FreeBSD path runs.** `pkg create` accepted the snapshot version with
  its `+`: the release carries
  `kwin-effect-upscale-0.4.0+git20261002.3c574c62e2-amd64.pkg`.
- **The stable download names are published.** The release carries them
  beside the versioned files, and all ten Nightly links in the README resolve.
- **Stage cost**, from start to publication 59 minutes, about 292 runner
  minutes. The check leg ran here because the commit's master CI had not
  finished: Trixie clang-tidy 53 minutes, the address sanitizer 22, coverage
  13, Clang 10, the rest under 8. Package builds: Debian amd64 23 and arm64
  18, the source archive 12, Kubuntu 10 each, openSUSE 7 and 5, Arch 7,
  Fedora 7 and 6, FreeBSD 6 with its test; every other install test about a
  minute. KWin master builds 15 and 16 minutes, the Kubuntu checks 14 and 11,
  publication 39 seconds. A scheduled nightly whose commit has a green master
  CI runs the instrumented tests instead of the check leg.

Still not run:

- **The suite against the installed effect.** It cannot run in a container,
  as the finding above says; the suite keeps running in the pull request
  checks.

## Remaining work

- **FreeBSD is tested in the machine that built it, emptied first**, since
  2026-09-29 (item 80 of the open list). `pkg delete -a` removes every package
  but pkg itself, and what comes back is the interpreter the test runs in,
  rsync, which the virtual machine action copies results back with, and the
  package's declared dependencies, read from the file with `pkg query -F` and
  taken by name from the repository; `pkg add`, which the test uses, looks for
  missing dependencies only beside the package file. The verify-only nightly
  36501169792 on `5c117bd` removed 530 packages, installed 325 again, and
  loaded both plugins, reinstalled and removed the package.
- **Debian arm64 built differently twice** in that same nightly: the
  reproducibility comparison failed on arm64 while amd64 built identical
  packages, and arm64 had passed it in the three nightlies before (`f68eab0`,
  `7eac56e`, `1bd904e`). The job discarded both builds and named no file, so
  `tools/build-deb-package.py` now unpacks every differing package from both
  builds and lists the files that differ in the log. The next nightly,
  36503302445 on `d801766`, whose package sources differ from `5c117bd` in
  nothing, built arm64 identically: the difference is intermittent, and the
  listing names the files when it comes back.
- **KWin master failed to link in the verify-only nightly of `3c30b28`**
  (2026-10-08, 37844886172) and of `0e0b334` (2026-10-10, 38035072182), both
  compilers: KDE neon unstable's `libkwin.so.6.8.80` asks for
  `ScreenLocker::KSldApp::lock(ScreenLocker::EstablishLock, int)`, which its
  installed kscreenlocker does not have, so the first test program that links
  libkwin fails before any of this repository's code is in question. neon's
  KWin was built against a newer kscreenlocker than it ships; it is neon's to
  rebuild, and a KWin master break gates nothing here. The next nightly that
  builds says whether it has.
