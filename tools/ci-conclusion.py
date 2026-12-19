#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Say whether a commit's own CI run finished, and how, for the nightly.

    ci-conclusion.py <owner/repository> <commit>

Prints `state=passed`, `state=missing` or `state=failed` for GITHUB_OUTPUT. The
nightly builds a commit whose push, or pull request, already ran CI; running it
again cost a third of the nightly (decided by Jens on 2026-09-29). A run that
finished counts; one still going or cancelled does not, so the nightly then
runs CI itself rather than trust something unfinished. Nor does a green run
that ci_scope.py let go without clang-tidy, for documentation or for the hooks.
The token is read from GH_TOKEN, as the gh command line reads it.
"""

from __future__ import annotations

import json
import subprocess
import sys
from typing import Any

from ci_scope import TIDY_SHARDS

# A run with one of these conclusions said nothing about the commit.
UNDECIDED = {"cancelled", "skipped", "stale", "neutral", ""}


def state(runs: list[dict[str, Any]]) -> str:
    """Say what the newest finished CI run of a commit concluded."""
    finished = [
        run
        for run in runs
        if run.get("status") == "completed" and run.get("conclusion", "") not in UNDECIDED
    ]
    if not finished:
        return "missing"
    newest = max(finished, key=lambda run: run.get("created_at", ""))
    return "passed" if newest["conclusion"] == "success" else "failed"


def ask(path: str) -> dict[str, Any]:
    """Read from GitHub's API. What is asked for here is well within one page."""
    try:
        answer = subprocess.run(
            ["gh", "api", path],
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
    except subprocess.TimeoutExpired as error:
        message = f"GitHub did not answer {path}: the API request timed out"
        raise RuntimeError(message) from error
    if answer.returncode:
        message = f"GitHub did not answer {path}: {answer.stderr.strip()}"
        raise RuntimeError(message)
    page: dict[str, Any] = json.loads(answer.stdout)
    return page


def ran_clang_tidy(repository: str, run: dict[str, Any]) -> bool:
    """Say whether a run had every clang-tidy job, which only a complete one has."""
    jobs = ask(f"repos/{repository}/actions/runs/{run['id']}/jobs?per_page=100")["jobs"]
    return all(any(f"({shard})" in job["name"] for job in jobs) for shard in TIDY_SHARDS)


def runs_of(repository: str, commit: str) -> list[dict[str, Any]]:
    """List a commit's CI runs, without the green ones that were not complete."""
    runs = ask(f"repos/{repository}/actions/workflows/ci.yml/runs?head_sha={commit}&per_page=100")
    return [
        run
        for run in runs["workflow_runs"]
        if run["conclusion"] != "success" or ran_clang_tidy(repository, run)
    ]


def main(argv: list[str]) -> int:
    """Print the commit's CI state, and fail where its CI failed."""
    if len(argv) != 2:  # noqa: PLR2004
        print(__doc__, file=sys.stderr)
        return 2
    found = state(runs_of(argv[0], argv[1]))
    print(f"state={found}")
    return 1 if found == "failed" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
