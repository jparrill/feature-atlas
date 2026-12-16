"""Unit tests for the Jira progress domain (pure functions).

Covers the acceptance criteria for jira-progress using controlled in-memory
issue data (no HTTP, no storage, no PR data): per-type completion rules,
the provisional leaf-task global percentage, own-state separation for epics
and initiatives, review flagging for unknown types/statuses, and the
«Sin tareas computables» state.
"""

import unittest

from app import progress


def _issue(key, status, type_, parent=None, links=()):
    return {
        "key": key, "title": "t", "status": status, "type": type_,
        "url": "https://jira/browse/" + key,
        "parent": parent, "links": list(links),
    }


def _discovery(issues):
    """Build a discovery shape from a key->issue dict, deriving child edges
    from the ``parent`` field."""
    edges = []
    for key, issue in issues.items():
        if issue.get("parent"):
            edges.append({"from": issue["parent"], "to": key,
                          "kind": "child", "outgoing": True})
        for ln in issue.get("links", []):
            edges.append({"from": key, "to": ln["key"],
                          "kind": "doc", "outgoing": ln.get("outgoing", True)})
    return {"issues": issues, "edges": edges}


# Reference scenario: OCPSTRAT-4135 (Feature) -> CNTRLPLANE-5197 (Epic) ->
# 5 stories + 1 task + 1 OCPBUGS bug. Mixed statuses to exercise every
# completion rule.
SCENARIO = {
    "OCPSTRAT-4135": _issue("OCPSTRAT-4135", "In Progress", "Feature"),
    "CNTRLPLANE-5197": _issue("CNTRLPLANE-5197", "In Progress", "Epic",
                              parent="OCPSTRAT-4135"),
    "CNTRLPLANE-5198": _issue("CNTRLPLANE-5198", "Closed", "Story",
                              parent="CNTRLPLANE-5197"),
    "CNTRLPLANE-5199": _issue("CNTRLPLANE-5199", "In Progress", "Story",
                              parent="CNTRLPLANE-5197"),
    "CNTRLPLANE-5200": _issue("CNTRLPLANE-5200", "To Do", "Story",
                              parent="CNTRLPLANE-5197"),
    "CNTRLPLANE-5201": _issue("CNTRLPLANE-5201", "Closed", "Story",
                              parent="CNTRLPLANE-5197"),
    "CNTRLPLANE-5202": _issue("CNTRLPLANE-5202", "Closed", "Story",
                              parent="CNTRLPLANE-5197"),
    "CNTRLPLANE-5276": _issue("CNTRLPLANE-5276", "Closed", "Task",
                              parent="CNTRLPLANE-5197"),
    "OCPBUGS-777": _issue("OCPBUGS-777", "Verified", "Bug",
                          parent="CNTRLPLANE-5197"),
}


class TestClassify(unittest.TestCase):
    def test_story_completed_only_in_closed(self):
        closed = progress.classify(_issue("S-1", "Closed", "Story"))
        self.assertTrue(closed["completed"])
        done = progress.classify(_issue("S-2", "Done", "Story"))
        self.assertFalse(done["completed"])
        verified = progress.classify(_issue("S-3", "Verified", "Story"))
        self.assertFalse(verified["completed"])

    def test_task_completed_only_in_closed(self):
        self.assertTrue(progress.classify(
            _issue("T-1", "Closed", "Task"))["completed"])
        self.assertFalse(progress.classify(
            _issue("T-2", "Done", "Task"))["completed"])

    def test_epic_completed_states(self):
        for st in ("Dev Complete", "Testing", "Release Pending", "Closed"):
            self.assertTrue(progress.classify(
                _issue("E-1", st, "Epic"))["completed"], st)
        for st in ("In Progress", "To Do", "Done"):
            self.assertFalse(progress.classify(
                _issue("E-2", st, "Epic"))["completed"], st)

    def test_ocpstrat_feature_completed_states(self):
        for st in ("Release Pending", "Closed"):
            self.assertTrue(progress.classify(
                _issue("F-1", st, "Feature"))["completed"], st)
        self.assertFalse(progress.classify(
            _issue("F-2", "Dev Complete", "Feature"))["completed"])

    def test_ocpbugs_bug_completed_in_done_or_verified(self):
        self.assertTrue(progress.classify(
            _issue("OCPBUGS-1", "Done", "Bug"))["completed"])
        self.assertTrue(progress.classify(
            _issue("OCPBUGS-2", "Verified", "Bug"))["completed"])
        self.assertFalse(progress.classify(
            _issue("OCPBUGS-3", "Closed", "Bug"))["completed"])

    def test_unknown_type_flagged_for_review(self):
        c = progress.classify(_issue("X-1", "Closed", "Sub-task"))
        self.assertFalse(c["completed"])
        self.assertIn("unknown_type", c["review"])

    def test_unknown_status_flagged(self):
        c = progress.classify(_issue("S-1", None, "Story"))
        self.assertFalse(c["completed"])
        self.assertIn("unknown_status", c["review"])

    def test_ocpbugs_workflow_label(self):
        c = progress.classify(_issue("OCPBUGS-9", "Done", "Bug"))
        self.assertEqual(c["workflow"], "ocpbugs")
        c2 = progress.classify(_issue("BUG-9", "Done", "Bug"))
        self.assertEqual(c2["workflow"], "generic")


