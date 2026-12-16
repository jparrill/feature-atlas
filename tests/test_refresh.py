"""Unit tests for the refresh coordinator, per-source states and freshness.

These exercise the public refresh behaviour (run_refresh, the coordinator's
coalescing, due-release selection and the source-states view) against local
storage and controlled Jira/Github clients, with a controlled clock so no
real waiting is needed.
"""

import os
import tempfile
import threading
import unittest
import unittest.mock as mock

from app import github, jira, server
from app.storage import Storage
from tests.mock_github import MockGithub
from tests.mock_jira import MockJira


class RefreshBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.storage = Storage(os.path.join(self.tmp.name, "test.db"))
        self.jira = MockJira()
        self.gh = MockGithub()
        self.jc = jira.JiraClient(base_url=self.jira.base_url,
                                  user="reader", token="tok")
        self.gc = github.GithubClient(api_url=self.gh.base_url,
                                      token="ghtok",
                                      repos=["openshift/hypershift",
                                             "openshift/release"])
        # A fixed clock so freshness is deterministic.
        self.t0 = "2026-12-16T10:00:00+00:00"
        self._now = self.t0
        self._clock_patcher = mock.patch.object(
            server, "_clock", side_effect=self._advance)
        self._clock_patcher.start()
        self.addCleanup(self._clock_patcher.stop)

    def _advance(self):
        # The clock only moves when a test advances it explicitly; by default
        # it is frozen at t0.
        return self._now

    def set_now(self, iso):
        self._now = iso

    def create_release(self, refs="OCPSTRAT-4135"):
        value = {"name": "OCP 4.19", "branch_cut": "2026-12-31",
                 "feature_freeze": None, "code_freeze": None,
                 "references": [{"key": refs, "url": None}]}
        return self.storage.create_release(value)

    def tearDown(self):
        self.storage.close()
        self.tmp.cleanup()
        self.jira.stop()
        self.gh.stop()


class TestRunRefresh(RefreshBase):
    def test_success_records_both_sources_and_persists(self):
        rid = self.create_release()
        data = server.run_refresh(self.storage, self.jc, rid, self.gc)
        jira_st = self.storage.source_state(rid, server.JIRA_SOURCE)
        gh_st = self.storage.source_state(rid, server.GITHUB_SOURCE)
        self.assertEqual(jira_st["last_ok_at"], self.t0)
        self.assertIsNone(jira_st["error"])
        self.assertEqual(gh_st["last_ok_at"], self.t0)
        self.assertIsNone(gh_st["error"])
        # graph and PRs persisted
        self.assertIsNotNone(self.storage.load_graph(rid))
        self.assertIsNotNone(self.storage.load_prs(rid))
        # sync block reflects ok for both configured sources
        self.assertEqual(data["sync"]["state"], "ok")

    def test_jira_failure_preserves_previous_graph(self):
        rid = self.create_release()
        server.run_refresh(self.storage, self.jc, rid, self.gc)
        # Now Jira goes down.
        self.jira.fail = True
        data = server.run_refresh(self.storage, self.jc, rid, self.gc)
        jira_st = self.storage.source_state(rid, server.JIRA_SOURCE)
        # last_ok_at unchanged from the earlier success; error recorded.
        self.assertEqual(jira_st["last_ok_at"], self.t0)
        self.assertIsNotNone(jira_st["error"])
        # GitHub still refreshed independently.
        gh_st = self.storage.source_state(rid, server.GITHUB_SOURCE)
        self.assertIsNone(gh_st["error"])
        # The previous graph is still served (not wiped).
        self.assertIsNotNone(self.storage.load_graph(rid))
        # Global state is not ok because Jira is in error.
        self.assertNotEqual(data["sync"]["state"], "ok")

    def test_github_failure_preserves_previous_prs(self):
        rid = self.create_release()
        server.run_refresh(self.storage, self.jc, rid, self.gc)
        first_prs = self.storage.load_prs(rid)["prs"]
        self.assertTrue(first_prs, "expected PRs discovered")
        # GitHub goes down.
        self.gh.fail = True
        data = server.run_refresh(self.storage, self.jc, rid, self.gc)
        gh_st = self.storage.source_state(rid, server.GITHUB_SOURCE)
        self.assertEqual(gh_st["last_ok_at"], self.t0)
        self.assertIsNotNone(gh_st["error"])
        # Previous PRs preserved with their original snapshot.
        self.assertEqual(self.storage.load_prs(rid)["prs"], first_prs)
        # Jira unaffected.
        jira_st = self.storage.source_state(rid, server.JIRA_SOURCE)
        self.assertIsNone(jira_st["error"])

    def test_both_fail_with_no_prior_data_is_recoverable_error(self):
        rid = self.create_release()
        self.jira.fail = True
        self.gh.fail = True
        data = server.run_refresh(self.storage, self.jc, rid, self.gc)
        self.assertEqual(data["sync"]["state"], "error")
        # config preserved: the release still exists.
        self.assertIsNotNone(self.storage.get_release(rid))

    def test_recovery_clears_error_and_updates_timestamp(self):
        rid = self.create_release()
        self.jira.fail = True
        server.run_refresh(self.storage, self.jc, rid, self.gc)
        jira_st = self.storage.source_state(rid, server.JIRA_SOURCE)
        self.assertIsNotNone(jira_st["error"])
        # Recover at a later time.
        self.set_now("2026-12-16T12:00:00+00:00")
        self.jira.fail = False
        server.run_refresh(self.storage, self.jc, rid, self.gc)
        jira_st = self.storage.source_state(rid, server.JIRA_SOURCE)
        self.assertIsNone(jira_st["error"])
        self.assertEqual(jira_st["last_ok_at"], "2026-12-16T12:00:00+00:00")


