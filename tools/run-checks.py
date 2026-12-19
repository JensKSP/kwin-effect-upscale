#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Run the configured checks inside a maintained project container."""

import argparse
import hashlib
import os
import re
import shutil
import subprocess
from pathlib import Path

from ci_scope import TIDY_SHARDS, changed_files, scope
from tidy_sources import commands, share

# Written by the maintained Containerfiles from the debian/control they
# installed. Absent outside those images, where there is nothing to compare.
DEPENDENCY_STAMP = Path("/etc/upscale-dependency-stamp")


def verify_container_dependencies(root: Path) -> None:
    """Refuse to check in a container built from a different debian/control.

    A cached image that predates a build dependency does not announce itself.
    It fails much later, in a configure or compile step, as a missing package
    or a missing header, and the message names neither the image nor the
    dependency. Both maintained images have done exactly that. Comparing what
    the image was built from against what the tree now asks for turns that into
    one sentence naming the cause.
    """
    if not DEPENDENCY_STAMP.is_file():
        return
    current = hashlib.sha256((root / "debian" / "control").read_bytes()).hexdigest()
    if DEPENDENCY_STAMP.read_text().split()[0] != current:
        message = (
            "This container was built from a different debian/control, so its "
            "installed build dependencies no longer match the tree. Rebuild it, "
            "for example:\n"
            "    podman build --pull --build-arg DEPENDENCY_EPOCH=$(date -u +%Y-%m-%d) \\\n"
            "        -t upscale-check:trixie -f containers/trixie/Containerfile ."
        )
        raise SystemExit(message)


def run(*command: str) -> None:
    """Stop immediately on a failed build or check."""
    print("+ " + " ".join(command), flush=True)
    subprocess.run(command, check=True)


def hook(name: str, stage: str = "manual") -> None:
    """Use the repository's check definitions without duplicating their commands."""
    run("pre-commit", "run", name, "--all-files", "--hook-stage", stage)


def analyse(mode: str, build: Path) -> None:
    """Run clang-tidy over every source under src/, or over one CI job's share."""
    part = TIDY_SHARDS.index(mode) if mode in TIDY_SHARDS else 0
    parts = len(TIDY_SHARDS) if mode in TIDY_SHARDS else 1
    sources = share(commands(build / "compile_commands.json", Path("src")), part, parts)
    print(f"{mode} analyses {len(sources)} sources", flush=True)
    patterns = [f"^{re.escape(source)}$" for source in sources]
    run("run-clang-tidy", "-p", str(build), "-quiet", *patterns)


def check(mode: str, *, build_only: bool = False) -> None:
    """Run one CI job, retaining its separate build directory and reports.

    build_only stops after the compiler. It is what a platform that is built
    but not tested receives: KWin master, where a break is upstream's and the
    question is whether the effect still compiles against it. Tests run on the
    supported target, where a failure is this repository's to answer for.
    """
    build = Path("build") / mode
    build.mkdir(parents=True, exist_ok=True)
    os.environ["UPSCALE_BUILD_DIR"] = str(build.resolve())
    tidy = mode == "tidy" or mode in TIDY_SHARDS
    definitions = [
        "-DCMAKE_BUILD_TYPE=Debug",
        "-DCMAKE_COMPILE_WARNING_AS_ERROR=ON",
        # clang-tidy analyses a source once for every target that compiles it,
        # and most tests compile the plugin's sources again: 354 analyses of 73
        # files, nearly all of the same code. Without the tests it sees them as
        # they ship, once for the effect and once for its settings module.
        f"-DBUILD_TESTING={'OFF' if tidy else 'ON'}",
        f"-DCMAKE_CXX_COMPILER={'g++' if mode in ('gcc', 'coverage') else 'clang++'}",
    ]
    if shutil.which("ccache"):
        definitions.append("-DCMAKE_CXX_COMPILER_LAUNCHER=ccache")
    if mode == "coverage":
        # A cached workspace must not credit executions from an older test suite.
        for counter in build.rglob("*.gcda"):
            counter.unlink()
        definitions.append("-DUPSCALE_COVERAGE=ON")
    if mode in ("address", "thread"):
        sanitizer = "address,undefined" if mode == "address" else "thread"
        definitions.append(f"-DUPSCALE_SANITIZER={sanitizer}")
        definitions.append(f"-DUPSCALE_FUZZING={'ON' if mode == 'address' else 'OFF'}")
    run("cmake", "-S", ".", "-B", str(build), "-G", "Ninja", *definitions)
    # Ninja schedules the build; CMAKE_BUILD_PARALLEL_LEVEL remains an override.
    run("cmake", "--build", str(build))
    if build_only:
        return
    if tidy:
        analyse(mode, build)
        run("python3", "-B", "tools/check-plugin-metadata.py")
        return
    hook("upscale-render-tests")
    if mode == "coverage":
        hook("upscale-coverage")
    elif mode == "address":
        hook("upscale-fuzz")
    elif mode in ("gcc", "clang"):
        os.environ["DESTDIR"] = str((build / "stage").resolve())
        run("cmake", "--install", str(build))
        del os.environ["DESTDIR"]
        require_notices(build / "stage")


