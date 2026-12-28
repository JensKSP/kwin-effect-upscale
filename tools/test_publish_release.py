# SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exercise publication failure boundaries without contacting GitHub."""

import json
import os
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import ci_targets

PUBLISH = Path(__file__).with_name("publish-release.py").resolve()

# The master the simulated GitHub knows, oldest commit first, and a commit on no
# branch of it. A commit that is neither is gone from the repository.
MASTER = [digit * 40 for digit in "123"]
ELSEWHERE = "e" * 40
GONE = "0" * 40

# What makes room for a new nightly: the release that was compared, then its tag.
REPLACED = ["releases/7", "git/refs/tags/nightly"]


class PublicationTest(unittest.TestCase):
    """Protect the old nightly until verification, then recover promotion errors."""

    def setUp(self) -> None:
        """Provide a local gh stand-in that simulates uploads and downloads."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "build").mkdir()
        self.assets = self.root / "assets"
        self.assets.mkdir()
        (self.assets / "package.deb").write_bytes(b"validated-package")
        binary = self.root / "gh"
        binary.write_text(
            f"#!{sys.executable}\n"
            """import json
import os
from pathlib import Path
import shutil
import sys

args = sys.argv[1:]
with Path("calls.jsonl").open("a") as stream:
    stream.write(json.dumps(args) + "\\n")
mode = os.environ["TEST_FAILURE"]
published = os.environ["TEST_PUBLISHED"]
if mode == "late-nightly" and Path("uploaded").exists():
    published = "3" * 40
if args[:3] == ["api", "--method", "DELETE"]:
    # Another release has taken the place of the one that was compared.
    if mode == "replaced" and "/releases/" in args[3]:
        sys.exit("gh: Not Found (HTTP 404)")
    Path("untagged" if "/tags/" in args[3] else "deleted").touch()
elif args[:3] == ["api", "--method", "PATCH"]:
    state = Path("promotion-attempts")
    count = int(state.read_text()) + 1 if state.exists() else 1
    state.write_text(str(count))
    refused = mode == "workflow-after-deletion" and Path("deleted").exists()
    if refused or mode == "promotion" or (mode == "transient" and count < 3):
        sys.exit(1)
    # GitHub ignores the commit where the tag exists.
    target = args[args.index("-f", args.index("-f") + 1) + 1].partition("=")[2]
    tagged = mode not in ("draft", "untagged") and not Path("untagged").exists()
    Path("tag").write_text("stale" if tagged else target)
elif args[0] == "api" and "/matching-refs/" in args[1]:
    print("refs/tags/nightly-other")
    if mode not in ("draft", "untagged"):
        print("refs/tags/nightly")
elif args[0] == "api" and "/contents/" in args[1]:
    # The workflow files of the built commit, or of the default branch. A merge
    # can change one before the draft is created, or later, during the upload.
    built = "?ref=" in args[1]
    changed = mode in ("workflow", "tagged-workflow", "invalid", "limited")
    changed = changed or (mode == "late-workflow" and Path("uploaded").exists())
    print(json.dumps(["ci.yml", "old" if built or not changed else "new"]))
    if mode == "added-workflow" and not built:
        print(json.dumps(["added.yml", "new"]))
elif args[0] == "api" and "/compare/" in args[1]:
    if mode == "compare":
        sys.exit("gh: Bad Gateway (HTTP 502)")
    base, head = args[1].rpartition("/")[2].split("...")
    master = [digit * 40 for digit in "123"]
    if base == "0" * 40:
        sys.exit("gh: Not Found (HTTP 404)")
    if base not in master:
        print("diverged")
    else:
        ahead = master.index(head) - master.index(base)
        print("ahead" if ahead > 0 else "behind" if ahead else "identical")
elif args[0] == "api" and ".target_commitish" in args[-1]:
    print(json.dumps(["v0.1.0", False, 5, "master"]))
    if published:
        print(json.dumps(["nightly", mode == "draft", 7, published]))
elif args[0] == "api":
    if mode == "api":
        sys.exit(1)
    if published:
        print(json.dumps(["nightly", mode == "draft"]))
    if mode != "tagged-workflow":
        print(json.dumps(["v0.1.0", False]))
