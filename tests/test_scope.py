"""Unit tests for the Jira scope domain (pure functions).

Covers the acceptance criteria for TQ-0003 using a controlled in-memory
Jira source (no HTTP): hierarchy discovery, scope rules, related links,
external blockers, manual additions, deduplication, release targets and the
public counts. A second initiative with different identifiers exercises the
same rules, and inverse/repeated references are checked.
"""

import unittest

from app import progress, scope


def _issue(key, title, status, type_, parent=None, links=(),
           target_versions=None):
    return {
        "key": key, "title": title, "status": status, "type": type_,
        "url": "https://jira.svc.redhat.com/browse/" + key,
        "parent": parent, "links": list(links),
        "target_versions": target_versions,
    }


# The controlled reference scenario: OCPSTRAT-4135 -> CNTRLPLANE-5197 (epic)
# -> 5 stories + 1 task; a docs epic related via "is documented by"; an
# external blocker; a generic related ticket; a bug reachable both as a
# manual root and under the epic.
SCENARIO = {
    "OCPSTRAT-4135": _issue(
        "OCPSTRAT-4135", "Deterministic LB IP, Day 1", "In Progress", "Feature",
        links=[
            {"key": "OSDOCS-24798", "name": "is documented by", "outgoing": False},
            {"key": "EXT-1", "name": "relates to", "outgoing": True},
            {"key": "BLOCKER-9", "name": "blocks", "outgoing": True},
        ],
        target_versions=["OCP 4.19"]),
    "CNTRLPLANE-5197": _issue(
        "CNTRLPLANE-5197", "Dev epic", "In Progress", "Epic",
        parent="OCPSTRAT-4135", target_versions=None),
    "CNTRLPLANE-5198": _issue(
        "CNTRLPLANE-5198", "story 1", "Closed", "Story",
        parent="CNTRLPLANE-5197",
        links=[{"key": "BLOCKER-9", "name": "is blocked by", "outgoing": False}],
        target_versions=["OCP 4.19"]),
    "CNTRLPLANE-5199": _issue(
        "CNTRLPLANE-5199", "story 2", "In Progress", "Story",
        parent="CNTRLPLANE-5197", target_versions=["OCP 4.20"]),
    "CNTRLPLANE-5200": _issue(
        "CNTRLPLANE-5200", "story 3", "To Do", "Story",
        parent="CNTRLPLANE-5197", target_versions=[]),
    "CNTRLPLANE-5201": _issue(
        "CNTRLPLANE-5201", "story 4", "To Do", "Story",
        parent="CNTRLPLANE-5197", target_versions=["OCP 4.19"]),
    "CNTRLPLANE-5202": _issue(
        "CNTRLPLANE-5202", "story 5", "To Do", "Story",
        parent="CNTRLPLANE-5197", target_versions=["OCP 4.19", "OCP 4.20"]),
    "CNTRLPLANE-5276": _issue(
        "CNTRLPLANE-5276", "task", "In Progress", "Task",
        parent="CNTRLPLANE-5197", target_versions=["OCP 4.19"]),
    "OSDOCS-24798": _issue(
        "OSDOCS-24798", "Docs epic", "New", "Epic",
        target_versions=["OCP 4.19"]),
    "EXT-1": _issue(
        "EXT-1", "external related", "In Progress", "Story",
        target_versions=["OCP 4.19"]),
    "BLOCKER-9": _issue(
        "BLOCKER-9", "external blocker", "In Progress", "Story",
        target_versions=["OCP 4.19"]),
    "OCPBUGS-777": _issue(
        "OCPBUGS-777", "bug", "Verified", "Bug",
        parent="CNTRLPLANE-5197", target_versions=["OCP 4.19"]),
}


class _Source:
    """In-memory client + children listing over an issue dict."""

    def __init__(self, issues):
        self.issues = issues

    def fetch(self, key):
        return self.issues[key]

    def list_children(self, key):
        return sorted(k for k, v in self.issues.items()
                      if v.get("parent") == key)


def discover_scenario(manual=()):
    src = _Source(SCENARIO)
    disc = scope.discover(src.fetch, src.list_children,
                          ["OCPSTRAT-4135"], manual=list(manual))
    sc = scope.compute_scope(disc, roots=["OCPSTRAT-4135"],
                             manual=list(manual))
    m = scope.build_map(disc, sc, "OCP 4.19")
    return disc, sc, m


