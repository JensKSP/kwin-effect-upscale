<!--
SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Versions and releases

These rules say how a build names itself and how a release is made. They
complete the [repository rules](../AGENTS.md) and bind in the same way. Read
them before touching the version, `cmake/GenerateBuildInfo.cmake`, `debian/`,
packaging or a release workflow, and before making a release. The handbook
names the [supported KWin and distribution releases](upscaling.md#versions)
and describes the [pipeline that builds, tests and publishes](upscaling.md#build-test-release).

## Versions name a commit

Laid down by Jens, 2026-09-17.

- **The version is declared once**, in `project(... VERSION ...)` in the
  top-level `CMakeLists.txt`, set up the KDE way with `ecm_setup_version`. A
  release tag, `debian/changelog` and that number have to agree; the release
  workflow refuses the release when they do not.
- A build away from a release tag calls itself
  `<version>+git<commit date>.<short hash>`, for example
  `0.2.0+git20260927.5dae437318`, with `-dirty` appended when the tree
  had uncommitted changes. That is the Debian ordering for a snapshot taken
  after a release, and the package and the binary carry the same string.
- Branch, commit and build date are compiled in by
  `cmake/GenerateBuildInfo.cmake`, which runs **at build time**, not at
  configure time, so a binary names the commit it was built from rather than the
  one that was checked out when cmake last ran.
- **Run the generator on every build invocation**, including builds without
  source changes and direct builds of the effect or settings target. Recompute
  the revision, ref and timestamp each time; do not reuse a wall-clock timestamp
  just because the sources are unchanged. `SOURCE_DATE_EPOCH` still controls
  reproducible timestamps. Replace the generated file only when its content
  differs.
- **Build information never goes in a header.** It is one generated `.cpp` in the
  build directory, declared by a hand-written header that never changes, so a new
  commit costs one recompiled translation unit and a link. Putting the hash in a
  header would drag every source that includes it through the compiler on every
  commit. Measured, not assumed.
- Keep changing values out of embedded plugin metadata and resource inputs as
  well, so they do not retrigger Qt's metadata/resource generation. When values
  change, compile only the small build-information unit and link the affected
  binaries; verify this with incremental build output.
- The generated source lives in the build directory and is never committed.
- Dates come from `string(TIMESTAMP)`, which honours `SOURCE_DATE_EPOCH`. Nothing
  reaches for the wall clock any other way, because a packaged build has to stay
  reproducible.
- The plugin prints its build information once when KWin loads it, so a journal
  from a session always names the build that ran in it.

## Releases are tags

- **Pushing a tag `v<version>` is the whole release procedure.** The workflow
  builds the packages and the source tarball and publishes them. Nothing is
  uploaded by hand, and a release is never made from a working tree.
- `nightly` is one rolling pre-release, rebuilt from master only when master
  moved. Its tag is deleted and recreated each time; do not point anything at it
  that needs a stable URL for a fixed build.
- **An older nightly never replaces a newer one.** A run that is started again
  keeps the commit it had. The publisher refuses it unless the published nightly
  was built from the same commit or an ancestor. In a run that publishes, the
  `version` job asks before the packages are built, but its token does not see
  drafts. Where only some jobs are started again and it is not among them, the
  publisher alone decides.
  Where neither commit is the older one, as after a rewritten `master`, the run
  fails until a person deletes the nightly's release. That decision is never the
  workflow's.
- **A merge that changes a workflow file stops a release that is still being
  built.** GitHub refuses to publish a commit that holds a file under
  `.github/workflows/` which the default branch lacks or has changed, unless the
  token may change workflows, and a workflow's own token never may. The
  publisher then names the files and stops. A tagged release has to be published
  with a token that has that permission. A published nightly stays until the
  next run replaces it, with one exception: the old nightly has to be deleted
  before the new one can take its tag, and a merge in that moment leaves the new
  one as a draft. The failed run prints the command that publishes it, which
  then needs such a token too.
- Packages are built for amd64 and arm64 on Debian Trixie, Kubuntu 26.04 LTS,
  Fedora 43 and openSUSE Tumbleweed, and for amd64 alone on Arch and on
  FreeBSD 15.1; `tools/ci_targets.py` is the list. Support the current
  releases: an interim Ubuntu release is supported for nine months, so
  packaging for one that is already out of support ships something nobody can
  update.
  A KWin effect is built against the KWin it will be loaded into, so a package is
  only valid for the distribution it was built on.
- **Build dependencies are listed in `debian/control` and nowhere else.** CI
  installs them from that file with `mk-build-deps` on the Debian family, and
  `tools/distribution-packages.py` translates the same file for Fedora,
  openSUSE, Arch and FreeBSD. A second list is how a build passes on Debian
  and fails on Ubuntu, which is exactly what happened: Debian's `kwin-dev`
  pulls `libdrm-dev` in and Ubuntu's does not.
