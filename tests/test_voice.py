from runtime.dispatch import invoke
from runtime.errors import BusinessError
from tests.support import ServiceCase, contains


class VoiceTests(ServiceCase):
    def test_source_record_saved(self):
        result = invoke('mark-voice', {'record_id': 'mark-b', 'scan': 'scan-17', 'part': 'tenor', 'first': 10, 'last': 12, 'confidence': 83}, 'operator', self.database)
        contains(self, result, {'record_id': 'mark-b', 'scan': 'scan-17', 'part': 'tenor', 'first': 10, 'last': 12, 'confidence': 83})

    def test_source_replay_is_idempotent(self):
        result = invoke('mark-voice', {'record_id': 'mark-b', 'scan': 'scan-17', 'part': 'tenor', 'first': 10, 'last': 12, 'confidence': 83}, 'operator', self.database)
        contains(self, result, {'revision': 1})
        result = invoke('mark-voice', {'record_id': 'mark-b', 'scan': 'scan-17', 'part': 'tenor', 'first': 10, 'last': 12, 'confidence': 83}, 'operator', self.database)
        contains(self, result, {'revision': 1})

    def test_invalid_source_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('mark-voice', {'record_id': 'mark-b', 'scan': 'scan-17', 'part': 'other', 'first': 10, 'last': 12, 'confidence': 83}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_source_write_requires_editor(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('mark-voice', {'record_id': 'mark-b-denied', 'scan': 'scan-17', 'part': 'tenor', 'first': 10, 'last': 12, 'confidence': 83}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_out_of_scan_interval_denied(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('mark-voice', {'record_id': 'out_of_scan_interval_denied', 'scan': 'scan-17', 'part': 'alto', 'first': 10, 'last': 15, 'confidence': 83}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'interval')

    def test_reversed_interval_denied(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('mark-voice', {'record_id': 'reversed_interval_denied', 'scan': 'scan-17', 'part': 'alto', 'first': 13, 'last': 12, 'confidence': 83}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'interval')

    def test_weak_annotation_stays_manual(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('mark-voice', {'record_id': 'weak_annotation_stays_manual', 'scan': 'scan-17', 'part': 'alto', 'first': 10, 'last': 12, 'confidence': 40}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'uncertain')

    def test_history_requires_write_role(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('history-voice', {'record_id': 'mark-b'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_new_record_has_history(self):
        result = invoke('mark-voice', {'record_id': 'mark-b', 'scan': 'scan-17', 'part': 'tenor', 'first': 10, 'last': 12, 'confidence': 83}, 'operator', self.database)
        contains(self, result, {'record_id': 'mark-b', 'revision': 1})
        result = invoke('history-voice', {'record_id': 'mark-b'}, 'operator', self.database)
        contains(self, result, {'revision': 1, 'next_revision': None, 'history': [{'revision': 1, 'snapshot': {'scan': 'scan-17', 'part': 'tenor', 'first': 10, 'last': 12, 'confidence': 83}}]})
        result = invoke('history-voice', {'record_id': 'mark-b', 'after_revision': 1}, 'operator', self.database)
        contains(self, result, {'history': []})

    def test_partition_filter_rejects_non_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-voice', {'scan': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        result = invoke('list-voice', {'scan': 'scan-17', 'after': 'zzzz'}, 'viewer', self.database)
        contains(self, result, {'items': [], 'next': None})

    def test_query_cursor_rejects_boolean(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-voice', {'limit': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-voice', {'after': []}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