class TestDiscovery(unittest.TestCase):
    def test_link_before_hierarchy_shared_branch_and_cycle(self):
        children = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": ["T", "A"]}
        links = {"A": [{"name": "relates to", "key": "D"}],
                 "D": [{"name": "is documented by", "key": "DOC"}]}
        disc = scope.discover(lambda k: _issue(k, k, "Closed", "Story" if k == "T" else "Epic",
                                               links=links.get(k, [])),
                              lambda k: children.get(k, []), ["A"])
        result = scope.build_map(disc, scope.compute_scope(disc, ["A"]), "1")
        progress.annotate_branches(result, disc)
        root = result["initiatives"][0]
        self.assertEqual(root["progress"]["completed"], 1)
        for branch in root["children"]:
            shared = branch["children"][0]
            self.assertEqual([c["key"] for c in shared["children"]], ["T"])
            self.assertEqual(shared["related"][0]["key"], "DOC")

    def test_discovers_hierarchy_without_individual_refs(self):
        disc, sc, _ = discover_scenario()
        scope_set = {k for k, v in sc.items() if v["in_scope"]}
        expected = {"OCPSTRAT-4135", "CNTRLPLANE-5197", "CNTRLPLANE-5198",
                    "CNTRLPLANE-5199", "CNTRLPLANE-5200", "CNTRLPLANE-5201",
                    "CNTRLPLANE-5202", "CNTRLPLANE-5276", "OCPBUGS-777"}
        self.assertEqual(scope_set, expected)

    def test_docs_epic_is_related_not_scope(self):
        _, sc, _ = discover_scenario()
        self.assertFalse(sc["OSDOCS-24798"]["in_scope"])

    def test_sharing_release_does_not_incorporate(self):
        # EXT-1 and BLOCKER-9 share the release but are only linked.
        _, sc, _ = discover_scenario()
        self.assertFalse(sc["EXT-1"]["in_scope"])
        self.assertFalse(sc["BLOCKER-9"]["in_scope"])

    def test_other_initiative_same_rules(self):
        # A different initiative (different identifiers) with the same shape.
        other = {
            "OSPS-100": _issue("OSPS-100", "root", "In Progress", "Feature",
                               target_versions=["OCP 4.19"]),
            "OSPS-101": _issue("OSPS-101", "epic", "In Progress", "Epic",
                               parent="OSPS-100"),
            "OSPS-102": _issue("OSPS-102", "story", "To Do", "Story",
                               parent="OSPS-101"),
        }
        src = _Source(other)
        disc = scope.discover(src.fetch, src.list_children, ["OSPS-100"])
        sc = scope.compute_scope(disc, roots=["OSPS-100"])
        scope_set = {k for k, v in sc.items() if v["in_scope"]}
        self.assertEqual(scope_set, {"OSPS-100", "OSPS-101", "OSPS-102"})


class TestMapAndCounts(unittest.TestCase):
    def test_counts_deduplicated(self):
        _, _, m = discover_scenario(manual=["OCPBUGS-777"])
        c = scope.scope_counts(m)
        self.assertEqual(c, {"scope_total": 9, "related_total": 2,
                             "initiatives_total": 1})

    def test_related_out_of_scope(self):
        _, _, m = discover_scenario()
        init = m["initiatives"][0]
        rel = sorted(r["key"] for r in init["related"])
        self.assertEqual(rel, ["EXT-1", "OSDOCS-24798"])
        self.assertTrue(all(not r["in_scope"] for r in init["related"]))

    def test_docs_marked_as_documentation(self):
        _, _, m = discover_scenario()
        init = m["initiatives"][0]
        docs = [r for r in init["related"] if r["key"] == "OSDOCS-24798"]
        self.assertEqual(docs[0]["kind"], "doc")

    def test_blocker_direction_and_reason(self):
        _, _, m = discover_scenario()
        init = m["initiatives"][0]
        epic = [c for c in init["children"] if c["key"] == "CNTRLPLANE-5197"][0]
        s1 = [c for c in epic["children"] if c["key"] == "CNTRLPLANE-5198"][0]
        self.assertEqual(s1["blockers"][0]["key"], "BLOCKER-9")
        self.assertEqual(s1["blockers"][0]["direction"], "incoming")
        self.assertTrue(s1["blockers"][0]["reason"])

    def test_generic_link_not_presented_as_blocker(self):
        # EXT-1 is a generic "relates to"; it must not appear as a blocker.
        _, _, m = discover_scenario()
        for init in m["initiatives"]:
            self.assertNotIn("EXT-1", [b["key"] for b in init["blockers"]])

    def test_node_identity_fields(self):
        _, _, m = discover_scenario()
        init = m["initiatives"][0]
        self.assertEqual(init["key"], "OCPSTRAT-4135")
        self.assertEqual(init["title"], "Deterministic LB IP, Day 1")
        self.assertEqual(init["status"], "In Progress")
        self.assertTrue(init["url"].endswith("/OCPSTRAT-4135"))

    def test_bug_reached_twice_single_identity(self):
        disc, sc, m = discover_scenario(manual=["OCPBUGS-777"])
        # reached as manual root AND as descendant of the epic
        self.assertEqual(len(sc["OCPBUGS-777"]["paths"]), 2)
        # counted once in the public total
        c = scope.scope_counts(m)
        self.assertEqual(c["scope_total"], 9)
        # appears once under the epic in the map, flagged manual
        init = m["initiatives"][0]
        epic = [x for x in init["children"] if x["key"] == "CNTRLPLANE-5197"][0]
        bugs = [x for x in epic["children"] if x["key"] == "OCPBUGS-777"]
        self.assertEqual(len(bugs), 1)
        self.assertTrue(bugs[0]["manual"])


