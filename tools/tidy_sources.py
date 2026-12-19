# SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
# SPDX-License-Identifier: GPL-2.0-or-later
"""List the sources clang-tidy analyses and divide them between CI jobs."""

import json
from collections import Counter
from collections.abc import Mapping
from pathlib import Path

# Built only where no /proc describes another process, so never in the Linux
# containers that run the analysis; see src/x11proxy/CMakeLists.txt.
NOT_BUILT_HERE = frozenset({"x11proxy/identity_unsupported.cpp"})


def commands(database: Path, directory: Path) -> Counter[str]:
    """Count the compile commands of every source below a directory.

    clang-tidy only sees what the compile database names and says nothing about
    a file that is not in it, so a source without a command is an error here.
    """
    directory = directory.resolve()
    sources = {str(source) for source in directory.rglob("*.cpp")}
    excused = {str(directory / name) for name in NOT_BUILT_HERE}
    recorded = Counter(entry["file"] for entry in json.loads(database.read_text()))
    if missing := sorted(sources - recorded.keys() - excused):
        message = "clang-tidy would not analyse these sources, which no target compiles:\n"
        raise SystemExit(message + "\n".join(missing))
    return Counter({source: recorded[source] for source in sources & recorded.keys()})


def share(sources: Mapping[str, int], part: int, parts: int) -> list[str]:
    """Return one of several shares that together hold every source exactly once.

    clang-tidy takes about as long for one command as for another, so each
    source goes to the share with the fewest commands so far. Every job computes
    the same division from the same build.
    """
    shares: list[list[str]] = [[] for _ in range(parts)]
    loads = [0] * parts
    for source in sorted(sources, key=lambda name: (-sources[name], name)):
        lightest = loads.index(min(loads))
        shares[lightest].append(source)
        loads[lightest] += sources[source]
    return sorted(shares[part])
