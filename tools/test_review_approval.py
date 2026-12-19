# SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exercise the trust and freshness boundaries of the review approval gate."""

import json
import subprocess
import unittest
from unittest.mock import call, patch

from review_approval import (
    CODERABBIT_ID,
    OWNER_ID,
    Event,
    Review,
    approved,
    last_base_change,
    refresh,
    refresh_all,
)


def minute(number: int) -> str:
    """Write a time as GitHub does; review number N is submitted in minute N."""
    return f"2026-12-19T06:{number:02}:00Z"


def review(identifier: int, state: str, head: str = "current") -> Review:
    """Construct GitHub review metadata, with no trusted body text."""
    return {
        "id": identifier,
        "user": {"id": CODERABBIT_ID, "login": "coderabbitai[bot]", "type": "Bot"},
        "state": state,
        "commit_id": head,
        "submitted_at": minute(identifier),
        "body": "",
    }


def note(identifier: int, *lines: str, head: str = "current") -> Review:
    """Construct a substitute review as an agent records it under the owner's account."""
    return {
        "id": identifier,
        "user": {"id": OWNER_ID, "login": "JensKSP", "type": "User"},
        "state": "COMMENTED",
        "commit_id": head,
        "submitted_at": minute(identifier),
        "body": "\r\n".join((*lines, "", "Read the whole diff.")),
    }


def listed(number: int, base: str = "master", head: str = "current") -> dict[str, object]:
    """Construct what the gate reads of an open pull request in GitHub's list."""
    return {"number": number, "head": {"sha": head}, "base": {"ref": base}}


APPROVAL = (
    "Substitute review: approved",
    "Reviewer: Codex",
    "Code written by: Claude",
    "Base: master",
)
REJECTION = ("Substitute review: changes requested", *APPROVAL[1:])