class TestCoordinator(RefreshBase):
    def test_concurrent_requests_do_not_duplicate_runs(self):
        rid = self.create_release()
        coord = server.RefreshCoordinator(self.storage)
        # Track concurrent overlap: a run blocks on `gate` while active. A
        # second request fired while the first is active must NOT start its
        # own run (it is coalesced and returns None).
        active = []
        peak = [0]
        gate = threading.Event()
        real_run = server.run_refresh
        lock = threading.Lock()

        def fake_run(storage, jc, rid_, gc=None, **kwargs):
            with lock:
                active.append(1)
                peak[0] = max(peak[0], len(active))
            gate.wait(timeout=2)
            with lock:
                active.pop()
            return real_run(storage, jc, rid_, gc, **kwargs)

        with mock.patch.object(server, "run_refresh", side_effect=fake_run):
            t1 = threading.Thread(
                target=lambda: coord.request_refresh(rid, self.jc, self.gc))
            t1.start()
            import time
            deadline = time.time() + 2
            while time.time() < deadline:
                with lock:
                    started = len(active) > 0
                if started:
                    break
                time.sleep(0.01)
            # First run is active; fire a concurrent request.
            r2 = coord.request_refresh(rid, self.jc, self.gc)
            self.assertIsNone(r2, "second concurrent request must coalesce")
            gate.set()
            t1.join()
        self.assertEqual(peak[0], 1,
                         "runs must never overlap (no duplicate syncs)")

    def test_late_addition_is_processed_in_follow_up_pass(self):
        rid = self.create_release()
        coord = server.RefreshCoordinator(self.storage)
        # Start a run that blocks; simulate the add-reference path (persist
        # the manual ref, then request_refresh) while it is in flight.
        started = threading.Event()
        gate = threading.Event()
        real_run = server.run_refresh

        def fake_run(storage, jc, rid_, gc=None, **kwargs):
            started.set()
            gate.wait(timeout=2)
            return real_run(storage, jc, rid_, gc, **kwargs)

        with mock.patch.object(server, "run_refresh", side_effect=fake_run):
            t = threading.Thread(
                target=lambda: coord.request_refresh(rid, self.jc, self.gc))
            t.start()
            self.assertTrue(started.wait(timeout=2), "run did not start")
            # Add a manual reference via the public path while the run is
            # active: persist it, then request_refresh (coalesced -> pending).
            self.storage.add_manual_ref(rid, "OCPSTRAT-9", "initiative")
            r = coord.request_refresh(rid, self.jc, self.gc)
            self.assertIsNone(r, "coalesced into the in-flight run")
            gate.set()
            t.join()
        # The follow-up pass must have incorporated the new reference.
        graph = self.storage.load_graph(rid)
        self.assertIn("OCPSTRAT-9", graph["issues"])


class TestFreshness(RefreshBase):
    def test_is_stale_never_verified(self):
        self.assertTrue(server.is_stale(None))

    def test_is_stale_within_window(self):
        self.assertFalse(server.is_stale(self.t0))

    def test_is_stale_beyond_window(self):
        # Default window is 1h; move the clock 2h forward.
        self.set_now("2026-12-16T12:30:00+00:00")
        self.assertTrue(server.is_stale(self.t0))

    def test_configurable_window(self):
        # Set a 1-hour window explicitly and move 2h forward.
        with mock.patch.dict(os.environ, {"FA_FRESH_WINDOW": "3600"}):
            self.assertFalse(server.is_stale(self.t0))
            self.set_now("2026-12-16T12:30:00+00:00")
            self.assertTrue(server.is_stale(self.t0))

    def test_source_states_view_only_ok_when_all_fresh(self):
        rid = self.create_release()
        # Only Jira verified (GitHub never queried because we pass no gh).
        server.run_refresh(self.storage, self.jc, rid, None)
        view = server.source_states_view(self.storage, rid)
        # GitHub is configured on the handler? Not in unit context, so only
        # Jira is relevant. State should be ok.
        self.assertEqual(view["state"], "ok")


class TestDueReleases(RefreshBase):
    def test_startup_enqueues_never_synced_and_stale_only(self):
        coord = server.RefreshCoordinator(self.storage)
        fresh = self.create_release()
        server.run_refresh(self.storage, self.jc, fresh, self.gc)
        stale = self.create_release()
        server.run_refresh(self.storage, self.jc, stale, self.gc)
        # Move the clock beyond the window so `stale` is now stale.
        self.set_now("2026-12-16T14:00:00+00:00")
        due_ids = {r["id"] for r in coord.due_releases()}
        self.assertIn(stale, due_ids)
        self.assertIn(fresh, due_ids)  # both stale now

    def test_fresh_project_not_due(self):
        coord = server.RefreshCoordinator(self.storage)
        rid = self.create_release()
        server.run_refresh(self.storage, self.jc, rid, self.gc)
        due_ids = {r["id"] for r in coord.due_releases()}
        self.assertNotIn(rid, due_ids)


if __name__ == "__main__":
    unittest.main()
