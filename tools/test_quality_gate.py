# SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exercise publication gating for failed, skipped, cancelled and missing jobs."""

import copy
import json
import unittest
from pathlib import Path

from ci_scope import BUILD_MODES, DOCS_MODES, FULL_MODES
from quality_gate import passed

WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/ci.yml"


def results(
    *, build: bool, packaging: bool, modes: list[str] | None = None
) -> dict[str, dict[str, object]]:
    """Represent GitHub's needs context for one deliberately selected scope."""
    if modes is None:
        modes = FULL_MODES if build else DOCS_MODES
    return {
        "commits": {
            "result": "success",
            "outputs": {
                "build": str(build).lower(),
                "packaging": str(packaging).lower(),
                "modes": json.dumps(modes),
            },
        },
        "checks": {"result": "success", "outputs": dict.fromkeys(modes, "passed")},
        "instrumentation": {"result": "success" if build else "skipped"},
        "arm64": {"result": "success" if build else "skipped"},
        "package": {"result": "success" if packaging else "skipped"},
        "package-test": {"result": "success" if packaging else "skipped"},
    }


class QualityGateTest(unittest.TestCase):
    """A skipped required job must not turn a release green."""

    def test_selected_jobs(self) -> None:
        """Allow only deliberately skipped jobs, never failed or absent checks."""
        for build, packaging in ((True, True), (True, False), (False, False)):
            expected = results(build=build, packaging=packaging)
            self.assertTrue(passed(expected, pull_request=True))
            for job in expected:
                for result in ("failure", "cancelled", "skipped", "success", "", None):
                    with self.subTest(build=build, packaging=packaging, job=job, result=result):
                        actual = copy.deepcopy(expected)
                        if result is None:
                            del actual[job]
                        else:
                            actual[job]["result"] = result
                        self.assertEqual(
                            passed(actual, pull_request=True), result == expected[job]["result"]
                        )

    def test_every_check_job_was_started(self) -> None:
        """A job that was never started cannot fail, so its absence must."""
        for pull_request in (True, False):
            for missing in FULL_MODES:
                with self.subTest(pull_request=pull_request, missing=missing):
                    modes = [mode for mode in FULL_MODES if mode != missing]
                    actual = results(build=True, packaging=False, modes=modes)
                    self.assertFalse(passed(actual, pull_request=pull_request))
            for build, modes in ((True, DOCS_MODES), (False, BUILD_MODES), (False, FULL_MODES)):
                with self.subTest(pull_request=pull_request, build=build, modes=modes):
                    actual = results(build=build, packaging=False, modes=modes)
                    self.assertFalse(passed(actual, pull_request=pull_request))

    def test_only_a_pull_request_leaves_clang_tidy_out(self) -> None:
        """Master, the nightly and a release are never published without it."""
        reduced = results(build=True, packaging=False, modes=BUILD_MODES)
        self.assertTrue(passed(reduced, pull_request=True))
        self.assertFalse(passed(reduced, pull_request=False))

    def test_every_check_job_says_it_passed(self) -> None:
        """GitHub has called a matrix a success whose job no runner ever took."""
        for build, modes in ((True, FULL_MODES), (False, DOCS_MODES)):
            for silent in modes:
                for word in (None, "", "failed"):
                    with self.subTest(silent=silent, word=word):
                        actual = results(build=build, packaging=False)
                        reports = {mode: "passed" for mode in modes if mode != silent}
                        if word is not None:
                            reports[silent] = word
                        actual["checks"]["outputs"] = reports
                        self.assertFalse(passed(actual, pull_request=True))

    def test_the_workflow_passes_every_word_on(self) -> None:
        """A mode without an output of its own could never satisfy the gate."""
        workflow = WORKFLOW.read_text()
        for mode in (*DOCS_MODES, *FULL_MODES):
            self.assertIn(f"      {mode}: ${{{{ steps.passed.outputs.{mode} }}}}\n", workflow)

    def test_missing_or_invalid_scope(self) -> None:
        """A missing scope cannot grant permission to skip the expensive jobs."""
        self.assertFalse(passed({}, pull_request=True))
        docs = json.dumps(DOCS_MODES)
        for outputs in (
            None,
            {},
            {"build": "false", "modes": docs},
            {"build": False, "packaging": "false", "modes": docs},
            {"build": "false", "packaging": "false"},
            {"build": "false", "packaging": "false", "modes": ""},
        ):
            actual = results(build=False, packaging=False)
            actual["commits"]["outputs"] = outputs
            self.assertFalse(passed(actual, pull_request=True))
