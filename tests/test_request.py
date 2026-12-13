from runtime.dispatch import invoke
from runtime.errors import BusinessError
from tests.support import ServiceCase, contains


class RequestTests(ServiceCase):
    def test_source_record_saved(self):
        result = invoke('request-voice-pages', {'record_id': 'goal-new', 'book': 'book-hush', 'part': 'bass', 'start': 9, 'stop': 14, 'minimum_dpi': 300, 'order': 'folio'}, 'operator', self.database)
        contains(self, result, {'record_id': 'goal-new', 'book': 'book-hush', 'part': 'bass', 'start': 9, 'stop': 14, 'minimum_dpi': 300, 'order': 'folio'})

    def test_source_replay_is_idempotent(self):
        result = invoke('request-voice-pages', {'record_id': 'goal-new', 'book': 'book-hush', 'part': 'bass', 'start': 9, 'stop': 14, 'minimum_dpi': 300, 'order': 'folio'}, 'operator', self.database)
        contains(self, result, {'revision': 1})
        result = invoke('request-voice-pages', {'record_id': 'goal-new', 'book': 'book-hush', 'part': 'bass', 'start': 9, 'stop': 14, 'minimum_dpi': 300, 'order': 'folio'}, 'operator', self.database)
        contains(self, result, {'revision': 1})

    def test_invalid_source_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('request-voice-pages', {'record_id': 'goal-new', 'book': 'book-hush', 'part': 'bass', 'start': 9, 'stop': 14, 'minimum_dpi': 12, 'order': 'folio'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_source_write_requires_editor(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('request-voice-pages', {'record_id': 'goal-new-denied', 'book': 'book-hush', 'part': 'bass', 'start': 9, 'stop': 14, 'minimum_dpi': 300, 'order': 'folio'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_extent_cannot_reverse(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('request-voice-pages', {'record_id': 'extent_cannot_reverse', 'book': 'book-hush', 'part': 'alto', 'start': 15, 'stop': 14, 'minimum_dpi': 300, 'order': 'folio'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'range')

    def test_extent_stays_inside_bound_volume(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('request-voice-pages', {'record_id': 'extent_stays_inside_bound_volume', 'book': 'book-hush', 'part': 'alto', 'start': 3, 'stop': 14, 'minimum_dpi': 300, 'order': 'folio'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'range')

    def test_invalid_multi_voice_field(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('request-voice-pages', {'record_id': 'invalid_multi_voice_field', 'book': 'book-hush', 'part': 'all', 'start': 9, 'stop': 14, 'minimum_dpi': 300, 'order': 'folio'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_history_requires_write_role(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('history-request', {'record_id': 'goal-new'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_new_record_has_history(self):
        result = invoke('request-voice-pages', {'record_id': 'goal-new', 'book': 'book-hush', 'part': 'bass', 'start': 9, 'stop': 14, 'minimum_dpi': 300, 'order': 'folio'}, 'operator', self.database)
        contains(self, result, {'record_id': 'goal-new', 'revision': 1})
        result = invoke('history-request', {'record_id': 'goal-new'}, 'operator', self.database)
        contains(self, result, {'revision': 1, 'next_revision': None, 'history': [{'revision': 1, 'snapshot': {'book': 'book-hush', 'part': 'bass', 'start': 9, 'stop': 14, 'minimum_dpi': 300, 'order': 'folio'}}]})
        result = invoke('history-request', {'record_id': 'goal-new', 'after_revision': 1}, 'operator', self.database)
        contains(self, result, {'history': []})

    def test_partition_filter_rejects_non_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-request', {'book': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        result = invoke('list-request', {'book': 'book-hush', 'after': 'zzzz'}, 'viewer', self.database)
        contains(self, result, {'items': [], 'next': None})

    def test_query_cursor_rejects_boolean(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-request', {'limit': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-request', {'after': []}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

