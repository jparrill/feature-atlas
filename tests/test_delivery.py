"""Unit tests for the delivery domain (pure functions).

Covers the delivery acceptance criteria (spec §4.9 / §5.3 AC-22..AC-28) with
controlled in-memory data (no HTTP, no storage):

* Story/Task delivery requires Closed Jira + every necessary PR merged in a
  valid destination.
* OCPBUGS uses its own workflow (Done/Verified).
* A task legitimately without PR (positive domain evidence) is finished at
  its Jira completion state without any manual mark.
* Uncertainty (PR necessity, destination, or release-branch correspondence)
  is presented as unverifiable, never as a delivery claim.
* A textual reference never makes a PR mandatory by itself.
* Delivery is per element; there is no second global delivery percentage.
"""

import unittest

from app import delivery


def _issue(key, status, type_, parent=None):
    return {"key": key, "title": "t", "status": status, "type": type_,
            "url": "https://jira/browse/" + key, "parent": parent,
            "links": []}


def _pr(repo, number, state, base="main", merged=None):
    if merged is None:
        merged = (state == "merged")
    return {"repo": repo, "number": number, "state": state,
            "base_ref": base, "merged": merged,
            "url": "https://github.com/%s/pull/%d" % (repo, number)}


def _assoc(repo, number, provenance=("dev_link",)):
    return {"repo": repo, "number": number, "provenance": list(provenance)}


# Release-branch correspondence evidence: the configured release "4.19" maps
# to branch "main" in openshift/hypershift and to "release-4.19" in
# openshift/release (per-repository evidence, decisions §5.4 / D-06).
CORRESPONDENCE = {
    "openshift/hypershift": {"4.19": "main"},
    "openshift/release": {"4.19": "release-4.19"},
}


class TestStoryDelivery(unittest.TestCase):
    def test_closed_story_all_required_merged_is_delivered(self):
        issue = _issue("S-1", "Closed", "Story")
        prs = {"openshift/hypershift#1": _pr("openshift/hypershift", 1,
                                             "merged", base="main")}
        assoc = {"S-1": [_assoc("openshift/hypershift", 1)]}
        d = delivery.assess_delivery(issue, assoc, prs, "4.19",
                                     CORRESPONDENCE)
        self.assertEqual(d["state"], delivery.DELIVERED)
        self.assertTrue(d["jira_completed"])

    def test_closed_story_with_open_required_pr(self):
        issue = _issue("S-1", "Closed", "Story")
        prs = {"openshift/hypershift#1": _pr("openshift/hypershift", 1,
                                             "open", base="main")}
        assoc = {"S-1": [_assoc("openshift/hypershift", 1)]}
        d = delivery.assess_delivery(issue, assoc, prs, "4.19",
                                     CORRESPONDENCE)
        self.assertEqual(d["state"], delivery.PENDING_PR)
        self.assertTrue(d["jira_completed"])
        self.assertIn("openshift/hypershift#1", d["pending_prs"])

    def test_closed_story_with_draft_required_pr(self):
        issue = _issue("S-1", "Closed", "Story")
        prs = {"openshift/hypershift#1": _pr("openshift/hypershift", 1,
                                             "draft", base="main")}
        assoc = {"S-1": [_assoc("openshift/hypershift", 1)]}
        d = delivery.assess_delivery(issue, assoc, prs, "4.19",
                                     CORRESPONDENCE)
        self.assertEqual(d["state"], delivery.PENDING_PR)
        self.assertIn("openshift/hypershift#1", d["pending_prs"])

    def test_closed_story_with_closed_unmerged_required_pr(self):
        # The domain decision (``necessary``) marks the PR as required; a
        # PR closed without merging never credits delivery and the concrete
        # PR is identified (spec §4.9, decisions §5.5).
        issue = _issue("S-1", "Closed", "Story")
        prs = {"openshift/release#9": _pr("openshift/release", 9, "closed",
                                          base="release-4.19")}
        assoc = {"S-1": [_assoc("openshift/release", 9)]}
        d = delivery.assess_delivery(issue, assoc, prs, "4.19",
                                     CORRESPONDENCE,
                                     necessary={"S-1": ["openshift/release#9"]})
        self.assertEqual(d["state"], delivery.PENDING_PR)
        self.assertIn("openshift/release#9", d["pending_prs"])
        self.assertTrue(d["jira_completed"])
        self.assertTrue(any(r.get("kind") == "closed_unmerged"
                            for r in d["reasons"]))

    def test_open_story_with_all_required_merged_is_pending_jira(self):
        issue = _issue("S-1", "In Progress", "Story")
        prs = {"openshift/hypershift#1": _pr("openshift/hypershift", 1,
                                             "merged", base="main")}
        assoc = {"S-1": [_assoc("openshift/hypershift", 1)]}
        d = delivery.assess_delivery(issue, assoc, prs, "4.19",
                                     CORRESPONDENCE)
        self.assertEqual(d["state"], delivery.PENDING_JIRA)
        self.assertFalse(d["jira_completed"])


