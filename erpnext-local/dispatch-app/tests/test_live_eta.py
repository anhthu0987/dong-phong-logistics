import unittest
from dp_dispatch.dp_tracking_and_pod.eta import forecast


class LiveEtaTests(unittest.TestCase):
    def test_wait_service_and_late_delivery(self):
        stops = [
            dict(id='pickup', idx=2, start='2026-12-11 09:15', end=None, service=8),
            dict(id='delivery', idx=3, start=None, end='2026-12-11 09:30', service=0),
        ]
        rows = forecast('2026-12-11 09:00', stops, [300, 421])
        self.assertEqual(rows[0]['eta'], '2026-12-11 09:15:00')
        self.assertEqual(rows[1]['eta'], '2026-12-11 09:30:01')
        self.assertEqual([s['late_minutes'] for s in rows], [0, 1])

    def test_missing_or_invalid_leg(self):
        for legs in ([], [-1], [None]):
            with self.subTest(legs=legs), self.assertRaises(ValueError):
                forecast('2026-12-11 09:00', [{}], legs)