def require_notices(stage: Path) -> None:
    """Fail an installation that left out the third-party notices.

    MIT asks for AMD's notice to go with every copy of the FSR 1 shaders, and
    every installation carries them, with or without the settings module.
    """
    if not list(stage.rglob("kwin-effect-upscale/third-party-notices.md")):
        message = f"the installation under {stage} has no third-party notices"
        raise SystemExit(message)


def main() -> None:
    """Provide a complete local run and the same individually selectable CI jobs."""
    modes = ("lint", "gcc", "clang", "tidy", "coverage", "address", "thread")
    parser = argparse.ArgumentParser(description=__doc__)
    selectable = (*modes, *TIDY_SHARDS, "docs", "codeql", "all")
    parser.add_argument("mode", choices=selectable, default="all", nargs="?")
    parser.add_argument("--base", default=os.environ.get("UPSCALE_CHECK_BASE", ""))
    parser.add_argument(
        "--build-only",
        action="store_true",
        help="compile and stop, for a platform that is built but not tested",
    )
    arguments = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    os.chdir(root)
    verify_container_dependencies(root)
    # Scope Git ownership trust to this process tree, not a user's global config.
    index = int(os.environ.get("GIT_CONFIG_COUNT", "0"))
    os.environ.update(
        {
            "GIT_CONFIG_COUNT": str(index + 1),
            f"GIT_CONFIG_KEY_{index}": "safe.directory",
            f"GIT_CONFIG_VALUE_{index}": str(root),
            "PRE_COMMIT_HOME": str(root / "build/pre-commit"),
            "CCACHE_DIR": str(root / "build/ccache"),
            "PYTHONDONTWRITEBYTECODE": "1",
            "TMPDIR": str(root / "build/tmp"),
        }
    )
    Path(os.environ["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    for mode in modes if arguments.mode == "all" else (arguments.mode,):
        if mode == "codeql":
            # Through the same check definition as every other analysis here.
            hook("upscale-codeql")
        elif mode in ("lint", "docs"):
            selection = ["--all-files"]
            if mode == "docs":
                paths = changed_files(arguments.base)
                if scope(paths, pull_request=True)["build"] != "false":
                    message = "Documentation checks require a nonempty documentation-only diff"
                    raise ValueError(message)
                # Prefix paths so a filename beginning with '-' is never an option.
                selection = ["--files", *(f"./{path}" for path in paths)]
            run("pre-commit", "run", *selection, "--show-diff-on-failure")
            run("pre-commit", "run", *selection, "--hook-stage", "pre-push")
        else:
            check(mode, build_only=arguments.build_only)


if __name__ == "__main__":
    main()
