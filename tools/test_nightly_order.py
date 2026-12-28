# SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Run the nightly's decision whether to build, in a Git repository of its own."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml
from git_fixture import without_repository
from nightly_order import nightly_release, reason_to_keep

TOOLS = Path(__file__).resolve().parent
WORKFLOW = TOOLS.parent / ".github/workflows/nightly.yml"

# Answers what nightly_order.py asks from the fixture's own history.
GITHUB = f"""#!{sys.executable}
import json, os, subprocess, sys
path = sys.argv[2]
def git(*arguments):
    command = ["git", *arguments]
    return subprocess.run(command, capture_output=True, text=True, check=False)
if os.environ["TEST_PUBLISHED"] == "unanswered":
    sys.exit("gh: Bad Gateway (HTTP 502)")
if path.endswith("/releases"):
    if os.environ["TEST_PUBLISHED"]:
        target = os.environ["TEST_PUBLISHED"].replace("nameless", "")
        print(json.dumps(["nightly", False, 7, target]))
else:
    base, head = path.rpartition("/")[2].split("...")
    if git("merge-base", base, head).returncode:
        sys.exit(f"gh: No common ancestor between {{base}} and {{head}}. (HTTP 404)")
    if base == head:
        print("identical")
    elif git("merge-base", "--is-ancestor", base, head).returncode == 0:
        print("ahead")
    elif git("merge-base", "--is-ancestor", head, base).returncode == 0:
        print("behind")
    else:
        print("diverged")
"""


