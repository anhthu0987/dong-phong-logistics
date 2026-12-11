import unittest
from datetime import datetime, timedelta

from dp_dispatch.dp_tracking_and_pod.monitor_rules import reroute_reason


class TriggerTests(unittest.TestCase):
    def test_requires_recent_sensor_condition_and_lateness(self):
        now = datetime(2026, 12, 11, 10)
        for cause in ('off_route', 'long_stop'):
            report = dict(signal='fresh', checked_at=now, eta_fix=now,
                          alerts=[dict(code=cause, message='GPS'), dict(code='late_eta', message='ETA')])
            self.assertEqual(reroute_reason(report, now), 'GPS ETA')
            for invalid in [dict(signal='lost'), dict(checked_at=now-timedelta(seconds=46)),
                            dict(eta_fix=now-timedelta(seconds=120)), dict(alerts=report['alerts'][:1]),
                            dict(alerts=report['alerts'][1:])]:
                self.assertIsNone(reroute_reason(dict(report, **invalid), now))
