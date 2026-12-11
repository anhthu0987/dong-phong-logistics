"""Price a consignment before dispatch using confirmed road endpoints."""
from decimal import Decimal

import frappe
import requests

from dp_dispatch.coordinates import valid_pair
from dp_dispatch.freight_pricing import amount
from dp_dispatch.planning import digest


def road_km(pickup, delivery):
    points = []
    for name in (pickup, delivery):
        address = frappe.get_doc('Address', name)
        address.check_permission('read')
        lat, lng = address.custom_latitude, address.custom_longitude
        if address.disabled or not address.custom_routing_confirmed or not valid_pair(lat, lng):
            frappe.throw('Cần địa chỉ đang sử dụng có tọa độ đã xác nhận.')
        points.append(dict(lat=float(lat), lng=float(lng)))
    try:
        response = requests.post('http://optimizer:8000/leg-times', json={'points': points},
                                 headers={'X-Optimizer-Token': frappe.conf.get('optimizer_token') or ''},
                                 timeout=(4, 45))
        response.raise_for_status()
        meters, = response.json()['meters']
        if type(meters) is not int or meters <= 0:
            raise ValueError
    except (requests.RequestException, KeyError, ValueError, TypeError):
        frappe.throw('Chưa xác định được quãng đường bộ giữa hai địa chỉ. Kiểm tra tọa độ và dịch vụ OSRM.')
    return Decimal(meters) / 1000


@frappe.whitelist(methods=['POST'])
def calculate(company, pickup, delivery, lines):
    frappe.has_permission('Quotation', 'create', throw=True)
    frappe.get_doc('Company', company).check_permission('read')
    tariffs = frappe.get_list('Freight Tariff', filters={'company': company, 'enabled': 1,
                              'cost_per_km': ['>', 0]}, pluck='name', limit_page_length=2)
    if len(tariffs) != 1:
        frappe.throw('Cần đúng một biểu cước theo km đang áp dụng cho công ty.')
    tariff = frappe.get_doc('Freight Tariff', tariffs[0])
    packages = 0
    weight = Decimal(0)
    try:
        for line in frappe.parse_json(lines):
            qty, kg = amount(line['qty']), amount(line['kg'])
            if qty < 1 or qty != qty.to_integral_value() or kg <= 0:
                raise ValueError
            packages += int(qty)
            weight += qty * kg
    except (ValueError, TypeError, KeyError):
        frappe.throw('Mỗi dòng cần số kiện nguyên dương và số kg mỗi kiện lớn hơn 0.')
    if not packages:
        frappe.throw('Cần ít nhất một kiện hàng.')
    km = road_km(pickup, delivery)
    total = tariff.price(packages, weight, km)
    details = dict(company=company, pickup=pickup, delivery=delivery, tariff=tariff.name,
                   tariff_modified=str(tariff.modified), km=str(km), packages=packages,
                   total_kg=str(weight), total=total, currency='VND')
    return dict(details, version=digest(details))


def priced_lines(rows, total, packages):
    # Allocate whole VND across packages so the saved line amounts sum to the quoted total.
    unit, extra = divmod(total, packages)
    for row in rows:
        qty = int(amount(row['qty']))
        higher = min(extra, qty)
        for count, rate in ((higher, unit + 1), (qty - higher, unit)):
            if count:
                yield dict(row, qty=count, rate=rate)
        extra -= higher
