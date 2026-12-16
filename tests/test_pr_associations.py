"""Unit tests for the PR association domain (pure functions, TQ-0004).

Covers: exact Jira-key extraction with word-boundary limits (no partial
matches), explicit dev-link provenance, textual provenance, multiple-evidence
merging into one logical association, the four verification states
(unverified/absent/unverifiable/verified) with the rule that a limited,
partial or unauthorized search is never "absent", PR node projection (four
states, signals left None when unavailable), shared-PR single identity and
deduplicated counts.
"""

import unittest

from app import github as githubmod
from app import pr as prmod


def _pr(repo="openshift/hypershift", number=10612, title="", body="",
        state="open", base_ref="main", head_ref="feature/x",
        review=None, checks=None, mergeable=True, mergeable_state="clean",
        url=""):
    return {
        "repo": repo, "number": number, "title": title, "body": body,
        "state": state, "base_ref": base_ref, "head_ref": head_ref,
        "merged": state == "merged", "draft": state == "draft",
        "url": url or f"https://github.com/{repo}/pull/{number}",
        "review": review, "checks": checks,
        "mergeable": mergeable, "mergeable_state": mergeable_state,
        "conflict": githubmod._conflict(mergeable, mergeable_state),
        "updated_at": "2026-12-01T00:00:00Z",
    }


class TestKeyExtraction(unittest.TestCase):
    def test_exact_key_in_title(self):
        self.assertEqual(prmod.extract_jira_keys("Fix CNTRLPLANE-5200 lb"),
                         {"CNTRLPLANE-5200"})

    def test_no_partial_match_longer(self):
        # CNTRLPLANE-520 must NOT match inside CNTRLPLANE-5200.
        self.assertNotIn("CNTRLPLANE-520",
                         prmod.extract_jira_keys("CNTRLPLANE-5200 done"))

    def test_no_partial_match_shorter(self):
        # CNTRLPLANE-5200 must NOT match inside CNTRLPLANE-52000.
        self.assertNotIn("CNTRLPLANE-5200",
                         prmod.extract_jira_keys("CNTRLPLANE-52000 done"))

    def test_multiple_keys_in_body(self):
        text = ("Closes CNTRLPLANE-5200 and CNTRLPLANE-5276.\n"
                "Also see OCPSTRAT-4135.")
        self.assertEqual(prmod.extract_jira_keys(text),
                         {"CNTRLPLANE-5200", "CNTRLPLANE-5276",
                          "OCPSTRAT-4135"})

    def test_empty_text(self):
        self.assertEqual(prmod.extract_jira_keys(""), set())
        self.assertEqual(prmod.extract_jira_keys(None), set())

    def test_key_at_boundaries(self):
        # Key at start and end of string is matched.
        self.assertEqual(prmod.extract_jira_keys("(CNTRLPLANE-5200)"),
                         {"CNTRLPLANE-5200"})

    def test_pr_references_keys_uses_title_and_body(self):
        pr = _pr(title="CNTRLPLANE-5200 fix", body="refs OCPSTRAT-4135")
        self.assertEqual(prmod.pr_references_keys(pr),
                         {"CNTRLPLANE-5200", "OCPSTRAT-4135"})


class TestBuildAssociations(unittest.TestCase):
    def test_dev_link_provenance(self):
        prs = [_pr(number=10612)]
        dev = {"CNTRLPLANE-5276": [{"repo": "openshift/hypershift",
                                    "number": 10612}]}
        out = prmod.build_associations(prs, dev, ["CNTRLPLANE-5276"])
        self.assertEqual(
            out["CNTRLPLANE-5276"][0]["provenance"], ["dev_link"])

    def test_text_provenance(self):
        prs = [_pr(number=10612, title="Fix CNTRLPLANE-5200")]
        out = prmod.build_associations(prs, {}, ["CNTRLPLANE-5200"])
        self.assertEqual(
            out["CNTRLPLANE-5200"][0]["provenance"], ["text"])

    def test_shared_pr_multiple_evidences_one_association(self):
        # Same PR associated to two keys via two different evidences.
        prs = [_pr(number=10612, title="Fix CNTRLPLANE-5200")]
        dev = {"CNTRLPLANE-5276": [{"repo": "openshift/hypershift",
                                    "number": 10612}]}
        out = prmod.build_associations(prs, dev,
                                       ["CNTRLPLANE-5200", "CNTRLPLANE-5276"])
        # Two separate logical associations (one per key), each with its
        # own provenance.
        self.assertEqual(out["CNTRLPLANE-5200"][0]["provenance"], ["text"])
        self.assertEqual(out["CNTRLPLANE-5276"][0]["provenance"], ["dev_link"])

    def test_same_key_two_evidences_merged(self):
        # One key, one PR, both a dev link and a text reference: a single
        # logical association keeping both provenances.
        prs = [_pr(number=10612, title="Fix CNTRLPLANE-5276")]
        dev = {"CNTRLPLANE-5276": [{"repo": "openshift/hypershift",
                                    "number": 10612}]}
        out = prmod.build_associations(prs, dev, ["CNTRLPLANE-5276"])
        self.assertEqual(len(out["CNTRLPLANE-5276"]), 1)
        self.assertEqual(out["CNTRLPLANE-5276"][0]["provenance"],
                         ["dev_link", "text"])

    def test_only_scope_keys_associated(self):
        prs = [_pr(number=1, title="Refs CNTRLPLANE-9999")]
        out = prmod.build_associations(prs, {}, ["CNTRLPLANE-5200"])
        self.assertEqual(out, {})

    def test_empty(self):
        self.assertEqual(prmod.build_associations([], {}, []), {})