elif args[1] == "create" and mode in ("workflow", "create"):
    sys.exit("HTTP 403: Resource not accessible by integration")
elif args[1] == "create" and mode == "invalid":
    sys.exit("HTTP 422: Validation Failed")
elif args[1] == "create" and mode == "limited":
    sys.exit("HTTP 403: API rate limit exceeded")
elif args[1] == "create" and mode == "tagged-workflow":
    sys.exit("HTTP 404: Not Found")
elif args[1] == "edit" and mode == "late-workflow":
    sys.exit("HTTP 403: Resource not accessible by integration")
elif args[1] == "upload":
    if mode == "upload":
        sys.exit(1)
    Path("uploaded").touch()
elif args[1] == "view":
    if mode == "view":
        sys.exit(1)
    print("123")
elif args[1] == "download":
    destination = Path(args[args.index("--dir") + 1])
    for source in Path("assets").iterdir():
        shutil.copy2(source, destination / source.name.replace("~", "."))
    if mode == "corrupt":
        (destination / "package.deb").write_bytes(b"corrupted")
"""
        )
        binary.chmod(0o755)

    def publish(
        self,
        failure: str = "",
        channel: str = "nightly",
        commit: str = MASTER[-1],
        published: str = MASTER[0],
    ) -> subprocess.CompletedProcess[str]:
        """Execute the real publication entry point against the simulated service."""
        for state in ("calls.jsonl", "uploaded", "deleted", "untagged", "tag"):
            (self.root / state).unlink(missing_ok=True)
        return subprocess.run(
            [sys.executable, str(PUBLISH), "0.1.0", channel, "assets"],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
            env={
                **os.environ,
                "PATH": str(self.root) + os.pathsep + os.environ["PATH"],
                "GITHUB_REPOSITORY": "example/project",
                "GITHUB_SHA": commit,
                "GITHUB_RUN_ID": "42",
                "TEST_FAILURE": failure,
                "TEST_PUBLISHED": published,
            },
        )

    def calls(self) -> list[list[str]]:
        """Read the service operations issued by the publication script."""
        return [json.loads(line) for line in (self.root / "calls.jsonl").read_text().splitlines()]

    def deleted(self) -> list[str]:
        """Read what the publication script deleted, or tried to."""
        paths = [call[3] for call in self.calls() if call[:3] == ["api", "--method", "DELETE"]]
        return [path.removeprefix("repos/example/project/") for path in paths]

    def test_failure_preserves_previous_nightly(self) -> None:
        """API, upload and verification errors never delete a published release."""
        for failure in (
            "api",
            "create",
            "workflow",
            "late-workflow",
            "upload",
            "corrupt",
            "view",
        ):
            with self.subTest(failure=failure):
                result = self.publish(failure)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.deleted(), [])
                self.assertFalse(any(call[:2] == ["release", "edit"] for call in self.calls()))
                self.assertFalse(any("PATCH" in call for call in self.calls()))

    def test_changed_workflow_file_is_named_as_the_reason(self) -> None:
        """GitHub's bare 403 does not say that a merge changed a workflow file."""
        for failure in ("workflow", "late-workflow"):
            with self.subTest(failure=failure):
                result = self.publish(failure)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("the default branch differ in ci.yml", result.stderr)
                self.assertIn("Nothing already published has changed", result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_refused_tagged_release_says_what_it_takes(self) -> None:
        """No later run replaces a tagged release, and GitHub may answer 404."""
        result = self.publish("tagged-workflow", channel="release")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("HTTP 404", result.stderr)
        self.assertIn("the default branch differ in ci.yml", result.stderr)
        self.assertIn("Publish it with a token that may change workflows", result.stderr)
        self.assertFalse(any(call[:2] == ["release", "upload"] for call in self.calls()))

    def test_refused_notes_are_explained_too(self) -> None:
        """Editing the draft's notes is the first update after a long upload."""
        (self.assets / "kwin-effect-upscale_0.1.0.trixie_amd64.deb").write_bytes(b"package")
        result = self.publish("late-workflow")
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(any(call[:2] == ["release", "edit"] for call in self.calls()))
        self.assertIn("HTTP 403", result.stderr)
        self.assertIn("the default branch differ in ci.yml", result.stderr)
        self.assertEqual(self.deleted(), [])

    def test_other_failure_is_not_blamed_on_a_workflow_file(self) -> None:
        """Another error stands as it is, also while a workflow file differs."""
        failures = {"create": "HTTP 403", "invalid": "HTTP 422", "limited": "rate limit"}
        for failure, reported in failures.items():
            with self.subTest(failure=failure):
                result = self.publish(failure)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(reported, result.stderr)
                self.assertNotIn("Not published:", result.stderr)

    def test_merge_after_the_deletion_leaves_a_way_to_publish(self) -> None:
        """The one moment left: the draft stays, and the error says what it takes."""
        result = self.publish("workflow-after-deletion")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("only a token that may change workflows", result.stderr)
        self.assertIn("retry promotion with: gh api --method PATCH", result.stderr)
        self.assertEqual(self.deleted(), REPLACED)

    def test_workflow_file_only_on_the_default_branch_does_not_matter(self) -> None:
        """GitHub asks what the released commit adds or modifies, not what it lacks."""
        result = self.publish("added-workflow")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(any("PATCH" in call for call in self.calls()))

    def test_success_checks_upload_before_replacing(self) -> None:
        """The final tag moves only after replacement assets have been downloaded."""
        result = self.publish()
        self.assertEqual(result.returncode, 0, result.stderr)
        operations = [call[1] for call in self.calls() if call[0] == "release"]
        self.assertEqual(operations, ["create", "upload", "download", "view"])
        self.assertEqual(self.deleted(), REPLACED)
        self.assertEqual(
            self.calls()[-1][:4], ["api", "--method", "PATCH", "repos/example/project/releases/123"]
        )

    def test_older_or_equal_nightly_is_replaced(self) -> None:
        """Also where master has moved on since the run started."""
        for commit, published in (
            (MASTER[2], MASTER[1]),
            (MASTER[2], MASTER[2]),
            (MASTER[1], MASTER[0]),
        ):
            with self.subTest(commit=commit[0], published=published[0]):
                result = self.publish(commit=commit, published=published)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.deleted(), REPLACED)
                deletion = next(i for i, call in enumerate(self.calls()) if "DELETE" in call)
                self.assertIn("/compare/", self.calls()[deletion - 1][1])
                self.assertEqual((self.root / "tag").read_text(), commit)

    def test_nightly_is_not_replaced_by_a_commit_that_lacks_it(self) -> None:
        """A run started again may be older; a rewritten branch leaves no order."""
        for commit, published, reason in (
            (MASTER[0], MASTER[1], f"which is newer than {MASTER[0]}"),
            (MASTER[1], MASTER[2], f"which is newer than {MASTER[1]}"),
            (MASTER[2], ELSEWHERE, f"not an ancestor of {MASTER[2]}, nor the other way round"),
        ):
            with self.subTest(commit=commit[0], published=published[0]):
                result = self.publish(commit=commit, published=published)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f"built from {published}", result.stderr)
                self.assertIn(reason, result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                # Not even a draft is left behind.
                self.assertFalse(any(call[0] == "release" for call in self.calls()))
                self.assertFalse(any("--method" in call for call in self.calls()))

    def test_newer_nightly_published_during_the_upload_is_kept(self) -> None:
        """What was asked before the upload does not count at the deletion."""
        result = self.publish("late-nightly", commit=MASTER[1])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"built from {MASTER[2]}", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        operations = [call[1] for call in self.calls() if call[0] == "release"]
        self.assertEqual(operations, ["create", "upload", "download", "view"])
        self.assertFalse(any("--method" in call for call in self.calls()))

    def test_only_the_release_that_was_compared_is_deleted(self) -> None:
        """One that took its place meanwhile keeps its tag, and nothing is published."""
        result = self.publish("replaced")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("HTTP 404", result.stderr)
        self.assertEqual(self.deleted(), ["releases/7"])
        self.assertFalse(any("PATCH" in call for call in self.calls()))

    def test_missing_or_leftover_tag_does_not_matter(self) -> None:
        """Without its tag a release is a draft; without its release a tag is stale."""
        for mode, published, deleted in (
            ("draft", MASTER[0], REPLACED[:1]),
            ("untagged", "", []),
            ("", "", REPLACED[1:]),
        ):
            with self.subTest(mode=mode, published=published):
                result = self.publish(mode, published=published)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.deleted(), deleted)
                self.assertEqual((self.root / "tag").read_text(), MASTER[2])

    def test_unanswered_comparison_keeps_the_nightly(self) -> None:
        """An error, also over a commit GitHub does not know, is never an answer."""
        for mode, published, answer in (("compare", MASTER[0], "502"), ("", GONE, "404")):
            with self.subTest(answer=answer):
                result = self.publish(mode, published=published)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f"HTTP {answer}", result.stderr)
                self.assertNotIn("Not published:", result.stderr)
                self.assertFalse(any(call[0] == "release" for call in self.calls()))

    def test_hosted_rename_keeps_previous_nightly_and_identifies_mismatch(self) -> None:
        """An unprepared Debian filename reproduces GitHub's asset renaming."""
        (self.assets / "package_0.1.0~trixie_amd64.deb").write_bytes(b"package")
        result = self.publish()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing=['package_0.1.0~trixie_amd64.deb']", result.stderr)
        self.assertIn("unexpected=['package_0.1.0.trixie_amd64.deb']", result.stderr)
        self.assertEqual(self.deleted(), [])
        self.assertFalse(any("PATCH" in call for call in self.calls()))

    def test_transient_promotion_failure_recovers(self) -> None:
        """Failure after deletion retries the same release ID without reuploading."""
        result = self.publish("transient")
        self.assertEqual(result.returncode, 0, result.stderr)
        patches = [call for call in self.calls() if "PATCH" in call]
        self.assertEqual(len(patches), 3)
        self.assertTrue(all(call == patches[0] for call in patches))
        self.assertIn("tag_name=nightly", patches[0])
        self.assertIn("draft=false", patches[0])
        self.assertEqual(self.deleted(), REPLACED)

    def test_persistent_promotion_failure_reports_recovery(self) -> None:
        """Exhausted retries retain the verified candidate and expose recovery."""
        result = self.publish("promotion")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(sum("PATCH" in call for call in self.calls()), 3)
        self.assertIn("retry promotion with: gh api --method PATCH", result.stderr)
        self.assertIn("repos/example/project/releases/123", result.stderr)
        self.assertEqual(self.deleted(), REPLACED)

    def test_stable_release_is_never_overwritten(self) -> None:
        """Re-running publication validates the existing release without mutating it."""
        result = self.publish(channel="release")
        self.assertEqual(result.returncode, 0, result.stderr)
        operations = [call[1] for call in self.calls() if call[0] == "release"]
        self.assertEqual(operations, ["download"])


