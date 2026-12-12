"""Simultaneous callers arrive before the first failing response."""
import unittest

from organism.organs.breaker import FixedCooldownBreaker, HalfOpenBreaker, State


class BreakerTests(unittest.TestCase):
    def test_persistent_outage(self):
        def failures(breaker):
            breaker.complete(breaker.acquire(0), False, 0)
            count = 0
            for tick in range(5, 26, 5):
                self.assertIsNone(breaker.acquire(tick-1))
                batch = [breaker.acquire(tick) for _ in range(30)]
                for permit in batch:
                    if permit is not None:
                        count += 1
                        breaker.complete(permit, False, tick)
                self.assertEqual(breaker.state, State.OPEN)
            return count
        self.assertEqual(failures(HalfOpenBreaker(5)), 5)
        self.assertEqual(failures(FixedCooldownBreaker(5)), 150)

    def test_gradual_recovery_and_stale_results(self):
        breaker = HalfOpenBreaker(2, 2)
        old = breaker.acquire(0)
        breaker.complete(breaker.acquire(0), False, 0)
        one = breaker.acquire(2)
        breaker.complete(old, True, 2)
        self.assertIsNone(breaker.acquire(2))
        breaker.complete(one, True, 2)
        a, b = breaker.acquire(3), breaker.acquire(3)
        self.assertIsNone(breaker.acquire(3))
        breaker.complete(a, True, 3)
        self.assertEqual(breaker.state, State.HALF_OPEN)
        self.assertIsNone(breaker.acquire(3))
        breaker.complete(b, True, 3)
        self.assertEqual(breaker.state, State.CLOSED)
