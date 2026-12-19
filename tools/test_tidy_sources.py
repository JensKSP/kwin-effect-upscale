# SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Check that no source is lost when clang-tidy's work is divided."""

import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from tidy_sources import NOT_BUILT_HERE, commands, share

ROOT = Path(__file__).resolve().parents[1]


class CommandsTest(unittest.TestCase):
    """Every source has to be in the compile database clang-tidy reads."""

    def setUp(self) -> None:
        """Create two sources, one of them in a subdirectory."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.sources = [self.root / "src/one.cpp", self.root / "src/below/two.cpp"]
        for source in self.sources:
            source.parent.mkdir(parents=True, exist_ok=True)
            source.touch()

    def record(self, *files: Path) -> Path:
        """Write a compile database with one command for each file named."""
        database = self.root / "compile_commands.json"
        database.write_text(json.dumps([{"file": str(file)} for file in files]))
        return database

    def test_counts_only_the_directory(self) -> None:
        """Count repeated commands, and leave generated and test sources out."""
        one, two = self.sources
        database = self.record(one, two, one, self.root / "build/generated.cpp")
        self.assertEqual(commands(database, self.root / "src"), {str(one): 2, str(two): 1})

    def test_source_without_a_command(self) -> None:
        """A source no target compiles would go unanalysed without a word."""
        database = self.record(self.sources[0])
        with self.assertRaisesRegex(SystemExit, "two.cpp"):
            commands(database, self.root / "src")

    def test_an_exception_excuses_only_an_absent_command(self) -> None:
        """Where a target does compile such a source, it is analysed like any other."""
        excused = self.root / "src" / next(iter(NOT_BUILT_HERE))
        excused.parent.mkdir(parents=True)
        excused.touch()
        source_directory = self.root / "src"
        self.assertNotIn(str(excused), commands(self.record(*self.sources), source_directory))
        self.assertIn(str(excused), commands(self.record(*self.sources, excused), source_directory))

    def test_the_exceptions_exist(self) -> None:
        """An exception outlives the file it was made for only by mistake."""
        for name in NOT_BUILT_HERE:
            self.assertTrue((ROOT / "src" / name).is_file(), name)


class ShareTest(unittest.TestCase):
    """The shares together are the whole, whatever their number."""

    def test_every_source_exactly_once(self) -> None:
        """Nothing is analysed twice or forgotten."""
        sources = {f"{number}.cpp": 1 + number % 3 for number in range(73)}
        for parts in (1, 2, 3, 80):
            with self.subTest(parts=parts):
                found = Counter(
                    source for part in range(parts) for source in share(sources, part, parts)
                )
                self.assertEqual(found, Counter(sources.keys()))

    def test_balanced_by_commands(self) -> None:
        """A source with many commands counts for as many sources with one."""
        sources = {"many.cpp": 4, "a.cpp": 1, "b.cpp": 1, "c.cpp": 1, "d.cpp": 1}
        self.assertEqual(share(sources, 0, 2), ["many.cpp"])
        self.assertEqual(share(sources, 1, 2), ["a.cpp", "b.cpp", "c.cpp", "d.cpp"])


if __name__ == "__main__":
    unittest.main()
