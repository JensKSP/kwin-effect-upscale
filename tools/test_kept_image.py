# SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Check that the nightly falls back only on an image a scheduled one built."""

import contextlib
import io
import json
import re
import runpy
import unittest
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any
from unittest import mock
from urllib.parse import parse_qs, urlsplit

SCRIPT = runpy.run_path(str(Path(__file__).with_name("kept-image.py")))
NAME = "neon-unstable-image-0123"
API = "repos/owner/repository/actions"


@dataclass(frozen=True)
class Image:
    """One kept image, the day it was uploaded and the workflow run that did it."""

    run: int
    day: str
    workflow: str = ".github/workflows/nightly.yml"
    branch: str = "master"
    event: str = "schedule"
    fork: bool = False
    name: str = NAME
    expired: bool = False

    def artifact(self) -> dict[str, Any]:
        """List the image as GitHub lists an artifact."""
        origin = {
            "id": self.run,
            "head_branch": self.branch,
            "head_repository_id": 2 if self.fork else 1,
            "repository_id": 1,
        }
        created = f"{self.day}T10:20:00Z"
        return {
            "id": self.run * 10,
            "expired": self.expired,
            "created_at": created,
            "workflow_run": origin,
        }


def answer(images: tuple[Image, ...], path: str) -> dict[str, Any]:
    """Answer an API request as GitHub does, one page at a time."""
    url = urlsplit(path)
    if url.path == f"{API}/artifacts":
        query = {key: values[0] for key, values in parse_qs(url.query).items()}
        size = int(query["per_page"])
        start = (int(query["page"]) - 1) * size
        named = [image.artifact() for image in images if image.name == query["name"]]
        return {"artifacts": named[start : start + size]}
    if run := re.fullmatch(rf"{API}/runs/(\d+)", url.path):
        image = next(image for image in images if image.run == int(run[1]))
        return {"path": image.workflow, "event": image.event}
    message = f"unexpected request: {path}"
    raise AssertionError(message)


def find(*images: Image) -> tuple[int, str]:
    """Run the script where GitHub has these images: its exit status and its output."""

    def api(command: list[str], **_: Any) -> mock.Mock:  # noqa: ANN401
        return mock.Mock(returncode=0, stdout=json.dumps(answer(images, command[-1])))

    output = io.StringIO()
    with (
        mock.patch("subprocess.run", side_effect=api),
        contextlib.redirect_stdout(output),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        status = SCRIPT["main"](["owner/repository", NAME])
    return status, output.getvalue()


def found(run: int, day: str) -> tuple[int, str]:
    """Give what the script answers when it takes the image of that run."""
    return 0, f"artifact={run * 10}\nrun={run}\nday={day}\n"


class KeptImageTest(unittest.TestCase):
    """The newest image of a scheduled nightly that GitHub still has, or a plain failure."""

    def test_the_newest_image_is_taken(self) -> None:
        """The order of the listing does not decide, the image's date does."""
        images = (Image(4, "2026-12-25"), Image(6, "2026-12-27"), Image(5, "2026-12-26"))
        self.assertEqual(find(*images), found(6, "2026-12-27"))

    def test_a_run_started_again_counts_by_its_new_image(self) -> None:
        """An earlier run that built its image later holds the newer image."""
        images = (Image(5, "2026-12-26"), Image(4, "2026-12-27"))
        self.assertEqual(find(*images), found(4, "2026-12-27"))

    def test_the_path_may_name_its_ref(self) -> None:
        """GitHub documents a run's path with the ref it was read from."""
        image = Image(5, "2026-12-26", workflow=".github/workflows/nightly.yml@master")
        self.assertEqual(find(image), found(5, "2026-12-26"))

    def test_no_image_fails(self) -> None:
        """Without an image nothing can be built, and that must not pass for a result."""
        self.assertEqual(find(), (1, ""))

    def test_other_images_do_not_count(self) -> None:
        """An image somebody else could have made, an expired one or one of other inputs."""
        newer = Image(6, "2026-12-27")
        for refused in (
            replace(newer, event="pull_request"),
            replace(newer, workflow=".github/workflows/ci.yml"),
            # GitHub names a tag that is called master as it names the branch.
            replace(newer, event="workflow_dispatch"),
            replace(newer, branch="topic"),
            replace(newer, fork=True),
            replace(newer, expired=True),
            replace(newer, name="neon-unstable-image-4567"),
        ):
            with self.subTest(refused=refused):
                self.assertEqual(find(refused), (1, ""))
                older = Image(5, "2026-12-26")
                self.assertEqual(find(refused, older), found(5, "2026-12-26"))

    def test_other_uploads_do_not_hide_an_image(self) -> None:
        """However many artifacts of that name come before it, the nightly's is found."""
        others = [Image(run, "2026-12-27", event="pull_request") for run in range(100, 350)]
        self.assertEqual(find(*others, Image(5, "2026-12-26")), found(5, "2026-12-26"))


if __name__ == "__main__":
    unittest.main()
