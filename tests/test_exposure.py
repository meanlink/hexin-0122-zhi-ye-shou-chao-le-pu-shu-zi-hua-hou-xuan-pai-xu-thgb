from runtime.dispatch import invoke
from runtime.errors import BusinessError
from tests.support import ServiceCase, contains


class ExposureTests(ServiceCase):
    def test_source_record_saved(self):
        result = invoke('submit-scan', {'record_id': 'scan-b', 'book': 'book-hush', 'start': 14, 'end': 16, 'dpi': 450, 'state': 'usable', 'side': 'recto'}, 'operator', self.database)
        contains(self, result, {'record_id': 'scan-b', 'book': 'book-hush', 'start': 14, 'end': 16, 'dpi': 450, 'state': 'usable', 'side': 'recto'})

    def test_source_replay_is_idempotent(self):
        result = invoke('submit-scan', {'record_id': 'scan-b', 'book': 'book-hush', 'start': 14, 'end': 16, 'dpi': 450, 'state': 'usable', 'side': 'recto'}, 'operator', self.database)
        contains(self, result, {'revision': 1})
        result = invoke('submit-scan', {'record_id': 'scan-b', 'book': 'book-hush', 'start': 14, 'end': 16, 'dpi': 450, 'state': 'usable', 'side': 'recto'}, 'operator', self.database)
        contains(self, result, {'revision': 1})

    def test_invalid_source_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('submit-scan', {'record_id': 'scan-b', 'book': 'book-hush', 'start': 0, 'end': 16, 'dpi': 450, 'state': 'usable', 'side': 'recto'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_source_write_requires_editor(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('submit-scan', {'record_id': 'scan-b-denied', 'book': 'book-hush', 'start': 14, 'end': 16, 'dpi': 450, 'state': 'usable', 'side': 'recto'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_scan_cannot_extend_outside_binding(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('submit-scan', {'record_id': 'scan_cannot_extend_outside_binding', 'book': 'book-hush', 'start': 10, 'end': 44, 'dpi': 450, 'state': 'usable', 'side': 'recto'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'range')

    def test_bounds_cannot_reverse(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('submit-scan', {'record_id': 'bounds_cannot_reverse', 'book': 'book-hush', 'start': 15, 'end': 13, 'dpi': 450, 'state': 'usable', 'side': 'recto'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'range')

    def test_void_state_needs_review(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('submit-scan', {'record_id': 'void_state_needs_review', 'book': 'book-hush', 'start': 10, 'end': 13, 'dpi': 450, 'state': 'void', 'side': 'recto'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'state')

    def test_history_requires_write_role(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('history-exposure', {'record_id': 'scan-b'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_new_record_has_history(self):
        result = invoke('submit-scan', {'record_id': 'scan-b', 'book': 'book-hush', 'start': 14, 'end': 16, 'dpi': 450, 'state': 'usable', 'side': 'recto'}, 'operator', self.database)
        contains(self, result, {'record_id': 'scan-b', 'revision': 1})
        result = invoke('history-exposure', {'record_id': 'scan-b'}, 'operator', self.database)
        contains(self, result, {'revision': 1, 'next_revision': None, 'history': [{'revision': 1, 'snapshot': {'book': 'book-hush', 'start': 14, 'end': 16, 'dpi': 450, 'state': 'usable', 'side': 'recto'}}]})
        result = invoke('history-exposure', {'record_id': 'scan-b', 'after_revision': 1}, 'operator', self.database)
        contains(self, result, {'history': []})

    def test_partition_filter_rejects_non_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-exposure', {'book': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        result = invoke('list-exposure', {'book': 'book-hush', 'after': 'zzzz'}, 'viewer', self.database)
        contains(self, result, {'items': [], 'next': None})

    def test_query_cursor_rejects_boolean(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-exposure', {'limit': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-exposure', {'after': []}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

