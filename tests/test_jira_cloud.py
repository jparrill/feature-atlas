"""Jira Cloud hierarchy search must only return complete results."""

import unittest
from unittest import mock
from urllib.parse import parse_qs, urlsplit

from app.jira import JiraClient, JiraError


class JiraCloudTests(unittest.TestCase):
    def test_browser_link_assignee_and_inward_label(self):
        client = JiraClient("https://redhat.atlassian.net")
        with mock.patch.object(client, "_get", return_value={
            "self": "https://redhat.atlassian.net/rest/api/2/issue/123",
            "fields": {"assignee": {"displayName": "Alex"},
                       "issuelinks": [{"inwardIssue": {"key": "EXT-1"},
                                       "type": {"name": "Blocks", "inward": "is blocked by"}}]}
        }):
            issue = client.fetch_full("DEV-42")
        self.assertEqual(issue["url"], "https://redhat.atlassian.net/browse/DEV-42")
        self.assertEqual(issue["assignee"], "Alex")
        self.assertEqual(issue["links"][0]["name"], "is blocked by")

    def test_only_a_rejected_identity_check_reports_an_account_error(self):
        client = JiraClient("https://redhat.atlassian.net", user="reader@example.test", token="fixture")
        with mock.patch.object(client, "_get", side_effect=[
            {"accountId": "123"}, JiraError("Forbidden", status=403),
            JiraError("Unavailable", status=503), JiraError("Unauthorized", status=401)
        ]):
            self.assertIsNone(client.access_error())
            self.assertIsNone(client.access_error())
            self.assertIsNone(client.access_error())
            self.assertIn("401", client.access_error())

    def test_children_follow_the_cloud_page_token(self):
        client = JiraClient("https://redhat.atlassian.net")
        with mock.patch.object(client, "_get", side_effect=[
            {"issues": [{"key": "OCPSTRAT-1"}], "isLast": False, "nextPageToken": "token+/="},
            {"issues": [{"key": "OCPSTRAT-2"}], "isLast": True},
        ]) as get:
            self.assertEqual(client.list_children("OCPSTRAT-4135"), ["OCPSTRAT-1", "OCPSTRAT-2"])
        first, second = [urlsplit(call.args[0]) for call in get.call_args_list]
        self.assertEqual(first.path, "/rest/api/3/search/jql")
        self.assertEqual(parse_qs(first.query)["jql"], ['parent = "OCPSTRAT-4135"'])
        self.assertEqual(parse_qs(second.query)["nextPageToken"], ["token+/="])

    def test_incomplete_cloud_results_cannot_remove_known_children(self):
        client = JiraClient("https://redhat.atlassian.net")
        for incomplete in (
            {"issues": [], "isLast": False},
            {"issues": [{}], "isLast": True},
            {"issues": [{"key": "OCPSTRAT-1"}, {"key": "OCPSTRAT-1"}], "isLast": True},
        ):
            with self.subTest(incomplete=incomplete):
                with mock.patch.object(client, "_get", return_value=incomplete):
                    with self.assertRaisesRegex(JiraError, "Cobertura incompleta"):
                        client.list_children("OCPSTRAT-4135")
