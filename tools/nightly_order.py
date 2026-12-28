#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Say why a commit must not replace the published nightly.

    nightly_order.py <owner/repository> [<commit>]

Prints the reason where the nightly is newer, or an empty line where the commit
may be published. It fails where neither commit is the older one, or GitHub does
not say. Without a commit it prints the one the nightly was built from, if any.

A run that is started again keeps the commit it had, while a later run may have
published a newer one. The nightly asks before it builds, and publish-release.py
asks again right before it deletes the published release. The token is read from
GH_TOKEN, as the gh command line reads it.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys


def ask(path: str, query: str, *options: str) -> str:
    """Read from GitHub's API. A request that fails is never an answer."""
    command = ["gh", "api", path, *options, "--jq", query]
    try:
        answer = subprocess.run(command, capture_output=True, text=True, check=False, timeout=120)
    except subprocess.TimeoutExpired as error:
        message = f"GitHub did not answer {path}: the API request timed out"
        raise RuntimeError(message) from error
    if answer.returncode:
        message = f"GitHub did not answer {path}: {answer.stderr.strip()}"
        raise RuntimeError(message)
    return answer.stdout.strip()


def nightly_release(repository: str) -> tuple[int, str] | None:
    """Find the nightly's release: its ID and the commit it was built from.

    The release records the commit. The tag does not have to agree: it can be
    moved or deleted without the packages changing. GitHub makes a draft of a
    release whose tag is deleted, so a draft counts where nothing is published.
    """
    query = ".[] | [.tag_name, .draft, .id, .target_commitish] | @json"
    releases = ask(f"repos/{repository}/releases", query, "--paginate").splitlines()
    nightlies = [entry for tag, *entry in map(json.loads, releases) if tag == "nightly"]
    candidates = [entry for entry in nightlies if not entry[0]] or nightlies
    if not candidates:
        return None
    if len(candidates) > 1:
        # Only drafts can share a tag, and their IDs do not say which of them was
        # the nightly.
        identifiers = ", ".join(str(identifier) for _, identifier, _ in candidates)
        message = (
            f"Not published: the releases with the IDs {identifiers} are all drafts of the "
            "nightly. None has been changed. Delete those that are not needed any more."
        )
        raise SystemExit(message)
    ((_, identifier, commit),) = candidates
    return int(identifier), str(commit)


def reason_to_keep(repository: str, commit: str, published: str) -> str:
    """Say why a nightly of the published commit stays, or nothing where it may go.

    Where that cannot be said, the run fails: deleting a release cannot be taken
    back, and a green run that skips every night would hide that there are none.
    """
    advice = (
        "It has not been changed. If it is not needed any more, delete it with: "
        "gh release delete nightly --cleanup-tag"
    )
    # A release made by hand may name a branch, which has moved on since.
    if not re.fullmatch("[0-9a-f]{40}", published):
        message = (
            f"Not published: the nightly's release names {published!r}, not a commit. {advice}"
        )
        raise SystemExit(message)
    try:
        status = ask(f"repos/{repository}/compare/{published}...{commit}", ".status")
    except RuntimeError as error:
        # A 404 can mean that a commit is gone, that the two share no history or
        # that the token may not read them. None of it says that the nightly may go.
        message = (
            f"{error}\nThe nightly has not been changed. If this happens again, check that the "
            f"token may read the repository, and that {published}, which the nightly was built "
            f"from, still exists and shares its history with {commit}."
        )
        raise RuntimeError(message) from error
    if status in {"ahead", "identical"}:
        return ""
    if status == "behind":
        return (
            f"Not published: the nightly was built from {published}, which is newer than "
            f"{commit}. It has not been changed. A run that is started again keeps its old "
            "commit; start a new run to publish the head of master."
        )
    if status == "diverged":
        message = (
            f"Not published: the nightly was built from {published}, which is not an ancestor "
            f"of {commit}, nor the other way round. {advice}"
        )
        raise SystemExit(message)
    message = f"GitHub compared {published} with {commit} and answered {status!r}"
    raise RuntimeError(message)


def main(argv: list[str]) -> int:
    """Answer the nightly workflow, which builds no packages where there is a reason."""
    if len(argv) not in {1, 2}:
        print(__doc__, file=sys.stderr)
        return 2
    repository, *commits = argv
    release = nightly_release(repository)
    if release is None:
        print()
    elif commits:
        print(reason_to_keep(repository, commits[0], release[1]))
    else:
        print(release[1])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
