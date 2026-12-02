"""Persistent GPS alert episodes. Sensor recovery and human resolution are separate."""
import frappe
from frappe.utils import now_datetime

LABELS = {'signal_lost': 'Mất tín hiệu', 'off_route': 'Lệch tuyến', 'long_stop': 'Dừng lâu'}


def require_dispatcher():
    if frappe.session.user == 'Guest' or not (frappe.session.user == 'Administrator' or
            set(frappe.get_roles()) & {'System Manager', 'Fleet Manager'}):
        frappe.throw('Chỉ nhân viên điều phối được xử lý cảnh báo.', frappe.PermissionError)


def log(doc, action, note='', actor=None):
    doc.append('history', dict(action=action, note=note, actor=actor or frappe.session.user,
                              occurred_at=now_datetime()))


def sync(trip, alerts):
    # Serialize episode creation and operator actions on the same trip.
    frappe.db.sql('select name from `tabDelivery Trip` where name=%s for update', trip.name)
    active = {d.alert_code: d for d in frappe.get_all('GPS Incident',
        filters={'delivery_trip': trip.name, 'condition_active': 1}, fields=['name', 'alert_code'])}
    detected = {a['code']: a for a in alerts if a['code'] in LABELS}
    for code, item in active.items():
        if code not in detected:
            doc = frappe.get_doc('GPS Incident', item.name)
            doc.condition_active = 0
            doc.cleared_at = now_datetime()
            log(doc, 'Điều kiện kết thúc', 'Chuyến đã kết thúc.' if trip.status != 'In Transit'
                else 'Lần kiểm tra mới không còn ghi nhận điều kiện cảnh báo.', 'Administrator')
            doc.save(ignore_permissions=True)
    for code, alert in detected.items():
        if code in active:
            continue  # Resolving an ongoing condition must not create repeated incidents.
        doc = frappe.get_doc(dict(doctype='GPS Incident', delivery_trip=trip.name,
            vehicle=trip.vehicle, alert_code=code, title=LABELS[code], description=alert['message'],
            status='Open', condition_active=1, detected_at=now_datetime()))
        log(doc, 'Phát hiện', alert['message'], 'Administrator')
        doc.insert(ignore_permissions=True)


@frappe.whitelist()
def list_incidents(delivery_trip=None):
    require_dispatcher()
    filters = {}
    if delivery_trip:
        from dp_dispatch.tracking import readable_trip
        readable_trip(delivery_trip)
        filters['delivery_trip'] = delivery_trip
    return frappe.get_list('GPS Incident', filters=filters,
        fields=['name', 'delivery_trip', 'vehicle', 'title', 'status', 'condition_active',
                'detected_at', 'cleared_at', 'assigned_to', 'resolved_at'],
        order_by='detected_at desc', limit_page_length=500)


@frappe.whitelist()
def get_incident(name):
    require_dispatcher()
    doc = frappe.get_doc('GPS Incident', name)
    from dp_dispatch.tracking import readable_trip
    readable_trip(doc.delivery_trip)
    doc.check_permission('read')
    return doc.as_dict()


@frappe.whitelist(methods=['POST'])
def update_incident(name, action, note=None):
    require_dispatcher()
    if action not in ('acknowledge', 'note', 'resolve'):
        frappe.throw('Thao tác không hợp lệ.')
    note = (note or '').strip()
    if action in ('note', 'resolve') and not note:
        frappe.throw('Vui lòng nhập ghi chú xử lý.')
    if len(note) > 4000:
        frappe.throw('Ghi chú tối đa 4.000 ký tự.')
    initial = get_incident(name)
    frappe.db.sql('select name from `tabDelivery Trip` where name=%s for update', initial['delivery_trip'])
    doc = frappe.get_doc('GPS Incident', name, for_update=True)
    if doc.status == 'Resolved':
        frappe.throw('Cảnh báo đã xử lý; không thể sửa lịch sử.')
    if action == 'acknowledge':
        if doc.status != 'Open':
            frappe.throw('Cảnh báo đã có người tiếp nhận. Hãy tải lại thông tin.')
        doc.status = 'Acknowledged'
        doc.assigned_to = frappe.session.user
        doc.acknowledged_at = now_datetime()
    elif action == 'resolve':
        if doc.status != 'Acknowledged':
            frappe.throw('Cần tiếp nhận cảnh báo trước khi đánh dấu đã xử lý.')
        doc.status = 'Resolved'
        doc.resolved_at = now_datetime()
        doc.resolved_by = frappe.session.user
    log(doc, {'acknowledge': 'Tiếp nhận', 'note': 'Ghi chú', 'resolve': 'Đã xử lý'}[action], note)
    doc.save(ignore_permissions=True)
    return doc.as_dict()
