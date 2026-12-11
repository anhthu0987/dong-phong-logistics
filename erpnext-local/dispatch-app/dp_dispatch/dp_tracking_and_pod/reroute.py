"""Dispatcher review of an incident-triggered change to the unfinished route."""
import json
import math
import uuid

import frappe
import requests
from frappe.utils import add_to_date, get_datetime, now_datetime

from dp_dispatch.coordinates import valid_pair
from dp_dispatch.dp_dispatch.api.gps_redis import _k, _r, latest_for_trip
from dp_dispatch.planning import authorize, digest, dumps
from .monitor import read_status
from .monitor_rules import distance, reroute_reason


def context(name, lock=False, automatic=False):
    if not automatic:
        authorize()
    if lock:
        frappe.db.sql('SELECT name FROM `tabDelivery Trip` WHERE name=%s FOR UPDATE', name)
    trip = frappe.get_doc('Delivery Trip', name)
    if not automatic:
        trip.check_permission('write')
    if trip.docstatus != 1 or trip.status != 'In Transit' or trip.custom_completion_status not in (None, '', 'Open', 'Rejected'):
        frappe.throw('Chuyến không còn mở để tái tối ưu.')
    report = read_status(trip)
    reason = reroute_reason(report, now_datetime())
    pending = [s.name for s in trip.delivery_stops if not s.visited and
               s.custom_delivery_state not in ('Delivered', 'Picked Up', 'Partial', 'Returned')]
    if [row['stop'] for row in report.get('eta', [])] != pending:
        reason = None
    if not reason:
        frappe.throw('Cần cảnh báo GPS lệch tuyến hoặc dừng lâu kèm dự báo trễ khung giờ còn hiệu lực.')
    fix = latest_for_trip(name, trip.vehicle)
    if not fix or not 0 <= (now_datetime() - get_datetime(fix['recorded_at'])).total_seconds() < 120:
        frappe.throw('Đang chờ GPS mới cho chuyến.')
    return trip, reason, dict(lat=float(fix['latitude']), lng=float(fix['longitude']))


@frappe.whitelist()
def eligibility(name):
    authorize()
    trip = frappe.get_doc('Delivery Trip', name)
    trip.check_permission('write')
    return reroute_reason(read_status(trip), now_datetime())


def snapshot(trip):
    raw = frappe.db.get_value('Transport Plan', trip.custom_transport_plan, 'snapshot')
    if not raw:
        frappe.throw('Thiếu kế hoạch lấy–giao đã phát hành.')
    orders = {o['name']: o for o in json.loads(raw)['orders']}
    picked = set()
    stops = []
    for s in trip.delivery_stops:
        order = s.custom_delivery_order
        kind = s.custom_stop_type
        state = s.custom_delivery_state
        if state in ('Picked Up', 'Delivered'):
            if stops:
                frappe.throw('Tiến độ xác nhận không theo thứ tự tuyến.')
            if state == 'Picked Up':
                picked.add(order)
            else:
                picked.discard(order)
            continue
        if s.visited or state not in (None, '', 'Assigned', 'In Transit') or kind not in ('Pickup', 'Delivery') or order not in orders:
            frappe.throw('Cần đối soát điểm ngoại lệ hoặc hàng hoàn trước khi đổi tuyến.')
        point = orders[order][kind.lower()]
        stops.append(dict(id=s.name, order=order, kind=kind, weight=orders[order]['weight'],
                          lat=point['lat'], lng=point['lng'], start=str(s.custom_window_start),
                          end=str(s.custom_window_end), service=point['service']))
    if not stops or not valid_pair(trip.custom_origin_lat, trip.custom_origin_lng):
        frappe.throw('Thiếu điểm còn lại hoặc tọa độ về bãi.')
    capacity = frappe.db.get_value('Vehicle', trip.vehicle, 'custom_payload_capacity_kg')
    return dict(stops=stops, picked=sorted(picked), onboard=round(float(trip.custom_onboard_weight_kg or 0)*1000),
                capacity=math.floor(float(capacity or 0)*1000), vehicle=trip.vehicle,
                depot=frappe.parse_json(trip.custom_planned_route or '{}').get('depot') or dict(lat=trip.custom_origin_lat, lng=trip.custom_origin_lng))


@frappe.whitelist(methods=['POST'])
def preview(name):
    return _preview(name)