class TestVerificationStates(unittest.TestCase):
    def test_verified_when_present(self):
        self.assertEqual(
            prmod.association_state(
                {"repo": "r", "number": 1}, {"complete": True}),
            prmod.VERIFIED)

    def test_absent_only_when_complete(self):
        self.assertEqual(
            prmod.association_state(None, {"complete": True}),
            prmod.ABSENT)

    def test_unverifiable_when_limited(self):
        # A limited/partial search is never "absent".
        self.assertEqual(
            prmod.association_state(None, {"complete": False}),
            prmod.UNVERIFIABLE)

    def test_unverified_when_never_queried(self):
        self.assertEqual(prmod.association_state(None, None),
                         prmod.UNVERIFIED)


class TestPrNode(unittest.TestCase):
    def test_node_identity_and_state(self):
        node = prmod.pr_node(_pr(state="merged"), [])
        self.assertEqual(node["kind"], "pr")
        self.assertEqual(node["repo"], "openshift/hypershift")
        self.assertEqual(node["number"], 10612)
        self.assertTrue(node["url"].endswith("/pull/10612"))
        self.assertEqual(node["state"], "merged")

    def test_four_states(self):
        for state in ("draft", "open", "merged", "closed"):
            node = prmod.pr_node(_pr(state=state), [])
            self.assertEqual(node["state"], state)

    def test_unavailable_signals_stay_none(self):
        node = prmod.pr_node(_pr(), [])
        self.assertIsNone(node["review"])
        self.assertIsNone(node["checks"])

    def test_conflict_blocks_when_dirty(self):
        node = prmod.pr_node(_pr(mergeable=False, mergeable_state="dirty"), [])
        self.assertTrue(node["conflict"])
        self.assertIn({"kind": "conflict", "reason": "conflictos de fusión"},
                      node["blockers"])

    def test_ci_failure_blocks(self):
        checks = {"total": 3, "completed": 3,
                  "statuses": {"success": 1, "failure": 2}}
        node = prmod.pr_node(_pr(checks=checks), [])
        self.assertIn({"kind": "ci", "reason": "CI fallida"}, node["blockers"])

    def test_provenance_and_keys(self):
        node = prmod.pr_node(_pr(), [{"key": "CNTRLPLANE-5200",
                                      "provenance": ["text"]}])
        self.assertEqual(node["provenance"], ["text"])
        self.assertEqual(node["keys"], ["CNTRLPLANE-5200"])


class TestAttachAndCounts(unittest.TestCase):
    MAP = {
        "initiatives": [{
            "key": "OCPSTRAT-4135", "children": [{
                "key": "CNTRLPLANE-5197", "children": [
                    {"key": "CNTRLPLANE-5200", "children": [],
                     "related": []},
                    {"key": "CNTRLPLANE-5276", "children": [],
                     "related": []},
                ],
                "related": [],
            }],
            "related": [],
        }],
    }

    def test_shared_pr_single_identity_counted_once(self):
        prs = {"openshift/hypershift#10612": _pr()}
        assoc = {
            "CNTRLPLANE-5200": [{"repo": "openshift/hypershift",
                                 "number": 10612, "provenance": ["text"]}],
            "CNTRLPLANE-5276": [{"repo": "openshift/hypershift",
                                 "number": 10612, "provenance": ["dev_link"]}],
        }
        cov = {"CNTRLPLANE-5200": {"complete": True},
               "CNTRLPLANE-5276": {"complete": True}}
        out = prmod.attach_prs(self.MAP, prs, assoc, cov)
        s5200 = out["initiatives"][0]["children"][0]["children"][0]
        s5276 = out["initiatives"][0]["children"][0]["children"][1]
        self.assertEqual(len(s5200["prs"]), 1)
        self.assertEqual(len(s5276["prs"]), 1)
        # Same identity in both, different provenance per association.
        self.assertEqual(s5200["prs"][0]["provenance"], ["text"])
        self.assertEqual(s5276["prs"][0]["provenance"], ["dev_link"])
        # Counted once in the aggregate.
        self.assertEqual(prmod.pr_counts(out)["pr_total"], 1)
        # Both verified.
        self.assertEqual(s5200["pr_state"], prmod.VERIFIED)
        self.assertEqual(s5276["pr_state"], prmod.VERIFIED)

    def test_pr_state_absent_when_complete_no_prs(self):
        out = prmod.attach_prs(self.MAP, {}, {},
                               {"CNTRLPLANE-5200": {"complete": True}})
        s5200 = out["initiatives"][0]["children"][0]["children"][0]
        self.assertEqual(s5200["pr_state"], prmod.ABSENT)

    def test_pr_state_unverifiable_when_limited(self):
        out = prmod.attach_prs(self.MAP, {}, {},
                               {"CNTRLPLANE-5200": {"complete": False}})
        s5200 = out["initiatives"][0]["children"][0]["children"][0]
        self.assertEqual(s5200["pr_state"], prmod.UNVERIFIABLE)

    def test_pr_state_unverified_when_never_queried(self):
        out = prmod.attach_prs(self.MAP, {}, {}, {})
        s5200 = out["initiatives"][0]["children"][0]["children"][0]
        self.assertEqual(s5200["pr_state"], prmod.UNVERIFIED)

    def test_input_not_mutated(self):
        import copy
        before = copy.deepcopy(self.MAP)
        prmod.attach_prs(self.MAP, {"openshift/hypershift#10612": _pr()},
                         {"CNTRLPLANE-5200": [
                             {"repo": "openshift/hypershift",
                              "number": 10612, "provenance": ["text"]}]},
                         {"CNTRLPLANE-5200": {"complete": True}})
        self.assertEqual(self.MAP, before)


if __name__ == "__main__":
    unittest.main()
