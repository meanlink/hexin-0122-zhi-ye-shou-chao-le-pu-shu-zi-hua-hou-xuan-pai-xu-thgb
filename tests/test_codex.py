from runtime.dispatch import invoke
from runtime.errors import BusinessError
from tests.support import ServiceCase, contains


class CodexTests(ServiceCase):
    def test_source_record_saved(self):
        result = invoke('catalog-codex', {'record_id': 'second-book', 'siglum': 'BN-29', 'folios': 42, 'first_leaf': 7, 'layout': 'dual', 'state': 'intake'}, 'operator', self.database)
        contains(self, result, {'record_id': 'second-book', 'siglum': 'BN-29', 'folios': 42, 'first_leaf': 7, 'layout': 'dual', 'state': 'intake'})

    def test_source_replay_is_idempotent(self):
        result = invoke('catalog-codex', {'record_id': 'second-book', 'siglum': 'BN-29', 'folios': 42, 'first_leaf': 7, 'layout': 'dual', 'state': 'intake'}, 'operator', self.database)
        contains(self, result, {'revision': 1})
        result = invoke('catalog-codex', {'record_id': 'second-book', 'siglum': 'BN-29', 'folios': 42, 'first_leaf': 7, 'layout': 'dual', 'state': 'intake'}, 'operator', self.database)
        contains(self, result, {'revision': 1})

    def test_invalid_source_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('catalog-codex', {'record_id': 'second-book', 'siglum': 'BN-29', 'folios': False, 'first_leaf': 7, 'layout': 'dual', 'state': 'intake'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

    def test_source_write_requires_editor(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('catalog-codex', {'record_id': 'second-book-denied', 'siglum': 'BN-29', 'folios': 42, 'first_leaf': 7, 'layout': 'dual', 'state': 'intake'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_reject_reversed_binding(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('catalog-codex', {'record_id': 'reject_reversed_binding', 'siglum': 'HSH-9', 'folios': 42, 'first_leaf': 44, 'layout': 'dual', 'state': 'intake'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'leaf')

    def test_dual_binding_requires_spread(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('catalog-codex', {'record_id': 'dual_binding_requires_spread', 'siglum': 'HSH-9', 'folios': 42, 'first_leaf': 42, 'layout': 'dual', 'state': 'intake'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'spread')

    def test_closed_initial_record_denied(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('catalog-codex', {'record_id': 'closed_initial_record_denied', 'siglum': 'HSH-9', 'folios': 42, 'first_leaf': 7, 'layout': 'dual', 'state': 'closed'}, 'operator', self.database)
        self.assertEqual(rejected.exception.status, 422)
        self.assertEqual(rejected.exception.code, 'state')

    def test_history_requires_write_role(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('history-codex', {'record_id': 'second-book'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')

    def test_new_record_has_history(self):
        result = invoke('catalog-codex', {'record_id': 'second-book', 'siglum': 'BN-29', 'folios': 42, 'first_leaf': 7, 'layout': 'dual', 'state': 'intake'}, 'operator', self.database)
        contains(self, result, {'record_id': 'second-book', 'revision': 1})
        result = invoke('history-codex', {'record_id': 'second-book'}, 'operator', self.database)
        contains(self, result, {'revision': 1, 'next_revision': None, 'history': [{'revision': 1, 'snapshot': {'siglum': 'BN-29', 'folios': 42, 'first_leaf': 7, 'layout': 'dual', 'state': 'intake'}}]})
        result = invoke('history-codex', {'record_id': 'second-book', 'after_revision': 1}, 'operator', self.database)
        contains(self, result, {'history': []})

    def test_partition_filter_rejects_non_value(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-codex', {'siglum': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        result = invoke('list-codex', {'siglum': 'BN-29', 'after': 'zzzz'}, 'viewer', self.database)
        contains(self, result, {'items': [], 'next': None})

    def test_query_cursor_rejects_boolean(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-codex', {'limit': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')
        with self.assertRaises(BusinessError) as rejected:
            invoke('list-codex', {'after': []}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