class TestReleaseTargets(unittest.TestCase):
    def test_release_aliases_match_without_losing_original_targets(self):
        for project in ("OCP-5.2", "OCP 5.2", "5.2"):
            self.assertEqual(scope.assess_targets(True, ["openshift-5.2"], project)["state"], "ok")
        targets = ["openshift-5.1", "openshift-5.2"]
        self.assertEqual(scope.assess_targets(True, targets, "OCP-5.2"),
                         {"state": "multi", "values": targets, "includes_project": True})
        for target in ("openshift-5.20", "other-5.2", "openshift-5.2.1", "openshift-5.2.z"):
            self.assertEqual(scope.assess_targets(True, [target], "OCP-5.2")["state"], "mismatch")

    def _targets_for(self, key, manual=()):
        _, _, m = discover_scenario(manual=manual)
        for init in m["initiatives"]:
            found = self._find(init, key)
            if found:
                return found["targets"]
        return None

    def _find(self, node, key):
        if node["key"] == key:
            return node
        for ch in node.get("children", []):
            r = self._find(ch, key)
            if r:
                return r
        return None

    def test_compatible_target(self):
        t = self._targets_for("CNTRLPLANE-5198")
        self.assertEqual(t["state"], "ok")
        self.assertTrue(t["includes_project"])

    def test_missing_target_confirmed(self):
        # field present but empty list => confirmed absence
        t = self._targets_for("CNTRLPLANE-5200")
        self.assertEqual(t["state"], "missing")

    def test_mismatch_target(self):
        t = self._targets_for("CNTRLPLANE-5199")
        self.assertEqual(t["state"], "mismatch")
        self.assertFalse(t["includes_project"])

    def test_multi_targets(self):
        t = self._targets_for("CNTRLPLANE-5202")
        self.assertEqual(t["state"], "multi")
        self.assertEqual(t["values"], ["OCP 4.19", "OCP 4.20"])
        self.assertTrue(t["includes_project"])

    def test_unknown_when_field_absent(self):
        # epic has target_versions=None (field absent) => not verifiable
        t = self._targets_for("CNTRLPLANE-5197")
        self.assertEqual(t["state"], "unknown")

    def test_extract_targets_distinguishes_absent(self):
        complete, values = scope.extract_targets({"target_versions": None})
        self.assertFalse(complete)
        self.assertEqual(values, [])
        complete, values = scope.extract_targets({"target_versions": []})
        self.assertTrue(complete)
        self.assertEqual(values, [])


class TestLinkCategory(unittest.TestCase):
    def test_categories(self):
        self.assertEqual(scope.link_category("documents"), "doc")
        self.assertEqual(scope.link_category("is documented by"), "doc")
        self.assertEqual(scope.link_category("blocks"), "blocks")
        self.assertEqual(scope.link_category("is blocked by"), "blocks")
        self.assertEqual(scope.link_category("relates to"), "relates")
        self.assertEqual(scope.link_category("split to"), "split")
        self.assertEqual(scope.link_category("split from"), "split")
        self.assertEqual(scope.link_category("weird"), "other")


if __name__ == "__main__":
    unittest.main()
