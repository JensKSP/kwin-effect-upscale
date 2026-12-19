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
    Review,
    approved,
    refresh,
    refresh_all,
)


def review(identifier: int, state: str, head: str = "current") -> Review:
    """Construct GitHub review metadata, with no trusted body text."""
    return {
        "id": identifier,
        "user": {"id": CODERABBIT_ID, "login": "coderabbitai[bot]", "type": "Bot"},
        "state": state,
        "commit_id": head,
        "body": "",
    }


def note(identifier: int, *lines: str, head: str = "current") -> Review:
    """Construct a substitute review as an agent records it under the owner's account."""
    return {
        "id": identifier,
        "user": {"id": OWNER_ID, "login": "JensKSP", "type": "User"},
        "state": "COMMENTED",
        "commit_id": head,
        "body": "\r\n".join((*lines, "", "Read the whole diff.")),
    }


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
                self.assertFalse(approved([review(1, state)], "current", "master"))
        self.assertFalse(approved([], "current", "master"))
        self.assertFalse(approved([review(1, "APPROVED", "old")], "current", "master"))
        self.assertTrue(approved([review(1, "APPROVED")], "current", "master"))

    def test_rejects_other_identities(self) -> None:
        """Only the authenticated bot account counts, regardless of display name."""
        other = review(1, "APPROVED")
        other["user"]["id"] = 1
        self.assertFalse(approved([other], "current", "master"))
        other = review(1, "APPROVED")
        other["user"]["type"] = "User"
        self.assertFalse(approved([other], "current", "master"))

    def test_latest_decision_wins(self) -> None:
        """Revocation blocks an old approval; later comments do not revoke it."""
        for state in ("CHANGES_REQUESTED", "DISMISSED"):
            with self.subTest(state=state):
                self.assertFalse(
                    approved([review(2, state), review(1, "APPROVED")], "current", "master")
                )
                self.assertTrue(
                    approved([review(2, "APPROVED"), review(1, state)], "current", "master")
                )
        self.assertTrue(
            approved([review(1, "APPROVED"), review(2, "COMMENTED")], "current", "master")
        )

    def test_substitute_stands_in_for_a_missing_verdict(self) -> None:
        """A substitute counts when the bot is silent, dismissed or behind."""
        self.assertTrue(approved([note(1, *APPROVAL)], "current", "master"))
        self.assertTrue(approved([review(1, "DISMISSED"), note(2, *APPROVAL)], "current", "master"))
        outdated = review(1, "CHANGES_REQUESTED", "old")
        self.assertTrue(approved([outdated, note(2, *APPROVAL)], "current", "master"))
        self.assertFalse(approved([note(1, *APPROVAL, head="old")], "current", "master"))

    def test_any_change_request_blocks(self) -> None:
        """Neither reviewer can overrule the other's objection to this head."""
        for identifiers in ((1, 2), (2, 1)):
            with self.subTest(identifiers=identifiers):
                bot, substitute = identifiers
                self.assertFalse(
                    approved(
                        [review(bot, "CHANGES_REQUESTED"), note(substitute, *APPROVAL)],
                        "current",
                        "master",
                    )
                )
                self.assertFalse(
                    approved(
                        [review(bot, "APPROVED"), note(substitute, *REJECTION)], "current", "master"
                    )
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
                self.assertFalse(
                    approved([objection, later, note(3, *APPROVAL)], "current", "master")
                )
        answered = [objection, review(2, "APPROVED"), review(3, "COMMENTED", "old")]
        self.assertTrue(approved(answered, "current", "master"))

    def test_latest_substitute_wins(self) -> None:
        """A second substitute review replaces the first, in either direction."""
        self.assertFalse(approved([note(2, *REJECTION), note(1, *APPROVAL)], "current", "master"))
        self.assertTrue(approved([note(2, *APPROVAL), note(1, *REJECTION)], "current", "master"))

    def test_only_the_objector_clears_its_objection(self) -> None:
        """One model's approval leaves what the other one objected to in force."""
        bot_code = ("Code written by: dependabot[bot]", "Base: master")
        objection = note(1, REJECTION[0], "Reviewer: Codex", *bot_code)
        other = note(2, APPROVAL[0], "Reviewer: Claude", *bot_code)
        withdrawn = note(3, APPROVAL[0], "Reviewer: Codex", *bot_code)
        self.assertFalse(approved([objection, other], "current", "master"))
        self.assertTrue(approved([objection, other, withdrawn], "current", "master"))

    def test_substitute_counts_for_the_reviewed_base_only(self) -> None:
        """A retargeted PR shows other changes, which nobody has reviewed yet."""
        self.assertFalse(approved([note(1, *APPROVAL)], "current", "release"))
        self.assertFalse(approved([note(1, *REJECTION)], "current", "release"))

    def test_withdrawn_objection_stays_withdrawn(self) -> None:
        """A new base needs a new approval, not a second withdrawal."""
        withdrawn = [note(1, *REJECTION), note(2, *APPROVAL)]
        self.assertFalse(approved(withdrawn, "current", "release"))
        other = note(3, APPROVAL[0], "Reviewer: Claude", "Code written by: Codex", "Base: release")
        self.assertTrue(approved([*withdrawn, other], "current", "release"))

    def test_approval_for_another_base_withdraws_nothing(self) -> None:
        """A mistyped or foreign base leaves the reviewer's own objection in force."""
        mistyped = note(3, *APPROVAL[:3], "Base: main")
        reviews = [review(1, "APPROVED"), note(2, *REJECTION), mistyped]
        self.assertFalse(approved(reviews, "current", "master"))
        self.assertTrue(approved([*reviews, note(4, *APPROVAL)], "current", "master"))

    def test_ambiguous_objection_cannot_be_withdrawn(self) -> None:
        """An objection naming two reviewers is credited to neither of them."""
        objection = note(1, *REJECTION, "Reviewer: Claude")
        approvals = [
            note(2, *APPROVAL),
            note(3, APPROVAL[0], "Reviewer: Claude", "Code written by: Codex", APPROVAL[3]),
        ]
        self.assertTrue(approved(approvals, "current", "master"))
        self.assertFalse(approved([objection, *approvals], "current", "master"))

    def test_undecided_note_changes_nothing(self) -> None:
        """A broken approval neither blocks another reviewer nor lifts an objection."""
        broken = note(3, APPROVAL[0])
        self.assertTrue(approved([review(1, "APPROVED"), broken], "current", "master"))
        self.assertTrue(approved([note(1, *APPROVAL), broken], "current", "master"))
        self.assertFalse(
            approved([review(1, "APPROVED"), note(2, *REJECTION), broken], "current", "master")
        )

    def test_objection_needs_no_form(self) -> None:
        """Whatever does not plainly approve blocks, even another reviewer's approval."""
        for verdict in ("changes requested", "rejected", "approved, mostly", ""):
            with self.subTest(verdict=verdict):
                objection = note(2, f"Substitute review: {verdict}")
                self.assertFalse(approved([review(1, "APPROVED"), objection], "current", "master"))

    def test_self_review_needs_a_reason(self) -> None:
        """A model may review its own code only by saying why the other could not."""
        for author in ("Codex", "Claude and Codex"):
            with self.subTest(author=author):
                lines = (*APPROVAL[:2], f"Code written by: {author}", APPROVAL[3])
                self.assertFalse(approved([note(1, *lines)], "current", "master"))
                self.assertFalse(
                    approved([note(1, *lines, "Self-review because:")], "current", "master")
                )
                reason = "Self-review because: Claude had reached its usage limit"
                self.assertTrue(approved([note(1, *lines, reason)], "current", "master"))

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
                self.assertFalse(approved([note(1, *lines)], "current", "master"))
        for ending in ("", "\n", "\n\n \n"):
            with self.subTest(ending=ending):
                template = note(1)
                template["body"] = "\n".join(APPROVAL) + ending
                self.assertFalse(approved([template], "current", "master"))

    def test_substitute_is_a_comment_by_the_owner(self) -> None:
        """Other accounts cannot record one, and the owner's approval is not one."""
        other = note(1, *APPROVAL)
        other["user"]["id"] = 1
        self.assertFalse(approved([other], "current", "master"))
        for state in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED", "PENDING"):
            with self.subTest(state=state):
                other = note(1, *APPROVAL)
                other["state"] = state
                self.assertFalse(approved([other], "current", "master"))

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
                patch("review_approval.pages", return_value=[review(1, "APPROVED")]),
            ):
                self.assertFalse(refresh("owner/repo", 1, "current"))

    def test_later_page_can_revoke_approval(self) -> None:
        """Read decisions beyond the first API page before publishing success."""
        pull = {"state": "open", "head": {"sha": "current"}, "base": {"ref": "master"}}
        for later_state in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
            with (
                self.subTest(later_state=later_state),
                patch("review_approval.api", return_value=pull),
                patch(
                    "review_approval.subprocess.run",
                    return_value=subprocess.CompletedProcess(
                        ["gh", "api"],
                        0,
                        stdout=json.dumps([[review(1, "APPROVED")], [review(2, later_state)]]),
                    ),
                ) as run,
            ):
                self.assertEqual(refresh("owner/repo", 1, "current"), later_state == "APPROVED")
                command = run.call_args.args[0]
                self.assertIn("--paginate", command)
                self.assertIn("--slurp", command)

    def test_api_failure_leaves_pending(self) -> None:
        """Failure to fetch reviews must not leave a previous success in place."""
        with (
            patch(
                "review_approval.pages",
                return_value=[{"number": 1, "head": {"sha": "current"}}],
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
        pulls = [{"number": number, "head": {"sha": "current"}} for number in (1, 2)]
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

    def test_dry_run_never_publishes(self) -> None:
        """Local inspection cannot write commit statuses without --publish."""
        with (
            patch(
                "review_approval.pages",
                return_value=[{"number": 1, "head": {"sha": "current"}}],
            ),
            patch("review_approval.refresh", return_value=True),
            patch("review_approval.publish") as publish,
        ):
            refresh_all("owner/repo", write=False)
        publish.assert_not_called()