class TestLeafKeys(unittest.TestCase):
    def test_leaf_tasks_only(self):
        disc = _discovery(SCENARIO)
        leaves = progress.leaf_keys(disc)
        # 5 stories + 1 task are leaves; the epic and feature have children;
        # the OCPBUGS bug is a Bug, not a leaf type.
        self.assertEqual(
            leaves,
            ["CNTRLPLANE-5198", "CNTRLPLANE-5199", "CNTRLPLANE-5200",
             "CNTRLPLANE-5201", "CNTRLPLANE-5202", "CNTRLPLANE-5276"])

    def test_task_with_children_not_a_leaf(self):
        issues = {
            "P-1": _issue("P-1", "To Do", "Epic"),
            "T-1": _issue("T-1", "Closed", "Task", parent="P-1"),
            "S-1": _issue("S-1", "Closed", "Story", parent="T-1"),
        }
        disc = _discovery(issues)
        self.assertNotIn("T-1", progress.leaf_keys(disc))
        self.assertIn("S-1", progress.leaf_keys(disc))


class TestComputeProgress(unittest.TestCase):
    def test_global_percentage_over_leaves(self):
        disc = _discovery(SCENARIO)
        p = progress.compute_progress(disc)
        g = p["global"]
        # 4 of 6 leaves completed: 5198, 5201, 5202, 5276 (all Closed).
        self.assertEqual(g["completed"], 4)
        self.assertEqual(g["total"], 6)
        self.assertAlmostEqual(g["percent"], 66.7, places=1)
        self.assertEqual(g["state"], progress.IND_OK)

    def test_by_type_breakdown(self):
        disc = _discovery(SCENARIO)
        p = progress.compute_progress(disc)
        bt = p["by_type"]
        self.assertEqual(bt["Story"]["total"], 5)
        self.assertEqual(bt["Story"]["completed"], 3)
        self.assertEqual(bt["Task"]["total"], 1)
        self.assertEqual(bt["Task"]["completed"], 1)
        self.assertEqual(bt["Bug"]["total"], 1)
        self.assertEqual(bt["Bug"]["completed"], 1)
        # Feature and Epic are not counted in the global but appear in by_type.
        self.assertEqual(bt["Feature"]["total"], 1)
        self.assertEqual(bt["Epic"]["total"], 1)

    def test_own_state_separate_from_descendants(self):
        disc = _discovery(SCENARIO)
        # Make the epic Dev Complete and the feature Release Pending to
        # verify own completion is tracked separately.
        SCENARIO["CNTRLPLANE-5197"]["status"] = "Dev Complete"
        SCENARIO["OCPSTRAT-4135"]["status"] = "Release Pending"
        try:
            p = progress.compute_progress(disc)
            own = p["own_state"]
            self.assertEqual(own["epics"]["completed"], 1)
            self.assertEqual(own["epics"]["total"], 1)
            self.assertEqual(own["initiatives"]["completed"], 1)
            self.assertEqual(own["initiatives"]["total"], 1)
            # The global percentage is unchanged by the epic/feature state:
            # it still counts only the 4 completed leaves of 6.
            self.assertEqual(p["global"]["completed"], 4)
            self.assertEqual(p["global"]["total"], 6)
        finally:
            SCENARIO["CNTRLPLANE-5197"]["status"] = "In Progress"
            SCENARIO["OCPSTRAT-4135"]["status"] = "In Progress"

    def test_no_tasks_shows_state(self):
        issues = {
            "F-1": _issue("F-1", "To Do", "Feature"),
            "E-1": _issue("E-1", "To Do", "Epic", parent="F-1"),
        }
        disc = _discovery(issues)
        p = progress.compute_progress(disc)
        self.assertEqual(p["global"]["state"], progress.IND_NO_TASKS)
        self.assertIsNone(p["global"]["percent"])
        self.assertEqual(p["global"]["total"], 0)

    def test_unknown_type_flagged_in_review(self):
        issues = {
            "F-1": _issue("F-1", "To Do", "Feature"),
            "S-1": _issue("S-1", "Closed", "Sub-task", parent="F-1"),
        }
        disc = _discovery(issues)
        p = progress.compute_progress(disc)
        self.assertTrue(any(r["key"] == "S-1" and
                            r["reason"] == "unknown_type"
                            for r in p["review"]))

    def test_scope_filter(self):
        disc = _discovery(SCENARIO)
        # A scope map that includes only the leaf stories (not the task,
        # not the bug) changes the global denominator.
        scope = {k: {"in_scope": True} for k in
                 ["CNTRLPLANE-5198", "CNTRLPLANE-5199", "CNTRLPLANE-5200",
                  "CNTRLPLANE-5201", "CNTRLPLANE-5202"]}
        scope.update({k: {"in_scope": False} for k in
                      ["OCPSTRAT-4135", "CNTRLPLANE-5197",
                       "CNTRLPLANE-5276", "OCPBUGS-777"]})
        p = progress.compute_progress(disc, scope)
        # Leaves in scope: 5 stories, 3 completed.
        self.assertEqual(p["global"]["total"], 5)
        self.assertEqual(p["global"]["completed"], 3)

    def test_duplicate_path_counts_once(self):
        # A task reachable via two parent paths is still one leaf.
        issues = {
            "E-1": _issue("E-1", "To Do", "Epic"),
            "E-2": _issue("E-2", "To Do", "Epic"),
            "T-1": _issue("T-1", "Closed", "Task", parent="E-1"),
            "S-1": _issue("S-1", "Closed", "Story", parent="T-1"),
        }
        # Add a second edge claiming S-1 is also a child of E-2 (duplicate
        # route). The leaf set must still contain S-1 once.
        disc = {"issues": issues, "edges": [
            {"from": "E-1", "to": "T-1", "kind": "child", "outgoing": True},
            {"from": "T-1", "to": "S-1", "kind": "child", "outgoing": True},
            {"from": "E-2", "to": "S-1", "kind": "child", "outgoing": True},
        ]}
        leaves = progress.leaf_keys(disc)
        self.assertEqual(leaves.count("S-1"), 1)


if __name__ == "__main__":
    unittest.main()