def _preview(name, automatic=False):
    trip, reason, origin = context(name, automatic=automatic)
    data = snapshot(trip)
    signature = digest([trip.modified, data])
    start = now_datetime()
    for s in data['stops']:
        s['earliest'] = math.ceil((get_datetime(s['start']) - start).total_seconds())
        s['latest'] = math.floor((get_datetime(s['end']) - start).total_seconds())
    try:
        response = requests.post('http://optimizer:8000/reoptimize', json=dict(data, origin=origin),
                                 headers={'X-Optimizer-Token': frappe.conf.get('optimizer_token') or ''},
                                 timeout=(4, 85))
        response.raise_for_status()
        result = response.json()
    except requests.RequestException:
        frappe.throw('Chưa tính được phương án. Kiểm tra dịch vụ tối ưu và bản đồ OSRM.')
    summary = dict(reason=reason, before=result['before'], after=result['after'], stops=result['stops'])
    if result['before'] == result['after']:
        return summary
    token = uuid.uuid4().hex
    _r().set(_k('reroute:' + token), dumps(dict(name=name, signature=signature, result=result,
             start=start, origin=origin, reason=reason)), ex=90)
    return dict(summary, token=token)


@frappe.whitelist(methods=['POST'])
def approve(name, token):
    return _apply(name, token)


def _apply(name, token, automatic=False):
    trip, reason, origin = context(name, lock=True, automatic=automatic)
    raw = _r().get(_k('reroute:' + token))
    saved = json.loads(raw) if raw else {}
    data = snapshot(trip)
    if saved.get('name') != name or saved.get('signature') != digest([trip.modified, data]):
        frappe.throw('Phương án đã hết hạn hoặc chuyến đã thay đổi. Hãy tính lại.')
    old = saved['origin']
    if distance((origin['lat'], origin['lng']), (old['lat'], old['lng'])) > 100:
        frappe.throw('Xe đã di chuyển khỏi vị trí tính tuyến. Hãy tính lại.')
    result = saved['result']
    start = get_datetime(saved['start'])
    end = add_to_date(start, seconds=result['end'])
    frappe.db.sql('SELECT name FROM `tabVehicle` WHERE name=%s FOR UPDATE', trip.vehicle)
    frappe.db.sql('SELECT name FROM `tabDriver` WHERE name=%s FOR UPDATE', trip.driver)
    if frappe.db.sql("""SELECT name FROM `tabDelivery Trip` WHERE name!=%s AND docstatus=1
        AND status IN ('Scheduled','In Transit') AND (vehicle=%s OR driver=%s)
        AND departure_time < %s AND (custom_expected_end_time IS NULL OR custom_expected_end_time > %s)
        LIMIT 1 FOR UPDATE""", (name, trip.vehicle, trip.driver, end, start)):
        frappe.throw('Giờ về mới trùng lịch chuyến khác của xe hoặc tài xế.')
    ids = [s['id'] for s in result['stops']]
    if sorted(ids) != sorted(s['id'] for s in data['stops']) or tuple(result['after']) >= tuple(result['before']):
        frappe.throw('Phương án thiếu điểm hoặc không cải thiện tuyến.')
    first = len(trip.delivery_stops) - len(result['stops']) + 1
    for idx, row in enumerate(result['stops'], first):
        frappe.db.set_value('Delivery Stop', row['id'], dict(idx=idx, custom_load_after_kg=row['load']/1000,
                            custom_planned_arrival=add_to_date(start, seconds=row['arrival'])))
    route = dict(result, vehicle=trip.vehicle, approved_by=None if automatic else frappe.session.user, automatic=automatic,
                 revision=token, applied_at=str(now_datetime()), reason=reason, origin=old)
    frappe.db.set_value('Delivery Trip', name, dict(custom_planned_route=dumps(route), custom_expected_end_time=end))
    trip.add_comment('Info', ('Hệ thống tự tái tối ưu tuyến. ' if automatic else 'Đã duyệt tái tối ưu tuyến. ') + reason)
    frappe.db.after_commit.add(lambda: _r().delete(_k('monitor:' + name)))
    return name


def run_automatic(name):
    # Throttle repeated scans of the same ongoing incident, including failed attempts.
    if not _r().set(_k('reroute-attempt:' + name), '1', nx=True, ex=60):
        return
    proposal = _preview(name, automatic=True)
    if proposal.get('token'):
        # Begin a fresh transaction before locking and rechecking trip progress.
        frappe.db.rollback()
        _apply(name, proposal['token'], automatic=True)
