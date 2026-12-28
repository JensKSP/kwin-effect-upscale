#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Find the newest container image an earlier nightly kept, for one that could not build it.

    kept-image.py <owner/repository> <artifact name>

Prints `artifact=<id>`, `run=<id>` and `day=<date>` for GITHUB_OUTPUT: the
artifact that holds the image, the run it belongs to, and the day it was
uploaded. Fails where none is kept. How old an image may be is the artifact's
retention, which nightly.yml sets, because GitHub no longer hands out an expired
one.

The nightly runs what is in the image, and any workflow run can upload an
artifact of the same name, a pull request's included. So an image counts only
where a scheduled nightly made it: GitHub runs the schedule on the default
branch alone, while a run started by hand can come from any branch, or from a
tag that is called master. The image's own date decides which is the newest, not
its run's: a run started again keeps its date and uploads a new image. The token
is read from GH_TOKEN.
"""

from __future__ import annotations

import itertools
import sys
from typing import Any

from github_api import ask

# The most artifacts GitHub lists on one page.
PAGE = 100


def uploaded(repository: str, name: str) -> list[dict[str, Any]]:
    """List every artifact of that name GitHub still has, the newest first."""
    found: list[dict[str, Any]] = []
    for page in itertools.count(1):
        listed = ask(
            f"repos/{repository}/actions/artifacts?name={name}&per_page={PAGE}&page={page}"
        )["artifacts"]
        found += [artifact for artifact in listed if not artifact["expired"]]
        if len(listed) < PAGE:
            break
    return sorted(found, key=lambda artifact: artifact["created_at"], reverse=True)


def scheduled(repository: str, artifact: dict[str, Any]) -> bool:
    """Say whether a scheduled nightly of this repository uploaded an artifact."""
    source = artifact["workflow_run"]
    if (
        not source
        or source["head_branch"] != "master"
        or source["head_repository_id"] != source["repository_id"]
    ):
        return False
    run = ask(f"repos/{repository}/actions/runs/{source['id']}")
    # GitHub documents the path with the ref it was read from behind an @.
    workflow = run["path"].partition("@")[0]
    return (workflow, run["event"]) == (".github/workflows/nightly.yml", "schedule")


def main(argv: list[str]) -> int:
    """Print where the image is, or say that there is none."""
    if len(argv) != 2:  # noqa: PLR2004
        print(__doc__, file=sys.stderr)
        return 2
    repository, name = argv
    for artifact in uploaded(repository, name):
        if scheduled(repository, artifact):
            print(f"artifact={artifact['id']}")
            print(f"run={artifact['workflow_run']['id']}")
            print(f"day={artifact['created_at'][:10]}")
            return 0
    print(f"No scheduled nightly kept an image as {name}.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
