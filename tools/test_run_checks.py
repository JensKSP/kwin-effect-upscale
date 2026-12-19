# SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Regression tests for the container dependency stamp and the clang-tidy modes."""

import contextlib
import hashlib
import json
import os
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ci_scope import TIDY_SHARDS

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = runpy.run_path(str(Path(__file__).with_name("run-checks.py")))
VERIFY = SCRIPT["verify_container_dependencies"]

CONTAINERFILES = ("trixie", "neon-unstable", "package")


class DependencyStampTest(unittest.TestCase):
    """A cached image that predates a build dependency must say so itself."""

    def stamp(self, directory: Path, contents: str | None) -> None:
        """Point the check at a stamp this test controls, or at none at all."""
        path = directory / "upscale-dependency-stamp"
        if contents is not None:
            path.write_text(contents)
        VERIFY.__globals__["DEPENDENCY_STAMP"] = path

    def test_absent_stamp_is_not_a_container(self) -> None:
        """Outside the maintained images there is nothing to compare against."""
        with tempfile.TemporaryDirectory() as directory:
            self.stamp(Path(directory), None)
            VERIFY(ROOT)

    def test_matching_stamp_passes(self) -> None:
        """An image built from this debian/control runs the checks."""
        digest = hashlib.sha256((ROOT / "debian" / "control").read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            # sha256sum writes the digest, two spaces and the file name.
            self.stamp(Path(directory), f"{digest}  /tmp/upscale-debian-control\n")
            VERIFY(ROOT)

    def test_stale_stamp_names_the_cause_and_the_remedy(self) -> None:
        """The message has to name the image, not a missing header much later."""
        with tempfile.TemporaryDirectory() as directory:
            self.stamp(Path(directory), f"{'0' * 64}  /tmp/upscale-debian-control\n")
            with self.assertRaises(SystemExit) as failure:
                VERIFY(ROOT)
        message = str(failure.exception)
        self.assertIn("debian/control", message)
        self.assertIn("podman build", message)

    def test_every_maintained_image_writes_the_stamp(self) -> None:
        """An image without a stamp would silently opt out of the check."""
        for name in CONTAINERFILES:
            with self.subTest(container=name):
                text = (ROOT / "containers" / name / "Containerfile").read_text()
                self.assertIn("/etc/upscale-dependency-stamp", text)


class TidyTest(unittest.TestCase):
    """The modes that run clang-tidy give it the sources, without the tests' copies."""

    def commands(self, mode: str) -> list[tuple[str, ...]]:
        """Collect what a mode would run on a tree of five sources."""
        ran: list[tuple[str, ...]] = []
        with tempfile.TemporaryDirectory() as directory, contextlib.chdir(directory):
            sources = [Path("src").resolve() / f"{name}.cpp" for name in "abcde"]
            database = Path("build", mode, "compile_commands.json")
            for path in (*sources, database):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            database.write_text(json.dumps([{"file": str(source)} for source in sources]))
            with (
                patch.dict(os.environ),
                patch.dict(
                    SCRIPT["check"].__globals__,
                    run=lambda *command: ran.append(command),
                    require_notices=lambda _stage: None,
                ),
            ):
                SCRIPT["check"](mode)
        return ran

    def analysed(self, mode: str) -> list[str]:
        """Name the sources a mode hands to run-clang-tidy."""
        (command,) = [command for command in self.commands(mode) if command[0] == "run-clang-tidy"]
        self.assertEqual(command[1:4], ("-p", f"build/{mode}", "-quiet"))
        for pattern in command[4:]:
            self.assertRegex(pattern, r"^\^/.*/src/[a-e]\\\.cpp\$$")
        return sorted(Path(pattern).name.replace("\\.cpp$", "") for pattern in command[4:])

    def test_shards_make_the_whole(self) -> None:
        """Every source is analysed by `tidy`, and by exactly one of the CI jobs."""
        self.assertEqual(self.analysed("tidy"), list("abcde"))
        shards = [self.analysed(mode) for mode in TIDY_SHARDS]
        self.assertTrue(all(shards))
        self.assertEqual(sorted(source for shard in shards for source in shard), list("abcde"))

    def test_only_the_analysis_goes_without_tests(self) -> None:
        """The other modes build the tests they run."""
        for mode, testing in (("gcc", "ON"), *((mode, "OFF") for mode in ("tidy", *TIDY_SHARDS))):
            with self.subTest(mode=mode):
                configure = self.commands(mode)[0]
                self.assertEqual(configure[0], "cmake")
                self.assertIn(f"-DBUILD_TESTING={testing}", configure)


if __name__ == "__main__":
    unittest.main()
