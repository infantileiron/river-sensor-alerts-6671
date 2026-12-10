from unittest import TestCase

from app.domain.contracts import POLICY, Q, RECORDS
from app.domain.engine import evaluate
from app.domain.workflow import apply


C = {'actor': 'demo-viewer', 'role': 'viewer', 'generation': 1, 'revision': 1}
REPLACE = {'station': 'BRIDGE', 'epoch': 7, 'minute': 406, 'serial': 'SN-711'}
NOTICE = {'station': 'BRIDGE', 'epoch': 8, 'observed': 406, 'storm': 'D37', 'title': '新桥水位',
          'confidence': 100, 'public': True, 'value_mm': 3290, 'alert': 'RA-106', 'topic': 'stage'}


def merge(records, output):
    rows = {row['id']: row for row in records}
    rows.update((row['id'], row) for row in output['changes'])
    return list(rows.values())


class RiverTests(TestCase):
    def test_public_candidates_decay_with_age_and_ignore_private_alert(self):
        result = evaluate(Q, RECORDS, POLICY, C)
        self.assertEqual([(x['id'], x['quality']) for x in result['items']], [('RA-101', 95), ('RA-104', 86)])

    def test_replacement_routes_to_second_station_immediately(self):
        changed = apply('replace_sensor', REPLACE, RECORDS, POLICY, C)
        result = evaluate(Q, merge(RECORDS, changed), POLICY, C)
        self.assertEqual(result['items'][0]['id'], 'RA-104')
        self.assertEqual(result['excluded'], {'设备代次失效': 1})

    def test_new_hardware_can_publish_same_storm_fresh_reading(self):
        rows = merge(RECORDS, apply('replace_sensor', REPLACE, RECORDS, POLICY, C))
        changed = apply('file_alert', NOTICE, rows, POLICY, C)
        result = evaluate(Q, merge(rows, changed), POLICY, C)
        self.assertEqual(result['items'][0]['sensor_epoch'], 8)
        self.assertEqual(result['items'][0]['id'], 'RA-106')

    def test_replacement_rejects_backdating_and_reused_serial(self):
        for change in (dict(REPLACE, minute=402), dict(REPLACE, serial='SN-501')):
            with self.assertRaises(ValueError):
                apply('replace_sensor', change, RECORDS, POLICY, C)

    def test_future_reading_is_hidden_even_in_same_storm(self):
        result = evaluate(dict(Q, minute=400), RECORDS, POLICY, C)
        self.assertEqual([x['id'] for x in result['items']], ['RA-104'])

    def test_storm_end_does_not_reuse_storm_alert_in_calm_window(self):
        result = evaluate(dict(Q, minute=447), RECORDS, POLICY, C)
        self.assertEqual(result['excluded'], {'风雨轮次不符': 2})

    def test_wrong_incident_blocks_publication(self):
        rows = merge(RECORDS, apply('replace_sensor', REPLACE, RECORDS, POLICY, C))
        with self.assertRaisesRegex(ValueError, '风雨轮次'):
            apply('file_alert', dict(NOTICE, storm=None), rows, POLICY, C)

    def test_source_confidence_floor_counts_physical_age(self):
        result = evaluate(Q, RECORDS, dict(POLICY, minimum=90), C)
        self.assertEqual(result['excluded'], {'观测可信度不足': 1})

    def test_malformed_query_rejected(self):
        with self.assertRaises(ValueError):
            evaluate(dict(Q, minute=False), RECORDS, POLICY, C)