class TestOcpbugsDelivery(unittest.TestCase):
    def test_verified_bug_all_required_merged_is_delivered(self):
        issue = _issue("OCPBUGS-7", "Verified", "Bug")
        prs = {"openshift/hypershift#1": _pr("openshift/hypershift", 1,
                                             "merged", base="main")}
        assoc = {"OCPBUGS-7": [_assoc("openshift/hypershift", 1)]}
        d = delivery.assess_delivery(issue, assoc, prs, "4.19",
                                     CORRESPONDENCE)
        self.assertEqual(d["state"], delivery.DELIVERED)
        self.assertTrue(d["jira_completed"])
        self.assertEqual(d["workflow"], "ocpbugs")

    def test_done_bug_all_required_merged_is_delivered(self):
        issue = _issue("OCPBUGS-8", "Done", "Bug")
        prs = {"openshift/hypershift#1": _pr("openshift/hypershift", 1,
                                             "merged", base="main")}
        assoc = {"OCPBUGS-8": [_assoc("openshift/hypershift", 1)]}
        d = delivery.assess_delivery(issue, assoc, prs, "4.19",
                                     CORRESPONDENCE)
        self.assertEqual(d["state"], delivery.DELIVERED)

    def test_closed_bug_is_not_completed_in_ocpbugs_workflow(self):
        # Closed is not a completion status of the OCPBUGS workflow
        # (Done/Verified); the bug is not completed in Jira.
        issue = _issue("OCPBUGS-9", "Closed", "Bug")
        d = delivery.assess_delivery(issue, {}, {}, "4.19",
                                     CORRESPONDENCE)
        self.assertFalse(d["jira_completed"])


class TestWithoutPr(unittest.TestCase):
    def test_closed_task_without_pr_evidence_is_finished(self):
        # Positive domain evidence that the work is legitimately without PR:
        # a complete, sufficiently covered search found nothing (coverage
        # True, no associations). This is the only way absence proves the
        # condition (decisions §5.5 / D-04).
        issue = _issue("T-1", "Closed", "Task")
        d = delivery.assess_delivery(issue, {}, {}, "4.19",
                                     CORRESPONDENCE,
                                     coverage={"T-1": {"complete": True}})
        self.assertEqual(d["state"], delivery.WITHOUT_PR)
        self.assertTrue(d["jira_completed"])

    def test_open_task_without_pr_is_pending_jira(self):
        issue = _issue("T-1", "To Do", "Task")
        d = delivery.assess_delivery(issue, {}, {}, "4.19",
                                     CORRESPONDENCE,
                                     coverage={"T-1": {"complete": True}})
        self.assertEqual(d["state"], delivery.PENDING_JIRA)

    def test_empty_or_failed_query_does_not_prove_without_pr(self):
        # Coverage False (failed/limited query): absence is NOT evidence of a
        # legitimate no-PR task; delivery is unverifiable, never delivered.
        issue = _issue("T-1", "Closed", "Task")
        d = delivery.assess_delivery(issue, {}, {}, "4.19",
                                     CORRESPONDENCE,
                                     coverage={"T-1": {"complete": False}})
        self.assertEqual(d["state"], delivery.UNVERIFIABLE)

    def test_never_queried_is_unverifiable(self):
        # No coverage recorded at all: the query never ran.
        issue = _issue("T-1", "Closed", "Task")
        d = delivery.assess_delivery(issue, {}, {}, "4.19",
                                     CORRESPONDENCE)
        self.assertEqual(d["state"], delivery.UNVERIFIABLE)


