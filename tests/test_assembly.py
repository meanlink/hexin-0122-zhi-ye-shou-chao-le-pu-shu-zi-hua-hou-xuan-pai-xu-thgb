from runtime.dispatch import invoke
from runtime.errors import BusinessError
from tests.support import ServiceCase, contains


class AssemblyTests(ServiceCase):
    def test_source_record_saved(self):
        result = invoke('file-assembly', {'record_id': 'join-new', 'goal': 'goal-3', 'approved_by': '丸页', 'gap_budget': 4}, 'operator', self.database)
        contains(self, result, {'record_id': 'join-new', 'goal': 'goal-3', 'approved_by': '丸页', 'gap_budget': 4})

    def test_source_replay_is_idempotent(self):
        result = invoke('file-assembly', {'record_id': 'join-new', 'goal': 'goal-3', 'approved_by': '丸页', 'gap_budget': 4}, 'operator', self.database)
        contains(self, result, {'revision': 1})
        result = invoke('file-assembly', {'record_id': 'join-new', 'goal': 'goal-3', 'approved_by': '丸页', 'gap_budget': 4}, 'operator', self.database)
        contains(self, result, {'revision': 1})

    def test_invalid_source_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('file-assembly', {'record_id': 'join-new', 'goal': 'goal-3', 'approved_by': '丸页', 'gap_budget': 22}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_source_write_requires_editor(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('file-assembly', {'record_id': 'join-new-denied', 'goal': 'goal-3', 'approved_by': '丸页', 'gap_budget': 4}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_entire_volume_cannot_be_marked_as_missing(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('file-assembly', {'record_id': 'entire_volume_cannot_be_marked_as_missing', 'goal': 'goal-3', 'approved_by': '丸页', 'gap_budget': 6}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'budget')

    def test_blank_approver_denied(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('file-assembly', {'record_id': 'blank_approver_denied', 'goal': 'goal-3', 'approved_by': ' ', 'gap_budget': 3}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_unknown_scanning_goal_denied(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('file-assembly', {'record_id': 'unknown_scanning_goal_denied', 'goal': 'none', 'approved_by': '丸页', 'gap_budget': 3}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'reference')

    def test_history_requires_write_role(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('history-assembly', {'record_id': 'join-new'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_new_record_has_history(self):
        result = invoke('file-assembly', {'record_id': 'join-new', 'goal': 'goal-3', 'approved_by': '丸页', 'gap_budget': 4}, 'operator', self.database)
        contains(self, result, {'record_id': 'join-new', 'revision': 1})
        result = invoke('history-assembly', {'record_id': 'join-new'}, 'operator', self.database)
        contains(self, result, {'revision': 1, 'next_revision': None, 'history': [{'revision': 1, 'snapshot': {'goal': 'goal-3', 'approved_by': '丸页', 'gap_budget': 4}}]})
        result = invoke('history-assembly', {'record_id': 'join-new', 'after_revision': 1}, 'operator', self.database)
        contains(self, result, {'history': []})

    def test_partition_filter_rejects_non_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-assembly', {'goal': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        result = invoke('list-assembly', {'goal': 'goal-3', 'after': 'zzzz'}, 'viewer', self.database)
        contains(self, result, {'items': [], 'next': None})

    def test_query_cursor_rejects_boolean(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-assembly', {'limit': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-assembly', {'after': []}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

