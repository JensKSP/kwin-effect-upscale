#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Say why a commit must not replace the published nightly.

    nightly_order.py <owner/repository> [<commit>]

Prints the reason, or an empty line where the commit may be published. Without a
commit it prints the one the published nightly was built from, if any.

A run that is started again keeps the commit it had, while a later run may have
published a newer one. The nightly asks before it builds, and publish-release.py
asks again right before it deletes the published release. The token is read from
GH_TOKEN, as the gh command line reads it.
"""

from __future__ import annotations

import json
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


def published_commit(repository: str) -> str:
    """Name the commit the published nightly was built from, or nothing.

    The release records it. The tag does not have to agree: it can be moved or
    deleted without the packages changing. GitHub makes a draft of a release
    whose tag is deleted, and a draft is nothing published.
    """
    query = ".[] | [.tag_name, .draft, .target_commitish] | @json"
    for line in ask(f"repos/{repository}/releases", query, "--paginate").splitlines():
        tag, draft, commit = json.loads(line)
        if tag == "nightly" and not draft:
            return str(commit)
    return ""


def contains(repository: str, commit: str, published: str) -> bool:
    """Say whether the published commit is this one or an ancestor of it."""
    try:
        status = ask(f"repos/{repository}/compare/{published}...{commit}", ".status")
    except RuntimeError as error:
        # The repository has answered twice by now, so this is not about access:
        # it is the answer for a commit that is gone from the repository, and
        # for two that have no history in common.
        if "HTTP 404" in str(error):
            return False
        raise
    return status in {"ahead", "identical"}


def reason_to_keep(repository: str, commit: str) -> str:
    """Say why the published nightly stays, or nothing where it may be replaced."""
    published = published_commit(repository)
    if not published:
        return ""
    # Nothing on master is newer than its head, so a nightly that the head does
    # not contain is not from master as it is now: the branch was rewritten, or
    # the release was made from elsewhere. It must not stay for ever.
    if commit == ask(f"repos/{repository}/git/ref/heads/master", ".object.sha"):
        return ""
    if contains(repository, commit, published):
        return ""
    return (
        f"Not published: the published nightly was built from {published}, which is not an "
        f"ancestor of {commit}. It has not been changed. A run that is started again keeps its "
        "old commit; start a new run to publish the head of master."
    )


def main(argv: list[str]) -> int:
    """Answer the nightly workflow, which builds no packages where there is a reason."""
    if len(argv) not in {1, 2}:
        print(__doc__, file=sys.stderr)
        return 2
    print(reason_to_keep(*argv) if argv[1:] else published_commit(*argv))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