class ApprovalTest(unittest.TestCase):
    """Comments, impersonation and approvals of old code cannot satisfy the gate."""

    def test_requires_current_approval(self) -> None:
        """A completed review or approval of another revision is insufficient."""
        for state in ("COMMENTED", "PENDING", "CHANGES_REQUESTED", "DISMISSED"):
            with self.subTest(state=state):
                self.assertFalse(approved([review(1, state)], "current"))
        self.assertFalse(approved([], "current"))
        self.assertFalse(approved([review(1, "APPROVED", "old")], "current"))
        self.assertTrue(approved([review(1, "APPROVED")], "current"))

    def test_rejects_other_identities(self) -> None:
        """Only the authenticated bot account counts, regardless of display name."""
        other = review(1, "APPROVED")
        other["user"]["id"] = 1
        self.assertFalse(approved([other], "current"))
        other = review(1, "APPROVED")
        other["user"]["type"] = "User"
        self.assertFalse(approved([other], "current"))

    def test_latest_decision_wins(self) -> None:
        """Revocation blocks an old approval; later comments do not revoke it."""
        for state in ("CHANGES_REQUESTED", "DISMISSED"):
            with self.subTest(state=state):
                self.assertFalse(approved([review(2, state), review(1, "APPROVED")], "current"))
                self.assertTrue(approved([review(2, "APPROVED"), review(1, state)], "current"))
        self.assertTrue(approved([review(1, "APPROVED"), review(2, "COMMENTED")], "current"))

    def test_substitute_stands_in_for_a_missing_verdict(self) -> None:
        """A substitute counts when the bot is silent, dismissed or behind."""
        self.assertTrue(approved([note(1, *APPROVAL)], "current"))
        self.assertTrue(approved([review(1, "DISMISSED"), note(2, *APPROVAL)], "current"))
        outdated = review(1, "CHANGES_REQUESTED", "old")
        self.assertTrue(approved([outdated, note(2, *APPROVAL)], "current"))
        self.assertFalse(approved([note(1, *APPROVAL, head="old")], "current"))

    def test_any_change_request_blocks(self) -> None:
        """Neither reviewer can overrule the other's objection to this head."""
        for identifiers in ((1, 2), (2, 1)):
            with self.subTest(identifiers=identifiers):
                bot, substitute = identifiers
                self.assertFalse(
                    approved(
                        [review(bot, "CHANGES_REQUESTED"), note(substitute, *APPROVAL)],
                        "current",
                    )
                )
                self.assertFalse(
                    approved([review(bot, "APPROVED"), note(substitute, *REJECTION)], "current")
                )

    def test_nothing_hides_a_standing_objection(self) -> None:
        """A late review of old code, or a dismissal, leaves an objection in force."""
        objection = review(1, "CHANGES_REQUESTED")
        for later in (
            review(2, "APPROVED", "old"),
            review(2, "CHANGES_REQUESTED", "old"),
            review(2, "DISMISSED"),
        ):
            with self.subTest(later=later):
                self.assertFalse(approved([objection, later, note(3, *APPROVAL)], "current"))
        answered = [objection, review(2, "APPROVED"), review(3, "COMMENTED", "old")]
        self.assertTrue(approved(answered, "current"))

    def test_latest_substitute_wins(self) -> None:
        """A second substitute review replaces the first, in either direction."""
        self.assertFalse(approved([note(2, *REJECTION), note(1, *APPROVAL)], "current"))
        self.assertTrue(approved([note(2, *APPROVAL), note(1, *REJECTION)], "current"))

    def test_latest_is_the_one_submitted_last(self) -> None:
        """A review begun before another, and so numbered lower, can be given after it.

        Of two given at the same time, the objection stands.
        """
        for approval, objection in (
            (review(3, "APPROVED"), review(2, "CHANGES_REQUESTED")),
            (note(3, *APPROVAL), note(2, *REJECTION)),
        ):
            with self.subTest(approval=approval):
                self.assertTrue(approved([approval, objection], "current"))
                for later in (3, 4):
                    objection["submitted_at"] = minute(later)
                    for reviews in ([approval, objection], [objection, approval]):
                        self.assertFalse(approved(reviews, "current"))

    def test_only_the_objector_clears_its_objection(self) -> None:
        """One model's approval leaves what the other one objected to in force."""
        bot_code = ("Code written by: dependabot[bot]", "Base: master")
        objection = note(1, REJECTION[0], "Reviewer: Codex", *bot_code)
        other = note(2, APPROVAL[0], "Reviewer: Claude", *bot_code)
        withdrawn = note(3, APPROVAL[0], "Reviewer: Codex", *bot_code)
        self.assertFalse(approved([objection, other], "current"))
        self.assertTrue(approved([objection, other, withdrawn], "current"))

    def test_approval_for_another_base_decides_nothing(self) -> None:
        """A review of another diff neither approves nor withdraws an objection."""
        for base in ("main", "release", ""):
            with self.subTest(base=base):
                foreign = note(3, *APPROVAL[:3], f"Base: {base}")
                self.assertFalse(approved([foreign], "current"))
                self.assertTrue(approved([note(1, *APPROVAL), foreign], "current"))
                reviews = [review(1, "APPROVED"), note(2, *REJECTION), foreign]
                self.assertFalse(approved(reviews, "current"))

    def test_objection_holds_whatever_base_it_names(self) -> None:
        """Its reviewer can withdraw one with a mistyped base, or none, like any other."""
        for lines in (REJECTION, REJECTION[:3], (*REJECTION[:3], "Base: mastr")):
            with self.subTest(lines=lines):
                reviews = [review(1, "APPROVED"), note(2, *lines)]
                self.assertFalse(approved(reviews, "current"))
                self.assertTrue(approved([*reviews, note(3, *APPROVAL)], "current"))

    def test_change_of_base_voids_earlier_approvals(self) -> None:
        """They were given for another diff, so only a later one approves this one."""
        for approval in (review(2, "APPROVED"), note(2, *APPROVAL)):
            with self.subTest(approval=approval):
                self.assertTrue(approved([approval], "current", minute(1)))
                for since in (minute(2), minute(3)):
                    self.assertFalse(approved([approval], "current", since))
        renewed = [review(1, "APPROVED"), note(2, *APPROVAL), note(4, *APPROVAL)]
        self.assertTrue(approved(renewed, "current", minute(3)))

    def test_change_of_base_keeps_objections(self) -> None:
        """One stands until its reviewer approves for the new base."""
        for objection, answer, renewal in (
            (review(1, "CHANGES_REQUESTED"), review(2, "APPROVED"), review(5, "APPROVED")),
            (note(1, *REJECTION), note(2, *APPROVAL), note(5, *APPROVAL)),
        ):
            with self.subTest(objection=objection):
                codex_code = ("Code written by: Codex", "Base: master")
                other = note(4, APPROVAL[0], "Reviewer: Claude", *codex_code)
                reviews = [objection, answer, other]
                self.assertFalse(approved(reviews, "current", minute(3)))
                self.assertTrue(approved([*reviews, renewal], "current", minute(3)))

    def test_finds_the_last_change_of_base(self) -> None:
        """A base can change by hand or with its branch; nothing else changes it."""
        self.assertEqual(last_base_change([]), "")
        events: list[Event] = [
            {"event": "base_ref_changed", "created_at": minute(2)},
            {"event": "automatic_base_change_succeeded", "created_at": minute(4)},
            {"event": "base_ref_changed", "created_at": minute(3)},
            {"event": "automatic_base_change_failed", "created_at": minute(5)},
            {"event": "base_ref_force_pushed", "created_at": minute(6)},
        ]
        self.assertEqual(last_base_change(events), minute(4))
        self.assertEqual(last_base_change(events[3:]), "")

    def test_ambiguous_objection_cannot_be_withdrawn(self) -> None:
        """An objection naming two reviewers is credited to neither of them."""
        objection = note(1, *REJECTION, "Reviewer: Claude")
        approvals = [
            note(2, *APPROVAL),
            note(3, APPROVAL[0], "Reviewer: Claude", "Code written by: Codex", APPROVAL[3]),
        ]
        self.assertTrue(approved(approvals, "current"))
        self.assertFalse(approved([objection, *approvals], "current"))

    def test_undecided_note_changes_nothing(self) -> None:
        """A broken approval neither blocks another reviewer nor lifts an objection."""
        broken = note(3, APPROVAL[0])
        self.assertTrue(approved([review(1, "APPROVED"), broken], "current"))
        self.assertTrue(approved([note(1, *APPROVAL), broken], "current"))
        self.assertFalse(approved([review(1, "APPROVED"), note(2, *REJECTION), broken], "current"))

    def test_objection_needs_no_form(self) -> None:
        """Whatever does not plainly approve blocks, even another reviewer's approval."""
        for verdict in ("changes requested", "rejected", "approved, mostly", ""):
            with self.subTest(verdict=verdict):
                objection = note(2, f"Substitute review: {verdict}")
                self.assertFalse(approved([review(1, "APPROVED"), objection], "current"))

    def test_self_review_needs_a_reason(self) -> None:
        """A model may review its own code only by saying why the other could not."""
        for author in ("Codex", "Claude and Codex"):
            with self.subTest(author=author):
                lines = (*APPROVAL[:2], f"Code written by: {author}", APPROVAL[3])
                self.assertFalse(approved([note(1, *lines)], "current"))
                self.assertFalse(approved([note(1, *lines, "Self-review because:")], "current"))
                reason = "Self-review because: Claude had reached its usage limit"
                self.assertTrue(approved([note(1, *lines, reason)], "current"))

    def test_incomplete_substitute_approves_nothing(self) -> None:
        """A note missing or repeating a field, or with an unknown one, is no approval."""
        for lines in (
            APPROVAL[:1],
            APPROVAL[:3],
            (APPROVAL[0], *APPROVAL[2:]),
            (*APPROVAL[:2], APPROVAL[3]),
            (APPROVAL[0], "Reviewer: somebody", *APPROVAL[2:]),
            (APPROVAL[0], "", *APPROVAL[1:]),
            (*APPROVAL, "Substitute Review: changes requested"),
            (*APPROVAL, "Looks good to me"),
            (*APPROVAL, REJECTION[0]),
            (*APPROVAL, "Reviewer: Claude"),
            ("Quoting an earlier note:", *APPROVAL),
        ):
            with self.subTest(lines=lines):
                self.assertFalse(approved([note(1, *lines)], "current"))
        for ending in ("", "\n", "\n\n \n"):
            with self.subTest(ending=ending):
                template = note(1)
                template["body"] = "\n".join(APPROVAL) + ending
                self.assertFalse(approved([template], "current"))

    def test_substitute_is_a_comment_by_the_owner(self) -> None:
        """Other accounts cannot record one, and the owner's approval is not one."""
        other = note(1, *APPROVAL)
        other["user"]["id"] = 1
        self.assertFalse(approved([other], "current"))
        for state in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED", "PENDING"):
            with self.subTest(state=state):
                other = note(1, *APPROVAL)
                other["state"] = state
                self.assertFalse(approved([other], "current"))

    def test_changed_or_closed_pull_request(self) -> None:
        """A push, closure or new base during inspection invalidates the verdict."""
        initial = {"state": "open", "head": {"sha": "current"}, "base": {"ref": "master"}}
        for final in (
            {**initial, "head": {"sha": "new"}},
            {**initial, "state": "closed"},
            {**initial, "base": {"ref": "release"}},
        ):
            with (
                self.subTest(final=final),
                patch("review_approval.api", side_effect=[initial, final]),
                patch("review_approval.pages", side_effect=[[review(1, "APPROVED")], []]),
            ):
                self.assertFalse(refresh("owner/repo", 1, "current"))

    def test_no_approval_for_another_base(self) -> None:
        """A commit status outlives a retarget, so only PRs into master earn one."""
        pull = {"state": "open", "head": {"sha": "current"}, "base": {"ref": "release"}}
        with (
            patch("review_approval.api", return_value=pull),
            patch("review_approval.pages", side_effect=[[review(1, "APPROVED")], []]),
        ):
            self.assertFalse(refresh("owner/repo", 1, "current"))

    def test_reads_when_the_base_changed(self) -> None:
        """The pull request's own history decides which approvals are too old."""
        pull = {"state": "open", "head": {"sha": "current"}, "base": {"ref": "master"}}
        for since, counts in ((1, True), (3, False)):
            events = [{"event": "base_ref_changed", "created_at": minute(since)}]
            with (
                self.subTest(since=since),
                patch("review_approval.api", return_value=pull),
                patch(
                    "review_approval.pages", side_effect=[[review(2, "APPROVED")], events]
                ) as pages,
            ):
                self.assertEqual(refresh("owner/repo", 7, "current"), counts)
                self.assertIn("issues/7/events", pages.call_args.args[0])

    def test_later_page_can_revoke_approval(self) -> None:
        """Read decisions beyond the first API page before publishing success."""
        pull = {"state": "open", "head": {"sha": "current"}, "base": {"ref": "master"}}
        for later_state in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
            reviews = [[review(1, "APPROVED")], [review(2, later_state)]]
            no_events: list[list[Review]] = [[]]
            with (
                self.subTest(later_state=later_state),
                patch("review_approval.api", return_value=pull),
                patch(
                    "review_approval.subprocess.run",
                    side_effect=[
                        subprocess.CompletedProcess(["gh", "api"], 0, stdout=json.dumps(answer))
                        for answer in (reviews, no_events)
                    ],
                ) as run,
            ):
                self.assertEqual(refresh("owner/repo", 1, "current"), later_state == "APPROVED")
                self.assertEqual(run.call_count, 2)
                for command in (arguments.args[0] for arguments in run.call_args_list):
                    self.assertIn("--paginate", command)
                    self.assertIn("--slurp", command)

    def test_api_failure_leaves_pending(self) -> None:
        """Failure to fetch reviews must not leave a previous success in place."""
        with (
            patch(
                "review_approval.pages",
                return_value=[listed(1)],
            ),
            patch(
                "review_approval.refresh",
                side_effect=subprocess.CalledProcessError(1, ["gh", "api"]),
            ),
            patch("review_approval.publish") as publish,
            self.assertRaises(subprocess.CalledProcessError),
        ):
            refresh_all("owner/repo", write=True)
        publish.assert_called_once_with("owner/repo", 1, "current", "pending")

    def test_shared_head_needs_every_pr_approved(self) -> None:
        """Two PRs for the same commit cannot overwrite each other's rejection."""
        pulls = [listed(1), listed(2)]
        for results in ([True, False], [False, True], [True, True]):
            with (
                self.subTest(results=results),
                patch("review_approval.pages", return_value=pulls),
                patch("review_approval.refresh", side_effect=results),
                patch("review_approval.publish") as publish,
            ):
                refresh_all("owner/repo", write=True)
                expected = [call("owner/repo", 1, "current", "pending")]
                if all(results):
                    expected.append(call("owner/repo", 1, "current", "success"))
                self.assertEqual(publish.call_args_list, expected)

    def test_pull_request_into_another_branch_has_no_say(self) -> None:
        """It is cleared like any other, but neither earns a status nor blocks one.

        A status they share leads to the one whose review it waits for.
        """
        pulls = [listed(1, "release"), listed(2), listed(3, "release", head="other")]
        with (
            patch("review_approval.pages", return_value=pulls),
            patch("review_approval.refresh", return_value=True) as refreshed,
            patch("review_approval.publish") as publish,
        ):
            refresh_all("owner/repo", write=True)
        refreshed.assert_called_once_with("owner/repo", 2, "current")
        expected = [
            call("owner/repo", 2, "current", "pending"),
            call("owner/repo", 3, "other", "pending"),
            call("owner/repo", 2, "current", "success"),
        ]
        self.assertEqual(publish.call_args_list, expected)

    def test_dry_run_never_publishes(self) -> None:
        """Local inspection cannot write commit statuses without --publish."""
        with (
            patch(
                "review_approval.pages",
                return_value=[listed(1)],
            ),
            patch("review_approval.refresh", return_value=True),
            patch("review_approval.publish") as publish,
        ):
            refresh_all("owner/repo", write=False)
        publish.assert_not_called()
