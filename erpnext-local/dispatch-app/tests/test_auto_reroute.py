"""Exercise the automatic worker without a live ERPNext site."""
import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


class AutomaticRerouteTests(unittest.TestCase):
    def setUp(self):
        names = ['frappe', 'frappe.utils', 'requests', 'dp_dispatch.coordinates',
                 'dp_dispatch.dp_dispatch.api.gps_redis', 'dp_dispatch.planning',
                 'dp_dispatch.dp_tracking_and_pod.monitor']
        self.modules = {name: MagicMock() for name in names}
        path = Path(__file__).resolve().parents[1] / 'dp_dispatch/dp_tracking_and_pod/reroute.py'
        with patch.dict(sys.modules, self.modules):
            ns = runpy.run_path(str(path), run_name='dp_dispatch.dp_tracking_and_pod.reroute')
        self.run_worker = ns['run_automatic']
        self.redis = ns['_r'].return_value
        self.preview = MagicMock()
        self.apply = MagicMock()
        self.run_worker.__globals__.update(_preview=self.preview, _apply=self.apply)

    def test_eligible_proposal_applied_in_fresh_transaction(self):
        self.preview.return_value = {'token':'reviewed'}
        self.run_worker('T1')
        self.preview.assert_called_once_with('T1', automatic=True)
        self.modules['frappe'].db.rollback.assert_called_once()
        self.apply.assert_called_once_with('T1', 'reviewed', automatic=True)

    def test_repeat_scan_skipped(self):
        self.redis.set.return_value = False
        self.run_worker('T1')
        self.preview.assert_not_called()
        self.apply.assert_not_called()

    def test_no_improvement_keeps_current_route(self):
        self.preview.return_value = {'before':[1,60,300], 'after':[1,60,300]}
        self.run_worker('T1')
        self.apply.assert_not_called()
