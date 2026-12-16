"""Unit tests for the attention domain: filters and attention reasons.

Covers the attention acceptance criteria (spec §4.11 / §5.4 AC-35) with
controlled map data (the public map projection produced by
:mod:`app.scope` and enriched with PRs by :mod:`app.pr`):

* The missing-targets filter returns only confirmed absences (state
  ``missing``), never unverified (``unknown``) or present targets.
* The blocked filter returns elements with known blockers (including
  external dependencies that block them).
* The unmerged-PR filter includes draft, open and closed-without-merge PRs,
  each with its concrete state.
* Filters preserve the initiative/epic/ticket context and never modify the
  persistent scope (the input map is not mutated).
"""

import unittest

from app import attention


def _node(key, status="In Progress", type_="Story", targets=None,
          blockers=(), prs=(), children=(), related=()):
    return {
        "key": key, "title": key, "status": status, "type": type_,
        "url": "https://jira/browse/" + key,
        "targets": targets if targets is not None else
        {"state": "unknown", "values": [], "includes_project": False},
        "blockers": list(blockers), "in_scope": True, "manual": False,
        "prs": list(prs), "children": list(children),
        "related": list(related),
    }


def _pr(repo, number, state):
    return {"kind": "pr", "repo": repo, "number": number, "state": state,
            "url": "https://github.com/%s/pull/%d" % (repo, number),
            "title": "t"}


MAP = {
    "initiatives": [
        _node("OCPSTRAT-4135", status="In Progress", type_="Feature",
              children=[
                  _node("CNTRLPLANE-5197", status="In Progress",
                        type_="Epic",
                        targets={"state": "missing", "values": [],
                                 "includes_project": False},
                        children=[
                            _node("CNTRLPLANE-5198", status="Closed",
                                  prs=[_pr("openshift/hypershift", 10612,
                                           "open")]),
                            _node("CNTRLPLANE-5199", status="In Progress",
                                  prs=[_pr("openshift/hypershift", 10613,
                                           "draft"),
                                       _pr("openshift/release", 20001,
                                           "closed")]),
                            _node("CNTRLPLANE-5200", status="In Progress",
                                  blockers=[{"key": "EXT-1",
                                             "direction": "incoming",
                                             "status": "In Progress",
                                             "reason": "dependencia externa abierta",
                                             "url": "https://jira/browse/EXT-1"}]),
                        ]),
              ]),
        _node("OCPSTRAT-9", status="To Do", type_="Feature",
              targets={"state": "mismatch", "values": ["4.20"],
                       "includes_project": False},
              children=[
                  _node("CNTRLPLANE-6000", status="In Progress",
                        type_="Epic",
                        targets={"state": "unknown", "values": [],
                                 "includes_project": False}),
              ]),
    ],
}


class TestMissingTargets(unittest.TestCase):
    def test_returns_only_confirmed_absences(self):
        out = attention.filter_missing_targets(MAP)
        keys = {r["key"] for r in out}
        # Only the epic with a confirmed missing target (complete query,
        # no value). The mismatch (OCPSTRAT-9) and the unknown
        # (CNTRLPLANE-6000) are NOT confirmed absences.
        self.assertEqual(keys, {"CNTRLPLANE-5197"})

    def test_keeps_context(self):
        out = attention.filter_missing_targets(MAP)
        row = out[0]
        # Context: the initiative and the epic path are preserved.
        self.assertEqual(row["context"],
                         ["OCPSTRAT-4135", "CNTRLPLANE-5197"])
        self.assertEqual(row["key"], "CNTRLPLANE-5197")

    def test_explanation(self):
        out = attention.filter_missing_targets(MAP)
        self.assertEqual(out[0]["reason"], "objetivo ausente")


class TestBlocked(unittest.TestCase):
    def test_returns_known_blockers(self):
        out = attention.filter_blocked(MAP)
        keys = {r["key"] for r in out}
        self.assertEqual(keys, {"CNTRLPLANE-5200"})
        row = out[0]
        self.assertEqual(row["context"],
                         ["OCPSTRAT-4135", "CNTRLPLANE-5197",
                          "CNTRLPLANE-5200"])
        self.assertTrue(row["blockers"])
        self.assertEqual(row["blockers"][0]["key"], "EXT-1")
        self.assertEqual(row["reason"], "bloqueado por dependencia externa")


class TestUnmergedPrs(unittest.TestCase):
    def test_includes_draft_open_and_closed_without_merge(self):
        out = attention.filter_unmerged_prs(MAP)
        prs = {(r["pr"]["repo"], r["pr"]["number"]) for r in out}
        self.assertEqual(prs, {("openshift/hypershift", 10612),
                               ("openshift/hypershift", 10613),
                               ("openshift/release", 20001)})
        states = {(r["pr"]["repo"], r["pr"]["number"]): r["pr"]["state"]
                  for r in out}
        self.assertEqual(states[("openshift/hypershift", 10612)], "open")
        self.assertEqual(states[("openshift/hypershift", 10613)], "draft")
        self.assertEqual(states[("openshift/release", 20001)], "closed")

    def test_excludes_merged(self):
        merged_map = {
            "initiatives": [
                _node("OCPSTRAT-4135", children=[
                    _node("CNTRLPLANE-5198",
                          prs=[_pr("openshift/hypershift", 99, "merged")]),
                ]),
            ],
        }
        self.assertEqual(attention.filter_unmerged_prs(merged_map), [])

    def test_keeps_ticket_context(self):
        out = attention.filter_unmerged_prs(MAP)
        row = next(r for r in out
                   if r["pr"]["number"] == 10612)
        self.assertEqual(row["context"],
                         ["OCPSTRAT-4135", "CNTRLPLANE-5197",
                          "CNTRLPLANE-5198"])
        self.assertEqual(row["reason"], "PR abierto sin fusionar")


class TestNoMutation(unittest.TestCase):
    def test_filters_do_not_modify_the_map(self):
        import copy
        before = copy.deepcopy(MAP)
        attention.filter_missing_targets(MAP)
        attention.filter_blocked(MAP)
        attention.filter_unmerged_prs(MAP)
        self.assertEqual(MAP, before)


class TestAllFilters(unittest.TestCase):
    def test_filter_names(self):
        self.assertEqual(sorted(attention.FILTERS),
                         ["blocked", "missing_targets", "unmerged_prs"])
        # Every filter is callable and accepts a map.
        for name in attention.FILTERS:
            out = attention.FILTERS[name](MAP)
            self.assertIsInstance(out, list)


if __name__ == "__main__":
    unittest.main()
