import json
import unittest

from app.observability import _per_million, _rate
from tests.support import CatalogCase, PUBLISHER, VIEWER


class RatePrecisionTests(unittest.TestCase):
    def test_single_empty_among_two_million_is_not_rounded_away(self):
        # 当班 2_000_001 笔水位查询中仅 1 笔空查。
        rate = _rate(1, 2_000_001)
        self.assertNotEqual(rate, 0.0)
        self.assertAlmostEqual(rate, 1 / 2_000_001, places=9)

    def test_per_million_keeps_two_decimal_handover_tolerance(self):
        per_million = _per_million(1, 2_000_001)
        self.assertEqual(per_million, 0.5)
        self.assertLess(abs(per_million - (1 / 2_000_001) * 1_000_000), 0.01)

    def test_zero_denominator_stays_none(self):
        self.assertIsNone(_rate(0, 0))
        self.assertIsNone(_per_million(0, 0))


class HandoverMeasurementTests(CatalogCase):
    def observe_many(self, total, empty):
        # 直接登记曝光：非空曝光携带至少一个条目，空查曝光条目为空列表。
        with self.catalog.store.transaction(write=True) as db:
            generation = db.execute("SELECT generation FROM live").fetchone()[0]
            for index in range(total):
                ids = [] if index < empty else ["RA-101"]
                db.execute("INSERT INTO impressions(id,actor,generation,ids) VALUES (?,?,?,?)",
                           (f"imp-{index:08d}", VIEWER.name, generation, json.dumps(ids)))
        return generation

    def test_one_empty_query_reports_half_per_million_not_zero(self):
        generation = self.seed()
        generation = self.observe_many(2_000_001, 1)
        measured = self.catalog.measurements(PUBLISHER, generation)
        self.assertEqual(measured["impressions"], 2_000_001)
        self.assertEqual(measured["nonempty_impressions"], 2_000_000)
        self.assertNotEqual(measured["empty_result_rate"], 0.0)
        self.assertEqual(measured["empty_result_per_million"], 0.5)

    def test_all_empty_is_one_million_per_million(self):
        generation = self.seed()
        generation = self.observe_many(1000, 1000)
        measured = self.catalog.measurements(PUBLISHER, generation)
        self.assertEqual(measured["empty_result_rate"], 1.0)
        self.assertEqual(measured["empty_result_per_million"], 1_000_000.0)
