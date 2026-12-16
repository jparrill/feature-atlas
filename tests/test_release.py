"""Unit tests for the release domain seam (pure functions)."""

import unittest

from app import release


class TestNormalizeReference(unittest.TestCase):
    def test_key_normalizes_to_canonical_url(self):
        key, url = release.normalize_reference("OCPSTRAT-4135")
        self.assertEqual(key, "OCPSTRAT-4135")
        self.assertEqual(url, "https://jira.svc.redhat.com/browse/OCPSTRAT-4135")

    def test_lowercase_key_is_normalized(self):
        key, _ = release.normalize_reference("ocpstrat-4135")
        self.assertEqual(key, "OCPSTRAT-4135")

    def test_jira_url_normalizes(self):
        key, url = release.normalize_reference(
            "https://jira.svc.redhat.com/browse/OCPSTRAT-4135")
        self.assertEqual(key, "OCPSTRAT-4135")
        self.assertEqual(url, "https://jira.svc.redhat.com/browse/OCPSTRAT-4135")

    def test_unknown_source_rejected(self):
        key, err = release.normalize_reference("GITHUB-1")
        self.assertIsNone(key)
        self.assertIn("Fuente no admitida", err)

    def test_non_jira_host_rejected(self):
        key, err = release.normalize_reference(
            "https://other.example.com/browse/OCPSTRAT-1")
        self.assertIsNone(key)
        self.assertIn("Fuente no admitida", err)

    def test_redhat_atlassian_urls_accepted(self):
        # regression for follow-up-101: redhat.atlassian.net Jira links must pass
        keys = ["4135", "3926", "3955", "2180", "3951", "4071",
                "4009", "3679", "3150", "3232", "3968"]
        for num in keys:
            url = f"https://redhat.atlassian.net/browse/OCPSTRAT-{num}"
            key, canonical = release.normalize_reference(url)
            self.assertEqual(key, f"OCPSTRAT-{num}")
            self.assertEqual(canonical,
                             f"https://jira.svc.redhat.com/browse/OCPSTRAT-{num}")

    def test_malformed_key_rejected(self):
        key, err = release.normalize_reference("OCPSTRAT-")
        self.assertIsNone(key)
        self.assertIn("Formato", err)

    def test_empty_rejected(self):
        key, err = release.normalize_reference("  ")
        self.assertIsNone(key)
        self.assertIn("vacía", err)


class TestValidateRelease(unittest.TestCase):
    def test_valid_release(self):
        out = release.validate_release(
            "OCP 4.19", "2026-12-01", "2026-11-01", "",
            ["OCPSTRAT-4135", "https://jira.svc.redhat.com/browse/OCPSTRAT-9"])
        self.assertEqual(out["errors"], [])
        value = out["value"]
        self.assertEqual(value["name"], "OCP 4.19")
        self.assertEqual(value["branch_cut"], "2026-12-01")
        self.assertEqual(value["feature_freeze"], "2026-11-01")
        self.assertIsNone(value["code_freeze"])
        self.assertEqual([r["key"] for r in value["references"]],
                         ["OCPSTRAT-4135", "OCPSTRAT-9"])

    def test_freeze_dates_optional(self):
        out = release.validate_release("R", "2026-12-01", "", "", ["OCPSTRAT-1"])
        self.assertEqual(out["errors"], [])
        self.assertIsNone(out["value"]["feature_freeze"])
        self.assertIsNone(out["value"]["code_freeze"])

    def test_missing_name_reports_field(self):
        out = release.validate_release("", "2026-12-01", "", "", ["OCPSTRAT-1"])
        fields = [e["field"] for e in out["errors"]]
        self.assertIn("name", fields)
        self.assertIsNone(out["value"])

    def test_missing_branch_cut_reports_field(self):
        out = release.validate_release("R", "", "", "", ["OCPSTRAT-1"])
        fields = [e["field"] for e in out["errors"]]
        self.assertIn("branch_cut", fields)

    def test_bad_date_reports_field(self):
        out = release.validate_release("R", "01/12/2026", "", "", ["OCPSTRAT-1"])
        fields = [e["field"] for e in out["errors"]]
        self.assertIn("branch_cut", fields)

    def test_equivalent_references_not_duplicated(self):
        out = release.validate_release(
            "R", "2026-12-01", "", "",
            ["OCPSTRAT-4135", "https://jira.svc.redhat.com/browse/OCPSTRAT-4135"])
        self.assertEqual(out["errors"], [])
        self.assertEqual(len(out["value"]["references"]), 1)

    def test_bad_reference_reports_field(self):
        out = release.validate_release("R", "2026-12-01", "", "", ["GITHUB-1"])
        fields = [e["field"] for e in out["errors"]]
        self.assertIn("references", fields)

    def test_no_references_reports_field(self):
        out = release.validate_release("R", "2026-12-01", "", "", [])
        fields = [e["field"] for e in out["errors"]]
        self.assertIn("references", fields)


class TestProjectHeader(unittest.TestCase):
    def _release(self, **kw):
        base = {"name": "OCP 4.19", "branch_cut": "2026-12-31",
                "feature_freeze": None, "code_freeze": None}
        base.update(kw)
        return base

    def test_days_remaining_and_next_milestone(self):
        header = release.project_header(
            self._release(feature_freeze="2027-01-05"), today="2026-12-15")
        self.assertEqual(header["release"], "OCP 4.19")
        self.assertEqual(header["deadline"], "2026-12-31")
        self.assertEqual(header["days_remaining"], 16)
        self.assertFalse(header["overdue"])
        self.assertEqual(header["next_milestone"]["field"], "branch_cut")
        self.assertEqual(header["source"], "manual")

    def test_branch_cut_is_deadline(self):
        header = release.project_header(self._release(), today="2026-12-15")
        self.assertEqual(header["deadline"], "2026-12-31")

    def test_overdue_shows_negative_days(self):
        header = release.project_header(
            self._release(branch_cut="2026-12-01"), today="2026-12-15")
        self.assertTrue(header["overdue"])
        self.assertEqual(header["days_remaining"], -14)

    def test_all_milestones_overdue_still_shown(self):
        header = release.project_header(
            self._release(branch_cut="2026-12-01", feature_freeze="2026-12-05"),
            today="2026-12-15")
        # next milestone is the nearest configured one; no invented future milestone
        self.assertEqual(header["next_milestone"]["date"], "2026-12-01")
        labels = [m["label"] for m in header["milestones"]]
        self.assertEqual(labels, ["Branch Cut", "Feature Freeze"])

    def test_only_configured_milestones_listed(self):
        header = release.project_header(self._release(), today="2026-12-15")
        self.assertEqual([m["field"] for m in header["milestones"]], ["branch_cut"])
        for m in header["milestones"]:
            self.assertEqual(m["source"], "manual")


if __name__ == "__main__":
    unittest.main()