class InstallationGuideTest(unittest.TestCase):
    """The release page answers "which file do I need" before anything else."""

    version = "0.1.0+git20260920.1482287abc"

    def assets(self) -> list[str]:
        """Name everything one nightly candidate actually carries."""
        version = self.version
        names = [f"kwin-effect-upscale-{version}.tar.gz", "SHA256SUMS", "provenance.sigstore.json"]
        for distribution in ("trixie", "resolute"):
            for architecture in ("amd64", "arm64"):
                stem = f"{version}.{distribution}_{architecture}"
                names += [
                    f"kwin-effect-upscale_{stem}.deb",
                    f"kwin-effect-upscale-dbgsym_{stem}.deb",
                    f"kwin-effect-upscale_{stem}.buildinfo",
                    f"kwin-effect-upscale_{stem}.changes",
                ]
            names += [
                f"kwin-effect-upscale_{version}.{distribution}.dsc",
                f"kwin-effect-upscale_{version}.{distribution}.tar.xz",
            ]
        for architecture in ("x86_64", "aarch64"):
            names += [
                f"kwin-effect-upscale-{version}-1.fc43.{architecture}.rpm",
                f"kwin-effect-upscale-debuginfo-{version}-1.fc43.{architecture}.rpm",
                f"kwin-effect-upscale-{version}-1.{architecture}.rpm",
                f"kwin-effect-upscale-debuginfo-{version}-1.{architecture}.rpm",
            ]
        return [
            *names,
            f"kwin-effect-upscale-{version}-1.fc43.src.rpm",
            f"kwin-effect-upscale-{version}-1.src.rpm",
            f"kwin-effect-upscale-{version}-1-x86_64.pkg.tar.zst",
            f"kwin-effect-upscale-debug-{version}-1-x86_64.pkg.tar.zst",
            f"kwin-effect-upscale-{version}-amd64.pkg",
            # The stable copies the publisher uploads beside them, which the
            # guide must neither offer twice nor file under debug symbols.
            *(
                ci_targets.download_name(entry.identifier, architecture)
                for entry in ci_targets.TARGETS
                for architecture in entry.architectures
            ),
            f"kwin-effect-upscale-{version}-1.src.tar.gz",
        ]

    def guide(self) -> str:
        """Render the notes the publisher writes, without contacting GitHub."""
        module = runpy.run_path(str(PUBLISH))
        return str(module["installation_guide"]("owner/repo", "nightly", self.assets()))

    def test_debian_trixie_on_a_desktop_is_named_first(self) -> None:
        """It is the one build with an acceptance machine behind it."""
        rows = [line for line in self.guide().splitlines() if line.startswith("| ")]
        self.assertIn("Debian Trixie", rows[2])
        self.assertIn("amd64", rows[2])
        self.assertIn(f"kwin-effect-upscale_{self.version}.trixie_amd64.deb", rows[2])

    def test_every_installable_package_is_offered_once(self) -> None:
        """One row per distribution and architecture, and no companion files."""
        rows = [line for line in self.guide().splitlines() if line.startswith("| ")][2:]
        self.assertEqual(len(rows), 10)
        for row in rows:
            for companion in ("-dbgsym_", "-debuginfo-", "-debug-", ".src.", ".dsc", ".buildinfo"):
                self.assertNotIn(companion, row)

    def test_each_package_manager_gets_its_own_command(self) -> None:
        """One line per manager, naming a package that manager can install."""
        block = self.guide().split("```bash\n", 1)[1].split("```", 1)[0]
        self.assertEqual(
            block.splitlines(),
            [
                f"sudo apt install ./kwin-effect-upscale_{self.version}.trixie_amd64.deb",
                f"sudo dnf install ./kwin-effect-upscale-{self.version}-1.fc43.x86_64.rpm",
                f"sudo zypper install ./kwin-effect-upscale-{self.version}-1.x86_64.rpm",
                f"sudo pacman -U ./kwin-effect-upscale-{self.version}-1-x86_64.pkg.tar.zst",
                f"sudo pkg add ./kwin-effect-upscale-{self.version}-amd64.pkg",
            ],
        )

    def test_no_stable_copy_is_offered_as_a_package(self) -> None:
        """An alias ends exactly as the package it copies, so a shape cannot tell."""
        rows = [line for line in self.guide().splitlines() if line.startswith("| ")][2:]
        for entry in ci_targets.TARGETS:
            for architecture in entry.architectures:
                alias = ci_targets.download_name(entry.identifier, architecture)
                with self.subTest(alias=alias):
                    self.assertFalse(any(f"/{alias})" in row for row in rows))

    def test_the_rest_is_folded_away_and_nothing_is_lost(self) -> None:
        """Every asset appears exactly once, in the table or under the fold."""
        guide = self.guide()
        self.assertIn("<details>", guide)
        for name in self.assets():
            self.assertEqual(guide.count(f"/{name})"), 1, name)

    def test_opensuse_is_not_confused_with_fedora(self) -> None:
        """Only openSUSE's names carry no distribution stamp at all."""
        guide = self.guide()
        row = "| openSUSE Tumbleweed | 64-bit PC (x86_64) | "
        self.assertIn(f"{row}[kwin-effect-upscale-{self.version}-1.x86_64.rpm]", guide)
        self.assertNotIn(f"{row}[kwin-effect-upscale-{self.version}-1.fc43", guide)