class TestNecessityAndBranches(unittest.TestCase):
    def test_textual_reference_associated_pr_counts_as_required(self):
        # Association by text is EVIDENCE of a real relationship and, per the
        # approved rule (spec §4.9 table), the associated PRs form the
        # necessary set: a text-associated open PR in a valid destination
        # makes delivery pending and identifies the PR. (The deferred
        # decision D-05 is about distinguishing mandatory/superseded PRs
        # within a larger set, not about ignoring an associated PR.)
        issue = _issue("S-1", "Closed", "Story")
        prs = {"openshift/hypershift#1": _pr("openshift/hypershift", 1,
                                             "open", base="main")}
        assoc_text = {"S-1": [_assoc("openshift/hypershift", 1,
                                     provenance=("text",))]}
        d = delivery.assess_delivery(issue, assoc_text, prs, "4.19",
                                     CORRESPONDENCE,
                                     coverage={"S-1": {"complete": True}})
        self.assertEqual(d["state"], delivery.PENDING_PR)
        self.assertIn("openshift/hypershift#1", d["pending_prs"])

    def test_necessary_pr_open_is_pending(self):
        # Once the domain decision marks the PR as necessary (``necessary``),
        # an open PR in a valid destination makes delivery pending and
        # identifies the concrete PR (AC-22).
        issue = _issue("S-1", "Closed", "Story")
        prs = {"openshift/hypershift#1": _pr("openshift/hypershift", 1,
                                             "open", base="main")}
        assoc = {"S-1": [_assoc("openshift/hypershift", 1)]}
        d = delivery.assess_delivery(issue, assoc, prs, "4.19",
                                     CORRESPONDENCE,
                                     necessary={"S-1": ["openshift/hypershift#1"]})
        self.assertEqual(d["state"], delivery.PENDING_PR)
        self.assertIn("openshift/hypershift#1", d["pending_prs"])

    def test_necessary_overrides_association_set(self):
        # The domain decision restricts the required set: an associated PR
        # not in ``necessary`` (e.g. a superseded test PR) is not required,
        # so its non-merge does not block delivery.
        issue = _issue("S-1", "Closed", "Story")
        prs = {"openshift/hypershift#1": _pr("openshift/hypershift", 1,
                                             "merged", base="main"),
               "openshift/release#9": _pr("openshift/release", 9, "closed",
                                          base="release-4.19")}
        assoc = {"S-1": [_assoc("openshift/hypershift", 1),
                         _assoc("openshift/release", 9)]}
        d = delivery.assess_delivery(issue, assoc, prs, "4.19",
                                     CORRESPONDENCE,
                                     necessary={"S-1": ["openshift/hypershift#1"]})
        self.assertEqual(d["state"], delivery.DELIVERED)

    def test_necessary_pr_merged_in_incompatible_branch(self):
        # The only necessary PR merged in a branch that does not correspond
        # to the release: delivery is not credited and the reason is shown
        # (AC-27).
        issue = _issue("S-1", "Closed", "Story")
        prs = {"openshift/hypershift#1": _pr("openshift/hypershift", 1,
                                             "merged", base="release-4.20")}
        assoc = {"S-1": [_assoc("openshift/hypershift", 1)]}
        d = delivery.assess_delivery(issue, assoc, prs, "4.19",
                                     CORRESPONDENCE,
                                     necessary={"S-1": ["openshift/hypershift#1"]})
        self.assertEqual(d["state"], delivery.BRANCH_INCOMPATIBLE)
        self.assertTrue(any("release-4.20" in r["reason"]
                            for r in d["reasons"]))

    def test_necessary_pr_merged_in_valid_branch_is_delivered(self):
        issue = _issue("S-1", "Closed", "Story")
        prs = {"openshift/release#9": _pr("openshift/release", 9, "merged",
                                          base="release-4.19")}
        assoc = {"S-1": [_assoc("openshift/release", 9)]}
        d = delivery.assess_delivery(issue, assoc, prs, "4.19",
                                     CORRESPONDENCE,
                                     necessary={"S-1": ["openshift/release#9"]})
        self.assertEqual(d["state"], delivery.DELIVERED)

    def test_no_correspondence_evidence_is_unverifiable(self):
        # No release-branch correspondence evidence for the repo: a valid
        # destination cannot be established, so delivery is unverifiable
        # (D-06) even when the necessary PR is merged.
        issue = _issue("S-1", "Closed", "Story")
        prs = {"other/repo#1": _pr("other/repo", 1, "merged", base="main")}
        assoc = {"S-1": [_assoc("other/repo", 1)]}
        d = delivery.assess_delivery(issue, assoc, prs, "4.19",
                                     CORRESPONDENCE,
                                     necessary={"S-1": ["other/repo#1"]})
        self.assertEqual(d["state"], delivery.UNVERIFIABLE)

    def test_pending_backport_reason(self):
        # A necessary PR open in a valid release-branch destination is a
        # pending backport: delivery is pending and the reason is recorded.
        issue = _issue("S-1", "Closed", "Story")
        prs = {"openshift/release#9": _pr("openshift/release", 9, "open",
                                          base="release-4.19")}
        assoc = {"S-1": [_assoc("openshift/release", 9)]}
        d = delivery.assess_delivery(issue, assoc, prs, "4.19",
                                     CORRESPONDENCE,
                                     necessary={"S-1": ["openshift/release#9"]})
        self.assertEqual(d["state"], delivery.BACKPORT_PENDING)
        self.assertTrue(any(r.get("kind") == "backport" for r in d["reasons"]))


class TestShape(unittest.TestCase):
    def test_no_global_delivery_percentage(self):
        # Delivery is per element; the module exposes no global percentage.
        issue = _issue("S-1", "Closed", "Story")
        d = delivery.assess_delivery(issue, {}, {}, "4.19",
                                     CORRESPONDENCE)
        self.assertNotIn("percent", d)
        self.assertNotIn("global", d)

    def test_delivery_never_depends_on_pr_data_for_jira_state(self):
        # jira_completed depends only on the Jira state/type, never on PRs.
        open_issue = _issue("S-1", "In Progress", "Story")
        prs = {"openshift/hypershift#1": _pr("openshift/hypershift", 1,
                                             "merged", base="main")}
        assoc = {"S-1": [_assoc("openshift/hypershift", 1)]}
        d = delivery.assess_delivery(open_issue, assoc, prs, "4.19",
                                     CORRESPONDENCE)
        self.assertFalse(d["jira_completed"])
        self.assertEqual(d["state"], delivery.PENDING_JIRA)


if __name__ == "__main__":
    unittest.main()
