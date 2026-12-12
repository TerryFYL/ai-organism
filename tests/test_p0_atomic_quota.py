"""Exercise real WAL contention across independent connections."""
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier

from organism.core.spine import OrganismSpine
from organism.organs.quota import QuotaAtlas
from tests import LedgerCase


class QuotaTests(LedgerCase):
    def setUp(self):
        super().setUp()
        self.q = QuotaAtlas(self.spine)
        self.q.create("a", "0.50")

    def test_sequential_and_release(self):
        key = self.q.reserve("a", 0.40)
        self.assertIsNotNone(key)
        self.assertIsNone(self.q.reserve("a", 0.40))
        self.assertEqual(self.q.available("a"), Decimal(".10"))
        self.q.release(key)
        self.assertEqual(self.q.available("a"), Decimal(".50"))
        with self.assertRaises(ValueError):
            self.q.release(key)

    def test_concurrent(self):
        barrier = Barrier(2)

        def hold(_):
            with OrganismSpine(self.path) as ledger:
                barrier.wait(timeout=10)
                return QuotaAtlas(ledger).reserve("a", ".40")

        with ThreadPoolExecutor(2) as workers:
            keys = list(workers.map(hold, range(2)))
        self.assertEqual(keys.count(None), 1)
        self.assertEqual(self.q.available("a"), Decimal(".10"))
        self.q.settle(next(filter(None, keys)), ".27")
        self.assertEqual(self.q.available("a"), Decimal(".23"))

    def test_cap_preserves_other_holds(self):
        first = self.q.reserve("a", ".40")
        second = self.q.reserve("a", ".10")
        with self.assertRaises(ValueError):
            self.q.settle(first, ".41")
        self.q.release(second)
        self.q.settle(first, ".50")
        self.assertIsNone(self.q.reserve("a", ".01"))
        self.q.create("b", "1")
        self.assertIsNotNone(self.q.reserve("b", "1"))
        with self.assertRaises(ValueError):
            self.q.release(first)

    def test_invalid_estimates(self):
        for amount in ("NaN", "-1", ".001", 0):
            with self.assertRaises(ValueError):
                self.q.reserve("a", amount)
