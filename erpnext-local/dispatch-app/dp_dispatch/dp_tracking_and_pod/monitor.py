"""Background advisory monitoring. GPS storage and trip operations stay separate."""
import json
import frappe
from frappe.utils import now_datetime, add_to_date
from .monitor_rules import evaluate, reroute_reason


@frappe.whitelist(methods=['POST'])
def get_dispatch_board():
    """Permission-scoped snapshot plus short-lived private realtime watches."""
    from .realtime import watch_trip
    if frappe.session.user == 'Guest' or not (
        frappe.session.user == 'Administrator' or
        set(frappe.get_roles()) & {'System Manager', 'Fleet Manager'}
    ):
        frappe.throw('Chỉ nhân viên điều phối được xem bảng giám sát.', frappe.PermissionError)
    rows = frappe.get_list('Delivery Trip', filters={'docstatus': 1, 'status': 'In Transit'},
        fields=['name', 'vehicle', 'driver_name', 'status', 'docstatus'],
        order_by='departure_time desc', limit_page_length=501)
    truncated = len(rows) > 500
    rows = rows[:500]
    for row in rows:
        watch_trip(row.name)
        row['monitoring'] = read_status(row)
    return dict(trips=rows, truncated=truncated, checked_at=str(now_datetime()))


def read_status(trip):
    from dp_dispatch.dp_dispatch.api.gps_redis import _r, _k
    if trip.docstatus != 1 or trip.status != 'In Transit':
        return dict(alerts=[], signal='inactive')
    raw = _r().get(_k('monitor:' + trip.name))
    return json.loads(raw) if raw else dict(alerts=[], signal='waiting', message='Đang chờ kiểm tra GPS.')


def scan():
    from dp_dispatch.dp_dispatch.api.gps_redis import _r, _k, latest_for_trip
    from dp_dispatch.tracking import coordinates
    from .realtime import publish_to_watchers
    redis = _r()
    # One worker per site; token-safe release prevents unlocking another worker.
    lock = redis.lock(_k('monitor_lock'), timeout=90, blocking=False)
    if not lock.acquire(blocking=False):
        return
    try:
        frappe.db.rollback()  # Fresh committed view in the long-running flusher.
        for name in frappe.get_all('Delivery Trip', filters={'docstatus':1,'status':'In Transit'}, pluck='name'):
            trip = frappe.get_doc('Delivery Trip',name)
            now = now_datetime()
            rows = frappe.get_all('GPS Log', filters={'delivery_trip':name,'vehicle':trip.vehicle,
                'recorded_at':['>=',add_to_date(now,hours=-1)]},
                fields=['recorded_at','latitude','longitude'], order_by='recorded_at desc', limit_page_length=20000)
            latest = latest_for_trip(name,trip.vehicle)
            if latest:
                rows.append(latest)
            try:
                route = json.loads(trip.get('custom_planned_route') or '{}')
            except ValueError:
                route = {}
            stops=[]
            for s in trip.delivery_stops:
                lat,lng=coordinates(s)
                stops.append(dict(lat=lat,lng=lng,service_minutes=s.get('custom_service_minutes')))
            result = evaluate(rows,route,stops,trip.get('custom_started_at') or now,now)
            if result['signal'] == 'fresh':
                from .eta import schedule
                from .monitor_rules import dt
                fix = max((r for r in rows if dt(r['recorded_at']) <= now), key=lambda r: dt(r['recorded_at']))
                remaining = [
                    dict(id=s.name, idx=s.idx, start=s.custom_window_start, end=s.custom_window_end,
                         service=s.custom_service_minutes, lat=point['lat'], lng=point['lng'])
                    for s, point in zip(trip.delivery_stops, stops)
                    if not s.visited and s.custom_delivery_state not in ('Delivered', 'Picked Up', 'Partial', 'Returned')
                ]
                if remaining and all(s['lat'] is not None for s in remaining):
                    prediction = schedule(trip, fix, remaining, redis)
                    if prediction:
                        result['eta'] = prediction['rows']
                        result['eta_fix'] = prediction['fix']
                        late = next((s for s in prediction['rows'] if s['late_minutes']), None)
                        if late:
                            result['alerts'].append(dict(code='late_eta', message=(
                                f"Điểm {late['idx']} dự kiến trễ {late['late_minutes']} phút so với cuối khung nhận."
                            )))
            from .incidents import sync
            sync(trip, result['alerts'])
            result.update(delivery_trip=name,vehicle=trip.vehicle)
            redis.set(_k('monitor:'+name),json.dumps(result,default=str),ex=86400)
            if reroute_reason(result, now) and not redis.exists(_k('reroute-attempt:' + name)):
                from dp_dispatch.planning import digest
                frappe.enqueue('dp_dispatch.dp_tracking_and_pod.reroute.run_automatic', name=name,
                               queue='short', job_id='auto-reroute-' + digest(name),
                               deduplicate=True, enqueue_after_commit=True)
            publish_to_watchers(trip,'dp_tracking_status',result)
        # Keep unresolved operator work after a trip ends, but end its sensor condition.
        from .incidents import sync
        for name in set(frappe.get_all('GPS Incident', filters={'condition_active': 1}, pluck='delivery_trip')):
            trip = frappe.get_doc('Delivery Trip', name)
            if trip.status != 'In Transit' or trip.docstatus != 1:
                sync(trip, [])
        frappe.db.commit()
    finally:
        if lock.owned():
            lock.release()
