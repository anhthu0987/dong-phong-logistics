"""Exercise board access and private watches against Frappe, rolling back fixtures."""
import json
from unittest.mock import patch
import frappe
from frappe.utils import now_datetime
from dp_dispatch.dp_tracking_and_pod.monitor import get_dispatch_board
from dp_dispatch.dp_dispatch.api import gps_redis


def run():
    frappe.set_user('Administrator')
    trip = frappe.get_all('Delivery Trip', filters={'docstatus': 1}, pluck='name', limit=1)[0]
    prefix = 'dispatch-board-test:' + frappe.generate_hash(length=12) + ':'
    redis = gps_redis._r()
    checks = []
    try:
        frappe.db.set_value('Delivery Trip', trip, 'status', 'In Transit')
        with patch.object(gps_redis, '_k', lambda key: prefix + key):
            report = dict(signal='lost', checked_at=str(now_datetime()),
                alerts=[dict(code='signal_lost', message='Không nhận tọa độ mới')])
            redis.set(prefix+'monitor:'+trip, json.dumps(report))
            rows = get_dispatch_board()['trips']
            row = next(r for r in rows if r.name == trip)
            assert row.monitoring['alerts'][0]['code'] == 'signal_lost'
            assert redis.zscore(prefix+'watch:'+trip, 'Administrator') is not None
            checks.append('Authorized board reads active alert and renews private watch')
            frappe.db.set_value('Delivery Trip', trip, 'status', 'Completed')
            assert trip not in [r.name for r in get_dispatch_board()['trips']]
            checks.append('Completed trips disappear even when old monitor cache remains')
            for user in ['Guest', 'minh.tran@dongphong.example']:
                frappe.set_user(user)
                try:
                    get_dispatch_board()
                except frappe.PermissionError:
                    checks.append('Board access denied: ' + ('Guest' if user == 'Guest' else 'driver'))
                else:
                    raise AssertionError('Unauthorized board access')
        return dict(checks=checks, retained=False)
    finally:
        frappe.db.rollback()
        keys=list(redis.scan_iter(match=prefix+'*'))
        if keys: redis.delete(*keys)


if __name__ == '__main__':
    frappe.init(site='logistics-v16.localhost', sites_path='/home/frappe/frappe-bench/sites')
    frappe.connect()
    try: print(json.dumps(run(), ensure_ascii=False))
    finally: frappe.destroy()
