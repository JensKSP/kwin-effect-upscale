# SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Require successful supported-platform jobs before a candidate can publish."""

import json
import os

from ci_scope import BUILD_MODES, DOCS_MODES, FULL_MODES


def complete(
    selected: dict[str, object], reports: dict[str, object], *, pull_request: bool
) -> bool:
    """Require a whole set of check jobs, and word from each of them that it passed.

    GitHub folds the results of these jobs into one. It cannot say that a job
    which should have been among them was never selected, and it has reported
    success although no runner ever took one of them:
    https://github.com/orgs/community/discussions/211624
    Only a pull request may go without clang-tidy, and then without either job.
    """
    allowed = [DOCS_MODES]
    if selected.get("build") == "true":
        allowed = [FULL_MODES, BUILD_MODES] if pull_request else [FULL_MODES]
    for modes in allowed:
        if selected.get("modes") == json.dumps(modes):
            return all(reports.get(mode) == "passed" for mode in modes)
    return False


def passed(results: dict[str, dict[str, object]], *, pull_request: bool) -> bool:
    """Accept only successes and skips explicitly selected by the scope job."""
    if any(results.get(name, {}).get("result") != "success" for name in ("commits", "checks")):
        return False
    outputs = results["commits"].get("outputs")
    reports = results["checks"].get("outputs")
    if not isinstance(outputs, dict) or not isinstance(reports, dict):
        return False
    if not complete(outputs, reports, pull_request=pull_request):
        return False
    # arm64 follows the build flag: a documentation-only change has nothing to
    # compile on either architecture, and anything else has to compile on both.
    for flag, job in (
        ("build", "instrumentation"),
        ("build", "arm64"),
        ("packaging", "package"),
        ("packaging", "package-test"),
    ):
        if outputs.get(flag) not in ("true", "false"):
            return False
        expected = "success" if outputs[flag] == "true" else "skipped"
        if results.get(job, {}).get("result") != expected:
            return False
    return True


if __name__ == "__main__":
    jobs = json.loads(os.environ["RESULTS"])
    if not passed(jobs, pull_request=os.environ["GITHUB_EVENT_NAME"] == "pull_request"):
        message = f"Required quality checks did not pass: {jobs}"
        raise SystemExit(message)
