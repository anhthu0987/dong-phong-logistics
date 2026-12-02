import unittest
from datetime import datetime, timedelta
from dp_dispatch.dp_tracking_and_pod.monitor_rules import evaluate

NOW = datetime(2026,12,1,12)
ROUTE = {'segments':[{'geometry':{'coordinates':[[106,10],[106.02,10]]}}]}
def points(lat=10, seconds=60, step=15):
    return [dict(latitude=lat,longitude=106.01,recorded_at=NOW-timedelta(seconds=s)) for s in range(seconds,-1,-step)]

class MonitorRulesTests(unittest.TestCase):
    def check(self, rows, route=ROUTE, stops=None):
        return evaluate(rows,route,stops or [],NOW-timedelta(hours=1),NOW)
    def test_on_route(self):
        self.assertEqual(self.check(points())['alerts'],[])
    def test_sustained_off_route(self):
        self.assertEqual(self.check(points(10.01))['alerts'][0]['code'],'off_route')
        self.assertEqual(self.check(points(10.01,15))['alerts'],[])
    def test_lost_signal_not_stationary_or_deviation(self):
        rows=points(10.01,900)
        for p in rows:p['recorded_at']-=timedelta(seconds=180)
        self.assertEqual([a['code'] for a in self.check(rows)['alerts']],['signal_lost'])
    def test_gap_breaks_stationary_evidence(self):
        rows=points(seconds=900,step=300)
        self.assertEqual(self.check(rows)['alerts'],[])
    def test_stop_service_allowance(self):
        rows=points(seconds=660)
        self.assertEqual(self.check(rows)['alerts'][0]['code'],'long_stop')
        self.assertEqual(self.check(rows,stops=[dict(lat=10,lng=106.01,service_minutes=15)])['alerts'],[])
    def test_no_fix_and_recovery(self):
        self.assertEqual(self.check([])['signal'],'lost')
        self.assertEqual(self.check(points())['signal'],'fresh')
    def test_duplicate_and_missing_route(self):
        p=points(10.01,0)[0]
        self.assertEqual(self.check([p]*10)['alerts'],[])
        self.assertEqual(self.check(points(10.01),route={})['alerts'],[])
