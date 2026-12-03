from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, call, patch

from doublet_crm import zalo_realtime as realtime


class TestZaloRealtime(TestCase):
    def setUp(self):
        self.frappe = SimpleNamespace(
            local=SimpleNamespace(),
            db=SimpleNamespace(after_commit=Mock(), after_rollback=Mock()),
            get_all=Mock(),
            get_doc=Mock(),
            has_permission=Mock(),
            publish_realtime=Mock(),
        )
        mocked = patch.object(realtime, "frappe", self.frappe)
        mocked.start()
        self.addCleanup(mocked.stop)

    def test_changes_are_coalesced_and_added_to_commit_only(self):
        realtime.schedule_refresh("first")
        realtime.schedule_refresh("first", "former")
        realtime.schedule_refresh("second")
        self.frappe.db.after_commit.add.assert_called_once_with(realtime._flush)
        self.frappe.db.after_rollback.add.assert_called_once_with(realtime._clear)
        self.assertEqual(self.frappe.local._doublet_zalo_refresh, {"first": {"former"}, "second": set()})
        self.frappe.publish_realtime.assert_not_called()

    def test_rollback_clears_pending_invalidations(self):
        realtime.schedule_refresh("rolled-back")
        self.frappe.db.after_rollback.add.call_args.args[0]()
        self.assertIsNone(self.frappe.local._doublet_zalo_refresh)
        self.frappe.publish_realtime.assert_not_called()

    def test_commit_targets_current_readers_and_former_assignee_without_identifiers(self):
        doc = SimpleNamespace(source=realtime.SOURCE, assigned_to="assigned")
        self.frappe.get_doc.return_value = doc
        self.frappe.get_all.side_effect = [
            ["manager", "denied"],
            ["Administrator", "assigned", "former", "manager"],
        ]
        self.frappe.has_permission.side_effect = lambda doctype, right, **kw: (
            kw["user"] != "denied" or doctype == realtime.CONVERSATION
        )
        realtime.schedule_refresh("private-conversation", "former")
        self.frappe.db.after_commit.add.call_args.args[0]()

        self.assertIsNone(self.frappe.local._doublet_zalo_refresh)
        self.frappe.get_doc.assert_called_once_with(realtime.CONVERSATION, "private-conversation")
        self.assertEqual(
            self.frappe.get_all.call_args,
            call("User", filters={
                "name": ["in", ["Administrator", "assigned", "former", "manager"]],
                "enabled": 1, "user_type": "System User",
            }, pluck="name"),
        )
        self.frappe.publish_realtime.assert_has_calls([
            call(realtime.EVENT, message={}, room=f"user:{user}")
            for user in ("Administrator", "assigned", "former", "manager")
        ])
        self.assertEqual(self.frappe.publish_realtime.call_count, 4)
