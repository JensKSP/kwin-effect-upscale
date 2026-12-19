# SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Publish approval status from authenticated GitHub reviews, never PR code.

CodeRabbit's approval passes the gate. Where it gives no verdict, a substitute
review by Codex or Claude does, recorded as a review comment that begins with

    Substitute review: approved
    Reviewer: Codex
    Code written by: Claude

or with "changes requested" in the first line. A model that reviews code it
wrote itself adds why the other one could not, in this block's next line:

    Self-review because: Codex had reached its usage limit

After an empty line follows the review itself, which is required but not read.
"""

import argparse
import json
import os
import subprocess
from typing import TypedDict, cast


class Reviewer(TypedDict):
    """GitHub's authenticated identity, not text written in a review body."""

    id: int
    login: str
    type: str


class Review(TypedDict):
    """Decision metadata, and the body a substitute review is recorded in."""

    id: int
    user: Reviewer
    state: str
    commit_id: str
    body: str


class Revision(TypedDict):
    """A GitHub pull-request revision."""

    sha: str


class PullMetadata(TypedDict):
    """Current pull-request metadata fetched from the base repository."""

    number: int
    state: str
    head: Revision


# An arbitrary user naming CodeRabbit in an approval is not the installed app.
# Verified against this repository's CodeRabbit reviews on 2026-09-18.
CODERABBIT_ID = 136622811
# JensKSP, the account this repository's agents post under. It authenticates who
# recorded a substitute review, not which model performed it: an agent that
# records a review it never ran passes here, and only the rules forbid that.
OWNER_ID = 56653986
SUBSTITUTE = "Substitute review"
FIELDS = {SUBSTITUTE, "Reviewer", "Code written by", "Self-review because"}
REVIEWERS = {"claude", "codex"}
CONTEXT = "Review approval"


def coderabbit_verdict(reviews: list[Review], head: str) -> bool | None:
    """Return the bot's decision on this head, or None when none stands.

    Only this head's decisions count: a review of an older commit can arrive
    late, and must not hide an objection to the current one. Neither may a
    dismissal hide an earlier objection that was never dismissed itself.
    """
    decisions = [
        review
        for review in reviews
        if review["user"]["id"] == CODERABBIT_ID
        and review["user"]["type"] == "Bot"
        and review["commit_id"] == head
        and review["state"] in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}
    ]
    if not decisions:
        return None
    if max(decisions, key=lambda review: review["id"])["state"] == "APPROVED":
        return True
    objects = any(review["state"] == "CHANGES_REQUESTED" for review in decisions)
    return False if objects else None


def note_verdict(body: str) -> bool | None:
    """Read a substitute review's opening block, or None when it decides nothing.

    An approval counts only when it is complete, says nothing twice or unknown,
    and is followed by the review it stands for. An objection needs no form.
    """
    lines = body.splitlines()
    size = next((number for number, line in enumerate(lines) if not line.strip()), len(lines))
    pairs = [line.partition(":") for line in lines[:size]]
    fields = {name.strip(): value.strip() for name, _, value in pairs}
    if pairs[0][2].strip().lower() != "approved":
        return False
    if (
        len(fields) != len(pairs)
        or not {*fields} <= FIELDS
        or not any(map(str.strip, lines[size:]))
    ):
        return None
    reviewer = fields.get("Reviewer", "").lower()
    author = fields.get("Code written by", "").lower()
    if reviewer not in REVIEWERS or not author:
        return None
    if reviewer in author and not fields.get("Self-review because"):
        return None
    return True


def substitute_verdict(reviews: list[Review], head: str) -> bool | None:
    """Return the latest substitute review's decision on this head, or None.

    It has to be a comment. GitHub counts an approval from the owner's account
    as the owner's own review, which no agent may give in his name. A note that
    decides nothing neither approves nor replaces an earlier decision.
    """
    verdicts = [
        note_verdict(review["body"])
        for review in sorted(reviews, key=lambda review: review["id"])
        if review["user"]["id"] == OWNER_ID
        and review["state"] == "COMMENTED"
        and review["commit_id"] == head
        and review["body"].startswith(f"{SUBSTITUTE}:")
    ]
    return next((verdict for verdict in reversed(verdicts) if verdict is not None), None)


def approved(reviews: list[Review], head: str) -> bool:
    """Require an approval of this exact head that no other reviewer contradicts."""
    verdicts = (coderabbit_verdict(reviews, head), substitute_verdict(reviews, head))
    return True in verdicts and False not in verdicts


def api(endpoint: str, payload: dict[str, str] | None = None) -> object:
    """Use gh authentication without exposing credentials or evaluating a shell."""
    command = ["gh", "api", endpoint]
    if payload is not None:
        command.extend(["--method", "POST", "--input", "-"])
    result = subprocess.run(
        command,
        input=json.dumps(payload) if payload is not None else None,
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    return cast("object", json.loads(result.stdout))


def pages(endpoint: str) -> list[object]:
    """Read every page; an approval or dismissal beyond page one still matters."""
    result = subprocess.run(
        ["gh", "api", "--paginate", "--slurp", endpoint],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    return [item for page in cast("list[list[object]]", json.loads(result.stdout)) for item in page]


def publish(repository: str, number: int, head: str, state: str) -> None:
    """Record approval in the required context, not merely review completion."""
    api(
        f"repos/{repository}/statuses/{head}",
        {
            "context": CONTEXT,
            "state": state,
            "description": (
                "An automated review approved this commit"
                if state == "success"
                else "Waiting for an automated review to approve this commit"
            ),
            "target_url": f"https://github.com/{repository}/pull/{number}",
        },
    )


def refresh(repository: str, number: int, head: str) -> bool:
    """Apply reviews only to an open PR whose head still matches the snapshot."""
    endpoint = f"repos/{repository}/pulls/{number}"
    pull = cast("PullMetadata", api(endpoint))
    if pull["state"] != "open" or pull["head"]["sha"] != head:
        return False
    reviews = cast("list[Review]", pages(f"{endpoint}/reviews?per_page=100"))
    success = approved(reviews, head)
    current = cast("PullMetadata", api(endpoint))
    if current["state"] != "open" or current["head"]["sha"] != head:
        # Never transfer a previous head's approval to newly pushed code.
        return False
    print(f"PR #{number} ({head}): {'approved' if success else 'awaiting approval'}")
    return success


def refresh_all(repository: str, *, write: bool) -> None:
    """Combine same-commit PRs: a commit status cannot distinguish their numbers."""
    pulls = cast("list[PullMetadata]", pages(f"repos/{repository}/pulls?state=open&per_page=100"))
    groups: dict[str, list[int]] = {}
    for pull in pulls:
        groups.setdefault(pull["head"]["sha"], []).append(pull["number"])
    # Clear every known head before reading reviews. If a subsequent API call
    # fails, no previously successful verdict survives for those heads.
    if write:
        for head, numbers in groups.items():
            publish(repository, numbers[0], head, "pending")
    for head, numbers in groups.items():
        results = [refresh(repository, number, head) for number in numbers]
        if write and all(results):
            publish(repository, numbers[0], head, "success")


def main() -> None:
    """Refresh open PRs after PR/review events, or inspect them without writing."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true")
    arguments = parser.parse_args()
    repository = os.environ["GITHUB_REPOSITORY"]
    # Fork review workflow_run payloads can omit their PR association. Reading
    # open PRs also makes delayed events harmless: event data is never a verdict.
    refresh_all(repository, write=arguments.publish)


if __name__ == "__main__":
    main()
