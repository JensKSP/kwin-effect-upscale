# SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Publish approval status from authenticated GitHub reviews, never PR code.

CodeRabbit's approval passes the gate. Where it gives no verdict, a substitute
review by Codex or Claude does, recorded as a review comment that begins with

    Substitute review: approved
    Reviewer: Codex
    Code written by: Claude
    Base: master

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
    submitted_at: str
    body: str


class Event(TypedDict):
    """What GitHub recorded as done to a pull request, and when."""

    event: str
    created_at: str


class Revision(TypedDict):
    """A GitHub pull-request revision."""

    sha: str


class Base(TypedDict):
    """The branch a pull request is compared with and merges into."""

    ref: str


class PullMetadata(TypedDict):
    """Current pull-request metadata fetched from the base repository."""

    number: int
    state: str
    head: Revision
    base: Base


# An arbitrary user naming CodeRabbit in an approval is not the installed app.
# Verified against this repository's CodeRabbit reviews on 2026-09-18.
CODERABBIT_ID = 136622811
# JensKSP, the account this repository's agents post under. It authenticates who
# recorded a substitute review, not which model performed it: an agent that
# records a review it never ran passes here, and only the rules forbid that.
OWNER_ID = 56653986
SUBSTITUTE = "Substitute review"
FIELDS = {SUBSTITUTE, "Reviewer", "Code written by", "Base", "Self-review because"}
REVIEWERS = {"claude", "codex"}
# The one branch whose protection asks for this status. A commit status cannot
# say which base it was given for, so it is never given for another: a pull
# request that is retargeted to this one then brings no approval along.
PROTECTED_BASE = "master"
# A pull request gets another base by hand, or when its base branch is deleted.
BASE_CHANGES = {"base_ref_changed", "automatic_base_change_succeeded"}
CONTEXT = "Review approval"


def last_base_change(events: list[Event]) -> str:
    """Return when the pull request last got another base, or "" if it never did.

    GitHub writes every time in the same form, in which a later one is greater.
    """
    changes = (event["created_at"] for event in events if event["event"] in BASE_CHANGES)
    return max(changes, default="")


def coderabbit_verdict(reviews: list[Review], head: str, since: str) -> bool | None:
    """Return the bot's decision on this head, or None when none stands.

    Only this head's decisions count: a review of an older commit can arrive
    late, and must not hide an objection to the current one. Neither may a
    dismissal hide an earlier objection that was never dismissed itself. An
    approval counts only when given after since, the last change of base, and
    later than anything else: GitHub numbers reviews when they are begun and
    times them by the second, so neither says which of two in one came last.
    """
    decisions = [
        review
        for review in reviews
        if review["user"]["id"] == CODERABBIT_ID
        and review["user"]["type"] == "Bot"
        and review["commit_id"] == head
        and review["state"] in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}
        and (review["state"] != "APPROVED" or review["submitted_at"] > since)
    ]
    if not decisions:
        return None
    last = max(review["submitted_at"] for review in decisions)
    if {review["state"] for review in decisions if review["submitted_at"] == last} == {"APPROVED"}:
        return True
    objects = any(review["state"] == "CHANGES_REQUESTED" for review in decisions)
    return False if objects else None


def note_verdict(body: str) -> tuple[str, bool | None]:
    """Read who decided what in a substitute review.

    An approval counts only when it is complete, says nothing twice or unknown,
    was given against the protected branch, and is followed by the review it
    stands for; any other decides nothing, which is None. An objection needs no
    form, but one that repeats a field names no reviewer for certain, so nobody
    can withdraw it by a later note.
    """
    lines = body.splitlines()
    size = next((number for number, line in enumerate(lines) if not line.strip()), len(lines))
    pairs = [line.partition(":") for line in lines[:size]]
    fields = {name.strip(): value.strip() for name, _, value in pairs}
    reviewer = fields.get("Reviewer", "").lower() if len(fields) == len(pairs) else ""
    author = fields.get("Code written by", "").lower()
    if pairs[0][2].strip().lower() != "approved":
        return reviewer, False
    complete = (
        reviewer in REVIEWERS
        and author
        and fields.get("Base") == PROTECTED_BASE
        and (reviewer not in author or fields.get("Self-review because"))
        and {*fields} <= FIELDS
        and any(map(str.strip, lines[size:]))
    )
    return reviewer, True if complete else None


def substitute_verdicts(reviews: list[Review], head: str, since: str) -> set[bool]:
    """Return the decision each substitute reviewer holds on this head.

    It has to be a comment. GitHub counts an approval from the owner's account
    as the owner's own review, which no agent may give in his name. A reviewer's
    later note replaces only its own earlier one, so that the other model cannot
    clear an objection. An approval counts only when given after since, and not
    within the same second as an objection.
    """
    notes = [
        (review["submitted_at"], *note_verdict(review["body"]))
        for review in reviews
        if review["user"]["id"] == OWNER_ID
        and review["state"] == "COMMENTED"
        and review["commit_id"] == head
        and review["body"].startswith(f"{SUBSTITUTE}:")
    ]
    decisions = {
        reviewer: verdict
        for submitted, reviewer, verdict in sorted(notes, key=lambda note: (note[0], not note[2]))
        if verdict is False or (verdict and submitted > since)
    }
    return set(decisions.values())


def approved(reviews: list[Review], head: str, since: str = "") -> bool:
    """Require an approval of this exact head that no other reviewer contradicts.

    One given before the base last changed, at since, was of another diff.
    An objection still holds, until its reviewer approves for the new base.
    """
    verdicts = {
        coderabbit_verdict(reviews, head, since),
        *substitute_verdicts(reviews, head, since),
    }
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


def eligible(pull: PullMetadata, head: str) -> bool:
    """Tell whether this is still an open PR of that head into the protected branch."""
    return (
        pull["state"] == "open"
        and pull["head"]["sha"] == head
        and pull["base"]["ref"] == PROTECTED_BASE
    )


def refresh(repository: str, number: int, head: str) -> bool:
    """Apply reviews only to an eligible PR, before and after reading them."""
    endpoint = f"repos/{repository}/pulls/{number}"
    if not eligible(cast("PullMetadata", api(endpoint)), head):
        return False
    reviews = cast("list[Review]", pages(f"{endpoint}/reviews?per_page=100"))
    events = cast("list[Event]", pages(f"repos/{repository}/issues/{number}/events?per_page=100"))
    success = approved(reviews, head, last_base_change(events))
    if not eligible(cast("PullMetadata", api(endpoint)), head):
        # Never transfer an approval to newly pushed code or to another base.
        return False
    print(f"PR #{number} ({head}): {'approved' if success else 'awaiting approval'}")
    return success


def refresh_all(repository: str, *, write: bool) -> None:
    """Combine same-commit PRs: a commit status cannot distinguish their numbers.

    All of those into the protected branch have to be approved. One into another
    branch never can be, and has no say in what is merged into this one.
    """
    pulls = cast("list[PullMetadata]", pages(f"repos/{repository}/pulls?state=open&per_page=100"))
    known: dict[str, int] = {}
    groups: dict[str, list[int]] = {}
    for pull in pulls:
        known.setdefault(pull["head"]["sha"], pull["number"])
        if pull["base"]["ref"] == PROTECTED_BASE:
            groups.setdefault(pull["head"]["sha"], []).append(pull["number"])
    # Clear every known head before reading reviews. If a subsequent API call
    # fails, no previously successful verdict survives for those heads.
    if write:
        for head, number in known.items():
            publish(repository, groups.get(head, [number])[0], head, "pending")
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
