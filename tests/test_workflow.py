from runtime.dispatch import invoke
from runtime.errors import BusinessError
from tests.support import ServiceCase, contains


class WorkflowTests(ServiceCase):
    def test_current_result_with_lineage(self):
        result = invoke('compose-ordered-leaves', {'record_id': 'join-4'}, 'viewer', self.database)
        contains(self, result, {'part': 'alto', 'gaps': [{'leaf': 9, 'side': None}, {'leaf': 13, 'side': None}, {'leaf': 14, 'side': None}]})
        result = invoke('scan-voice-shortlist', {'record_id': 'goal-3'}, 'viewer', self.database)
        contains(self, result, {'matching_marks': ['alto-02']})
        result = invoke('voice-intervals', {'record_id': 'scan-17'}, 'viewer', self.database)
        contains(self, result, {'voices': [{'part': 'alto', 'first': 10}], 'scan_revision': 1})

    def test_source_transition_removes_dependent_result(self):
        result = invoke('compose-ordered-leaves', {'record_id': 'join-4'}, 'viewer', self.database)
        contains(self, result, {'part': 'alto', 'gaps': [{'leaf': 9, 'side': None}, {'leaf': 13, 'side': None}, {'leaf': 14, 'side': None}]})
        result = invoke('void-scan', {'record_id': 'scan-17', 'expected': 1}, 'admin', self.database)
        contains(self, result, {'revision': 2})
        with self.assertRaises(BusinessError) as rejected:
            invoke('compose-ordered-leaves', {'record_id': 'join-4'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'missing_leaves')

    def test_permission_preserves_live_result(self):
        result = invoke('compose-ordered-leaves', {'record_id': 'join-4'}, 'viewer', self.database)
        contains(self, result, {'part': 'alto', 'gaps': [{'leaf': 9, 'side': None}, {'leaf': 13, 'side': None}, {'leaf': 14, 'side': None}]})
        with self.assertRaises(BusinessError) as rejected:
            invoke('void-scan', {'record_id': 'scan-17', 'expected': 1}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 403)
        self.assertEqual(rejected.exception.code, 'forbidden')
        result = invoke('compose-ordered-leaves', {'record_id': 'join-4'}, 'viewer', self.database)
        contains(self, result, {'part': 'alto', 'gaps': [{'leaf': 9, 'side': None}, {'leaf': 13, 'side': None}, {'leaf': 14, 'side': None}]})
        result = invoke('scan-voice-shortlist', {'record_id': 'goal-3'}, 'viewer', self.database)
        contains(self, result, {'matching_marks': ['alto-02']})
        result = invoke('voice-intervals', {'record_id': 'scan-17'}, 'viewer', self.database)
        contains(self, result, {'voices': [{'part': 'alto', 'first': 10}], 'scan_revision': 1})

    def test_stale_update_leaves_result_and_versions(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('void-scan', {'record_id': 'scan-17', 'expected': 99}, 'admin', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'stale')
        result = invoke('compose-ordered-leaves', {'record_id': 'join-4'}, 'viewer', self.database)
        contains(self, result, {'part': 'alto', 'gaps': [{'leaf': 9, 'side': None}, {'leaf': 13, 'side': None}, {'leaf': 14, 'side': None}]})
        result = invoke('scan-voice-shortlist', {'record_id': 'goal-3'}, 'viewer', self.database)
        contains(self, result, {'matching_marks': ['alto-02']})
        result = invoke('voice-intervals', {'record_id': 'scan-17'}, 'viewer', self.database)
        contains(self, result, {'voices': [{'part': 'alto', 'first': 10}], 'scan_revision': 1})

    def test_repeat_read_cannot_outlive_source(self):
        result = invoke('compose-ordered-leaves', {'record_id': 'join-4'}, 'viewer', self.database)
        contains(self, result, {'part': 'alto', 'gaps': [{'leaf': 9, 'side': None}, {'leaf': 13, 'side': None}, {'leaf': 14, 'side': None}]})
        result = invoke('compose-ordered-leaves', {'record_id': 'join-4'}, 'viewer', self.database)
        contains(self, result, {'part': 'alto', 'gaps': [{'leaf': 9, 'side': None}, {'leaf': 13, 'side': None}, {'leaf': 14, 'side': None}]})
        result = invoke('void-scan', {'record_id': 'scan-17', 'expected': 1}, 'admin', self.database)
        contains(self, result, {'revision': 2})
        with self.assertRaises(BusinessError) as rejected:
            invoke('compose-ordered-leaves', {'record_id': 'join-4'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'missing_leaves')
        with self.assertRaises(BusinessError) as rejected:
            invoke('compose-ordered-leaves', {'record_id': 'join-4'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'missing_leaves')

    def test_unknown_endpoint_rejects_missing_record(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('compose-ordered-leaves', {'record_id': 'missing'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 404)
        self.assertEqual(rejected.exception.code, 'not_found')

    def test_repeated_transition_must_match_current_revision(self):
        result = invoke('void-scan', {'record_id': 'scan-17', 'expected': 1}, 'admin', self.database)
        contains(self, result, {'revision': 2})
        with self.assertRaises(BusinessError) as rejected:
            invoke('void-scan', {'record_id': 'scan-17', 'expected': 1}, 'admin', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'stale')
        with self.assertRaises(BusinessError) as rejected:
            invoke('compose-ordered-leaves', {'record_id': 'join-4'}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(rejected.exception.code, 'missing_leaves')

    def test_bad_context_identifier_rejected(self):
        with self.assertRaises(BusinessError) as rejected:
            invoke('compose-ordered-leaves', {'record_id': True}, 'viewer', self.database)
        self.assertEqual(rejected.exception.status, 400)
        self.assertEqual(rejected.exception.code, 'input')

