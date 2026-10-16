<!--
SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
SPDX-License-Identifier: GPL-2.0-or-later
-->

# Building KWin Upscale

[Overview](../README.md) · [Player's guide](user-guide.md) ·
[Build and test in containers](../CONTRIBUTING.md#building-and-checking) ·
[Packaging](#notes-for-packagers)

For a real desktop session, build against the KWin that will load the plugin.
Check the [runtime requirements](user-guide.md#system-requirements) first.
Use the maintained containers for development and CI checks.

## Get the source

```bash
git clone https://github.com/JensKSP/kwin-effect-upscale.git
cd kwin-effect-upscale
```

## Build requirements

The minimum toolchain includes C++23, CMake 3.24, Qt 6.8 and KDE Frameworks
and ECM 6.13. See [debian/control](../debian/control) for the full list.

On Debian and Kubuntu, use `mk-build-deps` from `devscripts` and install
`equivs` to create the dependency package.

```bash
sudo mk-build-deps --install --remove debian/control
```

Other distributions package these dependencies under their own names. Use
[the project's CMake file](../CMakeLists.txt) to check which components to
install. They include `ECM`, `Qt6` (Core, Gui, Widgets, DBus and OpenGL),
`KF6` (Config, CoreAddons, I18n and KCMUtils for the settings module),
`KWin` (kwineffects), `Libdrm` and `XCB` (XCB, RANDR and RES). The X11 session
proxy needs `Xwayland` in `/usr/bin` or `/usr/local/bin` at configure time.
The commands below use Ninja.

With `BUILD_TESTING=ON`, the [session tests](../autotests/sessions.cmake)
also require a C compiler, Qt Test, Python 3, pkg-config, the Wayland client
development files, `wayland-protocols` and `wayland-scanner`. For KWin versions
before 6.7, install the **XCB SHAPE** development files too. To build just the
plugin and its supporting components, add `-DBUILD_TESTING=OFF` to the CMake
configure command.

## Build

```bash
cmake -B build -S . -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build
```

Ninja uses its native parallelism. Set `CMAKE_BUILD_PARALLEL_LEVEL` if a machine
needs a lower job limit.

Keep all build files under `build/`. CMake rejects in-source builds.
Use the Release build above for games. Omitting `-DCMAKE_BUILD_TYPE`
selects a debug build.

## Install

```bash
sudo cmake --install build
```

The default build includes the settings module (`KWIN_BUILD_KCMS=ON`).
The main paths depend on the directories configured by KDEInstallDirs.

```text
<plugindir>/kwin/effects/plugins/upscale.so
<plugindir>/kwin/effects/configs/kwin_upscale_config.so
<confdir>/kwinupscalerc
<libexecdir>/kwin-upscale-x11/Xwayland
<confdir>/plasma-workspace/env/kwin-upscale-x11.sh
```

`kwinupscalerc` holds the effect's own defaults and lands in KDE's
configuration directory, which is `/etc/xdg` for the default `/usr` prefix. A
user's own changes go to a file of the same name in their configuration
directory, which KConfig layers over this one.

The install prefix defaults to the one KDE Frameworks uses. On Debian that is
`/usr`, which is also where Qt and KWin look for plugins.

### Custom install directories

Check the installed paths in `build/install_manifest.txt`. Resolve relative
CMake directories against `CMAKE_INSTALL_PREFIX` to get absolute paths.

Configure the **login environment before Plasma starts**. Plasma
[collects its startup scripts](https://github.com/KDE/plasma-workspace/blob/v6.3.6/startkde/startplasma.cpp#L269)
before it runs them. Changing the search path in a `plasma-workspace/env`
script is already too late for Plasma to discover the new hook in that login.

- Include `<confdir>` in `XDG_CONFIG_DIRS`. This is `KDE_INSTALL_CONFDIR`, the
  directory containing `kwinupscalerc` and the Plasma session hook tree.
  Preserve existing entries. If the variable is unset or empty, retain
  [the default `/etc/xdg`](https://specifications.freedesktop.org/basedir/latest/).
- Include `<plugindir>` in `QT_PLUGIN_PATH` for the session that starts
  `kwin_wayland`. This is `KDE_INSTALL_PLUGINDIR`, the directory immediately
  above `kwin/effects`. Preserve the existing plugin search paths.

For example, if the configuration directory is `/opt/upscale/etc/xdg` and
your login setup reads shell commands before starting Plasma, use

```bash
export XDG_CONFIG_DIRS="/opt/upscale/etc/xdg:${XDG_CONFIG_DIRS:-/etc/xdg}"
```

Log out and back in to pick up the session hook, then
[check that the effect is running](user-guide.md#check-that-the-effect-is-running).

## Reload during development

Close the game and install the new build before running the reload tool.

```bash
python3 -B tools/reload-upscale.py
```

You can add **Reload Upscale** to KDE's application menu and desktop.

```bash
python3 -B tools/reload-upscale.py --install-launcher
```

Keep this checkout at the same path. KDE may ask you to trust the desktop
launcher on its first use. Python 3, `qdbus6` (or `qdbus-qt6`), `qtpaths6`,
`sudo`, and, for the icon, `kdialog` and `pkexec` are required. The installer
also uses `xdg-user-dir`. For a custom installation, append
`--plugin /path/to/kwin/effects/plugins/upscale.so` to either command.

The tool reloads the installed binary and displays its running build identity.
You may need to authenticate to copy and remove a temporary plugin file.
KWin and applications keep running. Find the last successful result in
`build/reload-upscale/latest.log`.

To compare with the effect switched off, unload whichever copy is running:

```bash
python3 -B tools/reload-upscale.py --off
```

Run the tool again without `--off` to switch the effect back on. The temporary
copy cannot be loaded again by its own name, because its file is removed once
KWin has loaded it.

Qt can keep an unloaded library in memory, so the tool loads a copy under
a fresh temporary effect name. The normal settings
page may therefore report Upscale as unloaded, and its Apply button addresses
the normal name. After saving settings, use **Reload Upscale** again. Keep
only one instance running at a time. Temporary discovery files
are removed after loading, so the next login uses the normal installed plugin.
Old libraries can remain in memory until logout. A fresh session is still the
final check for normal installation and settings-page behavior.

Remove `org.kde.upscale.reload.desktop` from your desktop and
`~/.local/share/applications/` to uninstall the launcher (use your
`XDG_DATA_HOME/applications/` directory if customized).

## Uninstall a source build

Review `build/install_manifest.txt` from the exact installation first. Only
proceed if all listed files belong to this source build. Use the distribution
package manager for an installed package.

```bash
sudo xargs -d '\n' rm -v -- < build/install_manifest.txt
```

This command uses GNU xargs. On other systems, remove the reviewed files
individually. Log out and back in to start a fresh session.

## Notes for packagers

- Warnings are errors by default. Disable that for a distribution build with
  `-DCMAKE_COMPILE_WARNING_AS_ERROR=OFF`.
- Stage the install with `DESTDIR=/tmp/stage cmake --install build`.
- The plugin declares the KWin version it was built against, so it must be
  **rebuilt after a KWin upgrade**.
- Debian packages depend on the exact `kwin-common` version they were built
  against, so a KWin upgrade requires a matching rebuild of this package.
- `debian/` is part of the tree and builds a single binary package with
  `dpkg-buildpackage -b`.
- The source format is native, so no orig tarball is required.
- CI installs the build dependencies from `debian/control`
  with `mk-build-deps` on the Debian family, and `tools/distribution-packages.py`
  translates it for the other distributions.
- The build honours `SOURCE_DATE_EPOCH`, which debhelper sets from the changelog,
  so packaged builds remain reproducible. No other part of the build reads the
  wall clock.

| Distribution | Architectures | Binary | Debug symbols | Source |
| --- | --- | --- | --- | --- |
| Debian Trixie | amd64, arm64 | `.deb` | `-dbgsym` | `.dsc` + `.tar.xz` |
| Kubuntu 26.04 LTS | amd64, arm64 | `.deb` | `-dbgsym` `.ddeb` | `.dsc` + `.tar.xz` |
| Fedora | x86_64, aarch64 | `.rpm` | `-debuginfo`, `-debugsource` | `.src.rpm` |
| openSUSE Tumbleweed | x86_64, aarch64 | `.rpm` | `-debuginfo`, `-debugsource` | `.src.rpm` |
| Arch | x86_64 | `.pkg.tar.zst` | `-debug` | `.src.tar.gz` |
| FreeBSD | amd64 | `.pkg` | - | - |

GitHub replaces the tilde before a Debian distribution suffix with a dot in
the asset name. For example, a file with `.trixie` in the version installs
with `~trixie`.

For release tags, version rules and packaging targets, see
[Versions and releases](releases.md). The [release pipeline](upscaling.md#build-test-release)
covers publication, checksums and signing.

## Repository layout

```text
src/plugins/upscale/     the effect, laid out exactly as KWin lays out its own
src/x11proxy/            the X11 session proxy KWin starts in place of Xwayland
src/buildinfo/           the build identity compiled into the effect
autotests/               unit, render and nested-KWin integration tests
cmake/                   stand-ins for KWin's in-tree build macros
containers/              build environments for Trixie, KDE neon unstable,
                         the package builders and the conformance suites
debian/, packaging/      Debian, RPM, Arch and FreeBSD packaging
tools/                   checks, test runners, measurement, packaging and release
.github/                 CI, nightly and release workflows
doc/                     handbook, guides and development process
doc/agents/              temporary implementation documents for coding agents
```

`src/plugins/upscale/` is intended to remain copyable into KWin's own
`src/plugins/` unchanged. Everything specific to building this effect outside
KWin lives elsewhere in the repository.

## Repository checks

Install the hooks in a development checkout to run the same checks locally.

```bash
pipx install pre-commit==4.6.2
pre-commit install --hook-type pre-commit --hook-type pre-push
pre-commit run --all-files
pre-commit run --all-files --hook-stage pre-push
```

In the maintained container, use `python3 -B tools/run-checks.py lint` for
both stages. See [Building and checking](checks.md) for documentation-only
changes, the full check matrix and the real-game test environments.