class BuildDecisionTest(unittest.TestCase):
    """The step of the workflow itself runs here, not a copy of it."""

    def setUp(self) -> None:
        """Make three commits on master, one beside them and one without a parent."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.environment = {
            **without_repository(dict(os.environ)),
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_SYSTEM": os.devnull,
            **{
                f"GIT_{role}_{field}": value
                for role in ("AUTHOR", "COMMITTER")
                for field, value in (("NAME", "Tester"), ("EMAIL", "tester@example.org"))
            },
        }
        binary = self.root / "bin/gh"
        binary.parent.mkdir()
        binary.write_text(GITHUB)
        binary.chmod(0o755)
        self.checkout = self.root / "checkout"
        self.checkout.mkdir()
        (self.checkout / "tools").symlink_to(TOOLS)
        project = "project(kwin-effect-upscale VERSION 0.1.0)\n"
        (self.checkout / "CMakeLists.txt").write_text(project)
        self.git("init", "--quiet", "--initial-branch=master")
        self.older, self.middle, self.newest = (self.commit(name) for name in ("1", "2", "3"))
        self.git("checkout", "--quiet", "--detach", self.older)
        self.elsewhere = self.commit("elsewhere")
        tree = self.git("rev-parse", "HEAD^{tree}")
        self.unrelated = self.git("commit-tree", "-m", "unrelated", tree)
        steps = yaml.safe_load(WORKFLOW.read_text())["jobs"]["version"]["steps"]
        (self.step,) = (step["run"] for step in steps if step.get("id") == "check")

    def git(self, *arguments: str) -> str:
        """Run Git in the fixture and return what it prints."""
        return subprocess.check_output(
            ["git", *arguments], cwd=self.checkout, text=True, env=self.environment
        ).strip()

    def commit(self, subject: str) -> str:
        """Add an empty commit and name it."""
        self.git("commit", "--quiet", "--allow-empty", "--message", subject)
        return self.git("rev-parse", "HEAD")

    def decide(
        self,
        commit: str,
        published: str,
        *,
        tag: str | None = None,
        event: str = "schedule",
        verify_only: bool = False,
    ) -> tuple[str, str]:
        """Run the step as GitHub does; return its `build` output and its summary.

        The tag names the published commit unless another is given, or none.
        """
        self.git("checkout", "--quiet", "--detach", commit)
        self.git("update-ref", "--no-deref", "-d", "refs/tags/nightly")
        if tag is None and published not in ("unanswered", "nameless"):
            tag = published
        if tag:
            self.git("tag", "nightly", tag)
        output, summary = self.root / "output", self.root / "summary"
        output.write_text("")
        summary.write_text("")
        subprocess.run(
            ["bash", "-e", "-c", self.step.replace("${{ github.event_name }}", event)],
            cwd=self.checkout,
            check=True,
            capture_output=True,
            text=True,
            env={
                **self.environment,
                "PATH": f"{self.root / 'bin'}{os.pathsep}{os.environ['PATH']}",
                "GITHUB_OUTPUT": str(output),
                "GITHUB_REF": "refs/heads/master",
                "GITHUB_REPOSITORY": "example/project",
                "GITHUB_SHA": commit,
                "GITHUB_STEP_SUMMARY": str(summary),
                "TEST_PUBLISHED": published,
                "VERIFY_ONLY": str(verify_only).lower(),
            },
        )
        (build,) = (
            line.removeprefix("build=")
            for line in output.read_text().splitlines()
            if line.startswith("build=")
        )
        return build, summary.read_text()

    def test_a_newer_commit_is_built(self) -> None:
        """An older nightly, or none, stands in the way of nothing."""
        for commit, published in (
            (self.newest, self.older),
            (self.middle, self.older),
            (self.newest, ""),
        ):
            with self.subTest(commit=commit, published=published):
                self.assertEqual(self.decide(commit, published), ("true", ""))

    def test_an_older_commit_is_not_built(self) -> None:
        """Neither a scheduled run started again nor one started by hand."""
        for event in ("schedule", "workflow_dispatch"):
            with self.subTest(event=event):
                build, summary = self.decide(self.older, self.newest, event=event)
                self.assertEqual(build, "false")
                self.assertIn(f"which is newer than {self.older}", summary)

    def test_the_published_commit_is_built_only_by_hand(self) -> None:
        """Its nightly would be the same again, which only a person can want."""
        build, summary = self.decide(self.newest, self.newest)
        self.assertEqual(build, "false")
        self.assertIn("master has not moved", summary)
        decision = self.decide(self.newest, self.newest, event="workflow_dispatch")
        self.assertEqual(decision, ("true", ""))

    def test_a_tag_that_somebody_moved_or_deleted_stops_nothing(self) -> None:
        """Only a release and a tag that both name the commit make it published."""
        for published, tag in (
            (self.older, self.newest),
            ("", self.newest),
            (self.newest, self.older),
            (self.newest, self.elsewhere),
            (self.newest, ""),
        ):
            with self.subTest(published=published, tag=tag):
                self.assertEqual(self.decide(self.newest, published, tag=tag), ("true", ""))

    def test_a_moved_tag_does_not_hide_a_newer_nightly(self) -> None:
        """The release says what its packages were built from."""
        for tag in (self.older, self.middle, self.elsewhere, ""):
            with self.subTest(tag=tag):
                build, summary = self.decide(self.middle, self.newest, tag=tag)
                self.assertEqual(build, "false")
                self.assertIn(f"built from {self.newest}", summary)

    def test_a_nightly_without_an_order_fails_the_run(self) -> None:
        """A green run that skips every night would hide that there are none."""
        for published, reason in (
            (self.elsewhere, "gh release delete nightly"),
            (self.unrelated, "No common ancestor"),
            (self.unrelated, f"still exists and shares its history with {self.newest}"),
            ("nameless", "names '', not a commit"),
        ):
            with self.subTest(reason=reason):
                with self.assertRaises(subprocess.CalledProcessError) as failure:
                    self.decide(self.newest, published)
                self.assertIn(reason, failure.exception.stderr)

    def test_verification_builds_any_commit(self) -> None:
        """It publishes nothing, and so does not ask what is published."""
        for published in (self.newest, "unanswered"):
            with self.subTest(published=published):
                decision = self.decide(
                    self.older, published, event="workflow_dispatch", verify_only=True
                )
                self.assertEqual(decision, ("true", ""))

    def test_an_unanswered_question_stops_the_run(self) -> None:
        """An error must not pass for the answer that nothing is in the way."""
        with self.assertRaises(subprocess.CalledProcessError) as failure:
            self.decide(self.newest, "unanswered")
        self.assertIn("HTTP 502", failure.exception.stderr)


class OrderTest(unittest.TestCase):
    """Only an answer that settles the order lets the nightly go or stay."""

    def test_the_published_release_counts_before_any_draft(self) -> None:
        """A draft alone counts too: it was the nightly until its tag was deleted."""
        old, current = ["nightly", True, 3, "a" * 40], ["nightly", False, 7, "c" * 40]
        later = ["nightly", True, 9, "d" * 40]
        other = ["nightly-staging-42", True, 1, "b" * 40]
        for releases, expected in (
            ([other, old, later, current], (7, "c" * 40)),
            ([other, old], (3, "a" * 40)),
            ([other], None),
        ):
            answer = "\n".join(json.dumps(release) for release in releases)
            with (
                self.subTest(expected=expected),
                mock.patch("nightly_order.ask", return_value=answer),
            ):
                self.assertEqual(nightly_release("example/project"), expected)

    def test_several_drafts_alone_decide_nothing(self) -> None:
        """The older one must not stand for the one that was published last."""
        drafts = (["nightly", True, 3, "a" * 40], ["nightly", True, 7, "c" * 40])
        answer = "\n".join(json.dumps(draft) for draft in drafts)
        with (
            mock.patch("nightly_order.ask", return_value=answer),
            self.assertRaisesRegex(SystemExit, "IDs 3, 7 are all drafts"),
        ):
            nightly_release("example/project")

    def test_a_release_that_names_no_commit_decides_nothing(self) -> None:
        """A branch would be compared as it is now, not as the packages were built."""
        with mock.patch("nightly_order.ask", return_value="identical") as ask:
            for published in ("master", "e0a92fb"):
                with (
                    self.subTest(published=published),
                    self.assertRaisesRegex(SystemExit, f"names '{published}', not a commit"),
                ):
                    reason_to_keep("example/project", "a" * 40, published)
        ask.assert_not_called()

    def test_a_comparison_that_fails_says_what_to_check(self) -> None:
        """GitHub's own words stay, and nothing suggests to delete the nightly."""
        with (
            mock.patch("nightly_order.ask", side_effect=RuntimeError("Not Found (HTTP 404)")),
            self.assertRaises(RuntimeError) as failure,
        ):
            reason_to_keep("example/project", "a" * 40, "b" * 40)
        self.assertRegex(str(failure.exception), r"HTTP 404\)\n.*check that the token may read")
        self.assertNotIn("delete", str(failure.exception))

    def test_an_answer_nobody_expects_is_an_error(self) -> None:
        """It says nothing about the two commits, so there is no advice either."""
        for status in ("", "null", "unknown"):
            with (
                self.subTest(status=status),
                mock.patch("nightly_order.ask", return_value=status),
                self.assertRaisesRegex(RuntimeError, f"answered '{status}'"),
            ):
                reason_to_keep("example/project", "a" * 40, "b" * 40)


if __name__ == "__main__":
    unittest.main()
