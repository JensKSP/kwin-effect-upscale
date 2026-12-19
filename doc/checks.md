<!--
SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Building and checking

These rules say where a build runs, which checks exist and when each one runs,
and what may be reported as passed. They complete the
[repository rules](../AGENTS.md) and bind in the same way. Read them before
building, before running checks or calling anything built, tested or done, and
before touching `.pre-commit-config.yaml`, `.clang-tidy`, `containers/`,
`tools/check-*.py` or a workflow.
[Contributing](../CONTRIBUTING.md#building-and-checking) has the commands for
building the Trixie image and running the main check groups
(`python3 -B tools/run-checks.py --help` lists all of them), and the handbook
describes the [complete check matrix](upscaling.md#build-and-release-pipeline).

## Agents build in the containers

Laid down by Jens, 2026-09-17.

- **Build and check in the containers under `containers/`**, not against
  whatever happens to be installed on the machine the agent runs on.
  `containers/trixie` is the minimum supported environment (KWin 6.3.6),
  `containers/neon-unstable` tracks KWin master. CI builds Trixie for every pull
  request and every push to master that changes more than documentation, and
  leaves KWin master to the nightly, because master is not this repository's
  to keep green; an agent still has to build in both before calling a change
  built.
- A change counts as built once it builds in both containers, with GCC and with
  Clang, warnings as errors.
- **Build natively when the effect has to run.** A container has no session, no
  output and no TV. Runtime checks against KWin's virtual backend happen in the
  container; running the effect in a real session happens in a native build on
  wzpc, and so does acceptance.
- **In-source builds are forbidden.** One build directory beside the sources,
  named `build`, and nothing else: no generated files, no build artefacts, no
  `compile_commands.json`, no editor caches anywhere in the source tree. The
  top-level `CMakeLists.txt` refuses an in-source configure, and `build/` is in
  `.gitignore`.

**Why:** the supported target is the KWin that Debian Trixie ships, not the one
on the machine an agent happens to sit on, and a warning only one of the two
compilers emits is still a warning. Generated files in the tree end up in a
commit sooner or later, and what this repository contains has to be the plugin
and nothing else.

## One configuration defines every check

Laid down by Jens, 2026-09-17.

- **Run both pre-commit stages:** `pre-commit run --all-files` and
  `pre-commit run --all-files --hook-stage pre-push`. The default stage alone
  omits whole-tree checks, strict type checking and regression tests. Inside
  the maintained container, `python3 -B tools/run-checks.py lint` runs both with
  one command, as CI does. Install both hooks once with
  `pre-commit install --hook-type pre-commit --hook-type pre-push`.
- For a change that touches only Markdown files at the top level, under `doc/`
  or under `.github/`, the maintained container also supports
  `python3 -B tools/run-checks.py docs --base <base-commit>`. It verifies the
  changed paths before using native pre-commit file filtering for both stages.
  CI uses this path for proven documentation-only PRs and master pushes; code,
  unknown inputs, nightly, release and manual full runs retain full validation.
- `.pre-commit-config.yaml` is the list of checks, including the heavier ones
  `run-checks.py` starts as manual-stage hooks (render tests, coverage, fuzzing,
  CodeQL). Four checks sit outside it because a hook cannot carry them:
  clang-tidy and the plugin metadata schema need a configured build and run
  from `run-checks.py tidy`; the commit trailer check needs the branch's
  commits and dependency review the pull request's dependency diff, so both run
  only in their workflows. Do not add a linter to CI beyond these, and do not
  add a check that CI cannot run.

### Which check runs when

Four levels, each doing what the one before it could not afford. A check belongs
at the earliest level that can carry it, and moves up only when it cannot.

| Level | What runs | Why there |
| --- | --- | --- |
| commit | formatters and linters, on the changed files | ~1s, and they fix rather than complain |
| push | whole-tree checks and the regression tests | they scale with the repository, not with the commit |
| pull request | both of the above over the whole tree, plus builds with GCC and with Clang that run the render tests, an arm64 GCC build, clang-tidy and the plugin metadata schema, coverage, AddressSanitizer and UBSan with fuzzing, ThreadSanitizer, and a Trixie package built and installed when packaging inputs change; a Markdown-only change gets only the hooks on its changed files, and one that changes nothing else but the hooks' configuration leaves out clang-tidy and the metadata schema | needs a toolchain and KDE Frameworks installed |
| nightly | every package: two Debian-family distributions on two architectures, Fedora, openSUSE, Arch and FreeBSD, each installed and tested afterwards, a build against KWin master, and the test suite on the newest KWin a package ships for (Kubuntu 26.04) | expensive, or a moving target nobody pushing can be blamed for |

- A commit hook that takes noticeable time gets skipped with `--no-verify`, and a
  check that is skipped is not a check. Keep the commit level to what a commit
  can actually break.
- Anything scanning the whole tree - `reuse lint`, the agent leftover rule -
  belongs at push or later. The leftover rule runs at both: the staged files on
  commit, everything on push, because `--no-verify` exists.
- A build against KWin master never gates a pull request. It tracks something
  outside this repository, so its failures are not the author's, and a day is
  soon enough to hear about them.
- Hook versions are pinned. clang-format is pinned to **19** because that is what
  Trixie ships; a different major version formats differently and would put the
  hook, the container and CI at odds.
- clang-tidy is not in the hook. It needs a configured build for its
  `compile_commands.json`, so it runs in the container and in CI as
  `python3 -B tools/run-checks.py tidy`, which configures `build/tidy` and runs
  `run-clang-tidy` over everything under `src/`. Its config is static analysis
  and naming, never formatting; formatting is clang-format's alone.
- That build is configured without the tests. clang-tidy analyses a source once
  for every target that compiles it, and most tests compile the plugin's sources
  again, which by December 2026 made 354 analyses of 73 sources and took CI up
  to 65 minutes. The sources are analysed as they ship. Code that only a test's
  definitions enable is not: in December 2026 that was one line, the version
  text of a settings module without build information. A source under `src/` that
  no target compiles stops the run, because clang-tidy would pass over it in
  silence.
- CI divides the sources between the jobs `tidy-1` and `tidy-2`, by the number
  of analyses each source needs. `TIDY_SHARDS` in `tools/ci_scope.py` names the
  jobs. `run-checks.py tidy` analyses everything at once, and
  `run-checks.py tidy-1` repeats one job.
- A pull request that changes only `.pre-commit-config.yaml`, or that and
  documentation, leaves out both jobs, and with them the plugin metadata schema.
  `tidy_input()` in `tools/ci_scope.py` decides this, and any other file keeps
  the analysis. So does a push to master with such a change, a release and a run
  started by hand or by the weekly hook update. Where anything is built, the
  `Quality gate` refuses a run with one of the two jobs, and outside a pull
  request one with neither. The nightly runs CI itself where the commit's own
  green run went without them.
- The file size limit and its check are described with the
  [code conventions](conventions.md#how-big-a-file-may-get).

### A game that crashes

The sessions `upscale-integration-crash` and `upscale-x11-crash` run a real
game that crashes at a moment each case chooses, and check that the effect
keeps nothing for it afterwards. The game is glmark2 from Debian's source
package, which `tools/prepare-crash-game.py` copies, teaches to crash and
builds; its source never enters this repository. These sessions are registered
only where that build exists, so CI does not run them. Run them before a
release and after any change to what the effect keeps per window or program:

```sh
# In containers/wayland-tests, from the repository root:
apt-get build-dep -y glmark2
mkdir -p build/test-games && (cd build/test-games && apt-get source glmark2)
python3 -B tools/prepare-crash-game.py --source build/test-games/glmark2-2023.01+dfsg
# Then configure the build with -DUPSCALE_CRASH_GAME=$PWD/build/test-games/glmark2-crash
# and run: ctest -R '^upscale-(integration|x11)-crash$'
```

### The conformance machine

A compositor under test needs a DRM render device. On a developer's machine the
only one is the desktop's own GPU, and test compositors on it froze the desktop
on 2026-09-27. So the tests that need KWin's real renderer run in a virtual
machine: KDE's own integration tests with this effect loaded, and the
production test this project adds to them. `tools/conformance-vm.py` makes the
machine from the repository alone:

- Debian's current cloud image, checked against Debian's `SHA512SUMS`, with a
  disk of the machine's own on top of it;
- a seed from `containers/vm-host/user-data.in`, with keys made for this
  machine and no other, so that the first connection already knows the guest's
  host key;
- QEMU under KVM in `containers/vm-host`, which is given `/dev/kvm` and the
  repository and nothing else of the host. The guest loads vgem, on which
  Mesa's llvmpipe draws, and mounts the repository at `/src`.

Everything lives under `build/conformance-vm`. Make a fresh machine for each
release, and run the production test against the tree's effect in it:

```sh
python3 -B tools/conformance-vm.py create        # create --replace for a new one
python3 -B tools/conformance-vm.py load          # the test image into the guest
python3 -B tools/conformance-vm.py prepare-kwin  # KWin's packaged source, its test built
python3 -B tools/conformance-vm.py production    # every case, or the ones named
python3 -B tools/conformance-vm.py stop
```

It needs rootless podman and membership of the `kvm` group, and `load` needs
the images `containers/conformance` and `containers/wayland-tests` build.
`guest` runs a command in the guest, and `test` one in the test image there,
given vgem's nodes and nothing else; `tools/check-wayland-conformance.py`
runs that way for the full comparison of KDE's tests.

### SuperTuxKart in every presentation

The handbook's [hard requirement](upscaling.md#supertuxkart-in-every-presentation-it-offers)
has its command: `tools/check-supertuxkart.py` runs SuperTuxKart in all six
cells, native Wayland and Xwayland, each with OpenGL fullscreen, Vulkan
borderless and Vulkan exclusive, and fails when a cell fails or did not run.
It runs in the conformance machine, in `containers/game-tests`, which adds the
game, Mesa's lavapipe and what compares the pictures to the Wayland test
image; the game draws with llvmpipe or lavapipe on the guest's vgem, at about
two frames a second, which is enough. Run it before every release and after
any change to how the effect asks for a smaller buffer or draws one:

```sh
podman build -t upscale-game-tests:trixie containers/game-tests
python3 -B tools/conformance-vm.py load localhost/upscale-game-tests:trixie
python3 -B tools/conformance-vm.py production     # builds the tree's effect
python3 -B tools/conformance-vm.py test --image localhost/upscale-game-tests:trixie \
    python3 -B tools/check-supertuxkart.py --build build/conformance-vm/effect
```

Each cell's session, its pictures and a report are kept under
`build/conformance-vm/effect/supertuxkart-*`.

### What may touch the plugin folder

- A formatter runs inside `src/plugins/upscale/` only if its output is what KWin
  itself writes. clang-format qualifies, because `.clang-format` is KWin's own
  file. **gersemi does not** and is excluded there: it rewrites KWin's CMake
  style, collapsing source lists onto one line and breaking
  `target_link_libraries(target PRIVATE` apart. Checked against KWin's
  `src/plugins/blur/CMakeLists.txt`, not assumed.
- `.clang-tidy` lives at the top level and nowhere else. KWin has no
  `.clang-tidy`; a config file KWin does not have must not travel upstream with
  the plugin folder. For the same reason every check enabled in it has to agree
  with code KWin already writes — a check that would flag KWin's own effects is
  one we switch off, not a style we adopt.

**Why:** a check nobody can run locally is a check that fails in CI, and a second
list of linters somewhere else is a list that drifts.

## Building for the developer to try is not a release

Laid down by Jens, 2026-09-18.

- **When the point is to put the current state in front of Jens**, build,
  install, and run only the checks that the change itself calls for. A focused
  test of what was touched is welcome; the full suite is not. He is waiting at
  a keyboard, and the minutes it takes are his.
- The full obligation — both pre-commit stages, both containers, both
  compilers, clang-tidy, the whole test suite — belongs to work that is being
  finished: before a commit, before a pull request, and before anything is
  called done. Say which of the two a run was, so that "it passes" is never
  read as more than it is.
- Nothing here weakens the rule to
  [never guess a result](../AGENTS.md#never-guess-a-result). A check that did
  not run is reported as not run, never as passed.
