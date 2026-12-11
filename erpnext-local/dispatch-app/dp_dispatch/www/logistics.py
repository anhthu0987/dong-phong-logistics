"""Permission-aware logistics workspace backed by Frappe documents."""
from decimal import Decimal, InvalidOperation
from urllib.parse import quote, urlencode

import frappe
from dp_dispatch.api import address_label, make_delivery_order_from_quotation
from frappe.utils import cint, now_datetime
from dp_dispatch.www._operations import DEADLINE_FIELDS, order_overdue
from frappe.utils.formatters import format_value

no_cache = 1

# Navigation describes the UI; Frappe decides membership and record visibility.
REGISTERS = {
    "sales": ("Báo giá", "Quotation", ("party_name", "transaction_date", "grand_total", "status")),
    "orders": ("Đơn vận chuyển", "Delivery Order", ("customer", "quotation", "shipping_fee", "docstatus")),
    "fleet": ("Đội xe", "Vehicle", ("license_plate", "make", "model", "company")),
    "planning": ("Kế hoạch vận chuyển", "Transport Plan", ("company", "departure", "status")),
    "tracking": ("Chuyến và giao nhận", "Delivery Trip", ("driver", "vehicle", "departure_time", "status")),
    "accounts": ("Hóa đơn và đối soát", "Sales Invoice", ("customer", "posting_date", "grand_total", "outstanding_amount", "status")),
}
PAGES = {
    "monitor": ("Giám sát và cảnh báo", "dispatch-monitor"),
    "driver": ("Lịch trình tài xế", "driver-gps"),
}
LABELS = {
    "party_name": "Khách hàng", "customer": "Khách hàng", "transaction_date": "Ngày báo giá",
    "grand_total": "Tổng tiền", "status": "Trạng thái", "quotation": "Báo giá",
    "shipping_fee": "Cước vận chuyển", "docstatus": "Chứng từ", "license_plate": "Biển số",
    "make": "Hãng xe", "model": "Dòng xe", "company": "Công ty", "departure": "Giờ xuất phát",
    "driver": "Tài xế", "vehicle": "Xe", "departure_time": "Giờ xuất phát", "posting_date": "Ngày ghi sổ",
    "outstanding_amount": "Còn phải thu",
}
PAGE_SIZE = 30


ORDER_OPTIONS = {
    "fee_payer": "Bên trả cước", "custom_payment_policy": "Điều kiện thanh toán",
    "custom_payment_due_date": "Hạn thanh toán", "custom_required_vehicle_type": "Loại xe yêu cầu",
    "pickup_service_minutes": "Thời gian làm hàng tại điểm lấy (phút)",
    "delivery_service_minutes": "Thời gian làm hàng tại điểm giao (phút)",
}


def detail_rows(doc, labels):
    readable = doc.meta.get_permitted_fieldnames(user=frappe.session.user)
    return [(label, doc.get_formatted(key)) for key, label in labels.items()
            if key in readable and doc.get(key) not in (None, "")]


def desk(doctype, name=None):
    from dp_dispatch.www._directory import LABELS, url
    if doctype in LABELS:
        return url(doctype, name)
    path = "/desk/" + frappe.scrub(doctype).replace("_", "-")
    return path if name is None else path + "/" + quote(name, safe="")


def can_open_page(name):
    return frappe.get_doc("Page", name).is_permitted()


def get_context(context):
    view = frappe.form_dict.get("view") or "index"
    if frappe.session.user == "Guest":
        context.no_cache = 1
        context.login_screen = True
        context.title = "Đăng nhập"
        context.allow_signup = not cint(frappe.get_website_settings("disable_signup"))
        context.password_login = not cint(frappe.get_system_settings("disable_user_pass_login"))
        return

    if frappe.db.get_value("User", frappe.session.user, "user_type") != "System User":
        frappe.throw("Tài khoản chưa được cấp quyền sử dụng Desk.", frappe.PermissionError)
    context.no_cache = 1
    context.csrf_token = frappe.sessions.get_csrf_token()
    links = {"index": "Tổng quan"}
    for key, (label, doctype, _) in REGISTERS.items():
        if frappe.has_permission(doctype, "read"):
            links[key] = label
    for key, (label, name) in PAGES.items():
        if can_open_page(name):
            links[key] = label

    if frappe.db.exists("DocType", "Freight Tariff") and frappe.has_permission("Freight Tariff", "read"):
        links["tariffs"] = "Biểu cước vận chuyển"
    from dp_dispatch.www import _directory
    if view == "records" or frappe.has_permission("Address", "read"):
        links["records"] = "Danh mục nghiệp vụ"
    if view not in links:
        frappe.throw("Bạn chưa có quyền truy cập màn hình này.", frappe.PermissionError)
    context.update({"links": links, "view": view, "title": links[view], "user": frappe.session.user,
                    "actions": [], "cards": [], "records": [], "tabs": [], "search": "", "more_url": "", "back_url": ""})
    context.module_menu = _directory.module_menu(links, view, frappe.form_dict.get("dt") or "Address")
    if view == "records":
        _directory.load(context)
        return
    if view == "tariffs":
        context.tariffs = frappe.get_list("Freight Tariff", fields=["name","route_name","company","enabled"], order_by="enabled desc, modified desc", limit_page_length=0)
        name = frappe.form_dict.get("selected") or (context.tariffs[0].name if context.tariffs else None)
        if name:
            doc = frappe.get_doc("Freight Tariff", name)
            doc.check_permission("read")
            context.tariff = doc
            context.tariff_edit = doc.has_permission("write")
            context.tariff_fields = [(key, doc.meta.get_field(key).label) for key in TARIFF_FIELDS]
        return
    if view in ("planning","tracking","monitor","driver","accounts") or (view == "fleet" and frappe.form_dict.get("selected")):
        from dp_dispatch.www._operations import load
        load(context, view)
        return
    if view == "fleet":
        fleet_overview(context)
        return
    if view == "index":
        context.title = "Tổng quan vận hành"
        dashboard(context)
        return

    if view == "sales" and frappe.db.exists("DocType", "Freight Tariff") and frappe.has_permission("Freight Tariff", "read"):
        context.tariff_url = "?view=tariffs"
    _, dt, configured = REGISTERS[view]
    meta = frappe.get_meta(dt)
    readable = set(meta.get_permitted_fieldnames(user=frappe.session.user))
    fields = [f for f in configured if f == "docstatus" or f in readable]
    if view == "sales" and frappe.form_dict.get("quotation"):
        doc = frappe.get_doc("Quotation", frappe.form_dict.quotation)
        doc.check_permission("read")
        context.quote_name = doc.name
        context.can_submit = doc.docstatus == 0 and doc.has_permission("submit")
        context.can_accept = doc.docstatus == 1 and not doc.custom_customer_accepted and doc.has_permission("write")
        context.version = str(doc.modified)
        doc.apply_fieldlevel_read_permissions()
        context.order_url, context.order_action = quotation_order_action(doc)
        context.quote_details = detail_rows(doc, {'transaction_date':'Ngày báo giá','valid_till':'Có hiệu lực đến','selling_price_list':'Bảng giá','terms':'Điều khoản'})
        context.quote_customer = doc.party_name
        if doc.quotation_to == "Customer" and doc.party_name and frappe.has_permission("Customer", "read", doc=doc.party_name):
            context.customer_url = desk("Customer", doc.party_name)
        context.quote_total = doc.get_formatted("grand_total")
        context.freight_quote = bool(doc.get("custom_freight_calculation"))
        if context.freight_quote:
            groups = {}
            for row in doc.items:
                key = (row.item_code, row.description, row.uom, row.weight_per_unit, row.weight_uom)
                group = groups.setdefault(key, [0, Decimal(0)])
                group[0] += row.qty
                group[1] += Decimal(str(row.amount))
            context.quote_items = [
                (code, f"{qty:g}", f"{weight:g} {unit}" if weight and unit else "—",
                 format_value(total, df=frappe._dict(fieldtype="Currency"), currency=doc.currency))
                for (code, _, _, weight, unit), (qty, total) in groups.items()
            ]
        else:
            context.quote_items = [(r.item_code, r.qty, r.uom, r.get_formatted("rate", doc), r.get_formatted("amount", doc)) for r in doc.items]
        return
    if view == "sales" and frappe.form_dict.get("create"):
        frappe.has_permission(dt, "create", throw=True)
        context.create_quote = True
        context.default_company = frappe.defaults.get_user_default("Company") or ""
        return
    if view == "orders" and frappe.form_dict.get("from_quote"):
        source = frappe.form_dict.from_quote
        context.mapped_order = map_order(source)
        context.package_rows = package_rows(context.mapped_order)
        context.order_options = []
        for key, label in ORDER_OPTIONS.items():
            field = meta.get_field(key)
            if field and key in readable and not field.read_only:
                context.order_options.append((key, label, field.fieldtype, (field.options or "").splitlines(), field.reqd))
        context.contact_fields = ORDER_CONTACT_FIELDS
        context.address_book = routing_addresses()
        context.can_submit_order = frappe.has_permission(dt, "submit")
        return
    if view == "orders" and frappe.form_dict.get("order"):
        doc = frappe.get_doc(dt, frappe.form_dict.order)
        doc.check_permission("read")
        doc.apply_fieldlevel_read_permissions()
        context.can_confirm_order = doc.docstatus == 0 and doc.has_permission("submit")
        context.order_expired = order_overdue(doc, now_datetime())
        context.order = doc
        context.package_rows = package_rows(doc)
        context.order_details = detail_rows(doc, {**ORDER_OPTIONS, "fee_status":"Trạng thái cước", "delivery_status":"Trạng thái giao hàng"})
        context.order_steps = (
            ("Chi tiết kiện hàng", ()),
            ("Người gửi và người nhận", ("sender_name", "sender_phone", "pickup_address", "recipient_name", "recipient_phone", "delivery_address")),
            ("Dịch vụ vận chuyển", ("pickup_window_start","pickup_window_end","delivery_window_start","delivery_window_end","delivery_date", "instructions")),
        )
        context.order_labels = {"pickup_window_start":"Lấy hàng từ","pickup_window_end":"Lấy hàng đến","delivery_window_start":"Giao hàng từ","delivery_window_end":"Giao hàng đến","sender_name":"Người gửi", "sender_phone":"Điện thoại người gửi",
            "pickup_address":"Điểm lấy hàng", "recipient_name":"Người nhận", "recipient_phone":"Điện thoại người nhận",
            "delivery_address":"Điểm giao hàng","delivery_date":"Thời gian giao","fee_payer":"Bên trả cước","instructions":"Ghi chú"}
        context.order_readable = readable
        return
    currency = "currency" in readable and meta.has_field("currency")
    term = (frappe.form_dict.get("q") or "").strip()
    offset = max(0, cint(frappe.form_dict.get("offset")))
    filters = {}
    search_fields = ["name", *[f for f in fields if f in {"customer", "party_name", "license_plate", "driver", "vehicle"}]]
    search = [[dt, f, "like", "%" + term + "%"] for f in search_fields] if term else []
    context.stage = ""
    if view == "sales" and {"delivery_order", "custom_customer_accepted"} <= readable:
        stages = {
            "": ("Tất cả", {}),
            "pending": ("Chờ khách duyệt", {"docstatus": 1, "custom_customer_accepted": 0, "delivery_order": ["is", "not set"]}),
            "accepted": ("Khách đã đồng ý", {"docstatus": 1, "custom_customer_accepted": 1, "delivery_order": ["is", "not set"]}),
            "ordered": ("Đã tạo đơn", {"docstatus": 1, "delivery_order": ["is", "set"]}),
        }
        stage = frappe.form_dict.get("stage") or ""
        context.stage = stage if stage in stages else ""
        filters = stages[context.stage][1]
        for key, (label, conditions) in stages.items():
            count = frappe.get_list(dt, fields=[{"COUNT": "name", "as": "total"}],
                                    filters=conditions, or_filters=search)
            url = "/logistics?" + urlencode({"view": view, "stage": key, "q": term})
            context.tabs.append((label, count[0].total if count else 0, url, key == context.stage))
    extras = [f for f in ("quotation_to", "custom_customer_accepted", "delivery_order", "docstatus") if view == "sales" and (f in readable or f == "docstatus")]
    if view == "orders":
        extras.extend(f for f in (*DEADLINE_FIELDS, "delivery_status") if f in readable)
    current = now_datetime()
    context.sales_rows = []
    rows = frappe.get_list(dt, fields=["name", *fields, *extras] + (["currency"] if currency else []),
                           filters=filters, or_filters=search,
                           order_by="modified desc", start=offset, page_length=PAGE_SIZE + 1)
    context.columns = ["Mã chứng từ" if view != "fleet" else "Mã xe", *[LABELS[f] for f in fields]]
    if view == "orders":
        context.columns.append("Hạn phân chuyến")
    context.search = term
    for row in rows[:PAGE_SIZE]:
        if view == "sales":
            context.sales_rows.append(quotation_summary(row.name))
            continue
        values = []
        for field in fields:
            value = row.get(field)
            df = meta.get_field(field)
            if field == "docstatus":
                value = ("Nháp", "Đã xác nhận", "Đã hủy")[int(value)]
            elif value is not None and df:
                value = format_value(value, df=df, doc=row, currency=row.get("currency"))
            values.append(value if value is not None else "")
        url = "/logistics?" + urlencode({"view": "sales", "quotation": row.name}) if view == "sales" else desk(dt, row.name)
        if view == "fleet":
            url = "?"+urlencode({"view":view,"selected":row.name})
        if view == "orders":
            url = "/logistics?" + urlencode({"view": view, "order": row.name})
            values.append("Quá hạn" if order_overdue(row, current) else "")
        context.records.append((row.name, url, values))
    def page_url(start):
        return "/logistics?" + urlencode({"view": view, "q": term, "stage": context.stage, "offset": start})
    context.more_url = page_url(offset + PAGE_SIZE) if len(rows) > PAGE_SIZE else ""
    context.back_url = page_url(max(0, offset - PAGE_SIZE)) if offset else ""

    if view == "sales" and frappe.has_permission(dt, "create"):
        context.can_create_quote = True
    if view == "tracking" and can_open_page("fleet-map"):
        context.actions.append(("Bản đồ đội xe", "/desk/fleet-map"))
    if view == "accounts" and frappe.get_doc("Report", "Transport Reconciliation").is_permitted():
        context.actions.append(("Báo cáo đối soát", "/desk/query-report/Transport%20Reconciliation"))

@frappe.whitelist(methods=["POST"])
def create_quotation(customer, company, lines, valid_till=None, selling_price_list=None, terms=None, manual_rates=0, pickup=None, delivery=None, freight_version=None):
    """Use the ERPNext Quotation controller for defaults, pricing and validation."""
    frappe.has_permission("Quotation", "create", throw=True)
    rows = frappe.parse_json(lines)
    if not isinstance(rows, list) or not rows:
        frappe.throw("Cần ít nhất một dòng dịch vụ.")
    doc = frappe.new_doc("Quotation")
    doc.update({"quotation_to": "Customer", "party_name": customer, "company": company})
    for key, value in {"valid_till": valid_till, "selling_price_list": selling_price_list, "terms": terms}.items():
        if value and key in doc.meta.get_permitted_fieldnames(user=frappe.session.user):
            doc.set(key, value)
    estimate = None
    if pickup or delivery or freight_version:
        from dp_dispatch.freight_quote import calculate, priced_lines
        estimate = calculate(company, pickup, delivery, rows)
        if estimate['version'] != freight_version:
            frappe.throw("Dữ liệu cước đã thay đổi. Hãy tính lại trước khi lưu.")
        rows = list(priced_lines(rows, estimate['total'], estimate['packages']))
        doc.currency = 'VND'
        doc.custom_freight_calculation = frappe.as_json(estimate)
        manual_rates = 1
    manual = cint(manual_rates)
    if manual:
        doc.ignore_pricing_rule = 1
    for line in rows:
        if manual:
            for key in ('qty', 'rate', 'kg'):
                if key == 'kg' and line.get(key) in ('', None):
                    continue
                try:
                    value = Decimal(str(line.get(key)))
                    valid = value.is_finite() and (value > 0 or (estimate and key == 'rate' and value == 0))
                except InvalidOperation:
                    valid = False
                if not valid:
                    frappe.throw("Số lượng, đơn giá và khối lượng đã nhập phải lớn hơn 0.")
        row = doc.append("items", {"item_code": line["item_code"], "qty": line["qty"]})
        if line.get("rate") not in (None, ""):
            row.rate = line["rate"]
        if manual and line.get("kg") not in (None, ""):
            row.weight_per_unit = line["kg"]
            row.weight_uom = "Kg"
    doc.insert()
    if estimate and (doc.currency != 'VND' or Decimal(str(doc.total)) != estimate['total']):
        frappe.throw("Giá dòng dịch vụ trong ERPNext không khớp với cước vừa tính.")
    return doc.name


@frappe.whitelist(methods=["POST"])
def confirm_quotation(name, modified, action):
    doc = frappe.get_doc("Quotation", name)
    doc.check_permission("read")
    if str(doc.modified) != modified:
        frappe.throw("Báo giá đã thay đổi. Hãy tải lại trang.")
    if action == "submit" and doc.docstatus == 0:
        doc.submit()
    elif action == "accept" and doc.docstatus == 1 and not doc.custom_customer_accepted:
        doc.custom_customer_accepted = 1
        doc.save()
    else:
        frappe.throw("Thao tác không phù hợp với trạng thái báo giá.")
    return doc.name

ORDER_CONTACT_FIELDS = (
    ("sender_name", "Họ tên người gửi"), ("sender_phone", "Số điện thoại người gửi"),
    ("pickup_address", "Điểm lấy hàng"), ("recipient_name", "Họ tên người nhận"),
    ("recipient_phone", "Số điện thoại người nhận"), ("delivery_address", "Điểm giao hàng"),
    ("delivery_city", "Tỉnh / thành phố giao hàng"), ("delivery_country", "Quốc gia giao hàng"),
)


def quotation_order_action(quotation):
    linked = quotation.get("delivery_order")
    if linked and frappe.has_permission("Delivery Order", "read", doc=linked):
        return "?"+urlencode({"view": "orders", "order": linked}), "Xem đơn"
    if (not linked and quotation.docstatus == 1 and quotation.get("quotation_to") == "Customer"
            and quotation.get("custom_customer_accepted") and frappe.has_permission("Delivery Order", "create")):
        return "?"+urlencode({"view": "orders", "from_quote": quotation.name}), "Tạo đơn"
    return "", ""


def package_rows(order):
    freight = order.quotation and frappe.db.get_value("Quotation", order.quotation, "custom_freight_calculation")
    groups = {}
    for idx, item in enumerate(order.items):
        key = (item.item_code, item.description, item.uom, item.weight_kg) if freight else idx
        row = groups.setdefault(key, frappe._dict(item_code=item.item_code, description=item.description,
                                uom=item.uom, weight_kg=item.weight_kg, qty=0, refs=[]))
        row.qty += item.qty
        row.refs.append(item.quotation_item)
    return list(groups.values())


def map_order(source):
    frappe.has_permission("Delivery Order", "create", throw=True)
    frappe.get_doc("Quotation", source).check_permission("read")
    return make_delivery_order_from_quotation(source)


@frappe.whitelist(methods=["POST"])
def save_transport_order(source, fields, weights, action):
    if action not in ("save", "submit"):
        frappe.throw("Thao tác không hợp lệ.")
    frappe.has_permission("Delivery Order", "create", throw=True)
    frappe.get_doc("Quotation", source).check_permission("read")
    frappe.db.get_value("Quotation", source, "name", for_update=True)
    order = map_order(source)
    values = frappe.parse_json(fields)
    for key in ORDER_OPTIONS:
        if key in values and key in order.meta.get_permitted_fieldnames(user=frappe.session.user):
            order.set(key, values[key] if values[key] != "" else None)
    masses = frappe.parse_json(weights)
    if set(masses) != {row.quotation_item for row in order.items}:
        frappe.throw("Danh sách kiện đã thay đổi. Hãy tải lại báo giá.")
    for key in [*(name for name, _ in ORDER_CONTACT_FIELDS), "delivery_date", "instructions"]:
        if key in values:
            order.set(key, values[key] or None)
    from dp_dispatch.coordinates import valid_pair
    from frappe.utils import get_datetime
    for prefix, address_field, text_field in (("pickup","pickup_address_link","pickup_address"), ("delivery","shipping_address","delivery_address")):
        address_name = values.get(address_field)
        if address_field in values and not address_name:
            order.set(address_field, None)
        if address_name:
            address = frappe.get_doc("Address", address_name)
            address.check_permission("read")
            address.apply_fieldlevel_read_permissions()
            if address.disabled or not address.custom_routing_confirmed or not valid_pair(address.custom_latitude, address.custom_longitude):
                frappe.throw("Địa chỉ đã chọn cần được xác minh lại.")
            if values.get(text_field) != address_label(address):
                frappe.throw("Nội dung địa chỉ đã thay đổi. Vui lòng chọn lại.")
            order.set(address_field, address.name)
        for suffix in ("start","end"):
            key = f"{prefix}_window_{suffix}"
            if not values.get(key):
                frappe.throw("Nhập đủ hai khung giờ lấy và giao hàng.")
            order.set(key, get_datetime(values[key]))
    for row in order.items:
        row.weight_kg = masses[row.quotation_item]
    order.insert()
    if action == "submit":
        order.submit()
    return order.name

@frappe.whitelist(methods=["POST"])
def submit_transport_order(name, modified):
    doc = frappe.get_doc("Delivery Order", name, for_update=True)
    doc.check_permission("submit")
    if doc.docstatus != 0 or str(doc.modified) != modified:
        frappe.throw("Đơn đã thay đổi. Hãy tải lại trang.")
    doc.submit()
    return doc.name

def dashboard(context):
    from frappe.utils import today, get_datetime, flt
    from dp_dispatch.dp_dispatch.api.gps_redis import get_live_positions

    def records(dt, fields, filters=None, **options):
        if not frappe.has_permission(dt, "read"):
            return []
        return frappe.get_list(dt, fields=fields, filters=filters or {}, limit_page_length=0, **options)

    plans = frappe.get_list("Transport Plan", fields=["name"], order_by="modified desc", page_length=1) if "planning" in context.links else []
    vehicles, orders = [], []
    if plans:
        plan = frappe.get_doc("Transport Plan", plans[0].name)
        plan.check_permission("read")
        plan.apply_fieldlevel_read_permissions()
        vehicles = [r.vehicle for r in plan.get("vehicles") or []]
        orders = [r.delivery_order for r in plan.get("orders") or []]
    cargo = records("Delivery Order", ["docstatus","total_weight_kg","fee_paid","shipping_fee"], {"name":["in",orders]}) if orders else []
    fleet = records("Vehicle", ["name","custom_payload_capacity_kg"], {"name":["in",vehicles]}) if vehicles else []
    context.plan_label = plans[0].name if plans else "Chưa có kế hoạch"
    context.submitted = sum(r.docstatus == 1 for r in cargo)
    context.order_count = len(cargo)
    context.vehicle_count = len(fleet)
    context.capacity = sum(flt(r.custom_payload_capacity_kg) for r in fleet)
    context.weight = sum(flt(r.total_weight_kg) for r in cargo)
    context.fee = sum(flt(r.fee_paid) for r in cargo)
    context.total_fee = sum(flt(r.shipping_fee) for r in cargo)
    context.money_unit = frappe.defaults.get_global_default("currency") or ""
    quotes = records("Quotation", ["status",{"COUNT":"name","as":"n"}],group_by="status")
    context.quote_count = sum(r.n for r in quotes)
    context.quote_statuses = quotes
    context.ring_stops = []
    cumulative = 0
    for i,row in enumerate(quotes):
        start = cumulative
        cumulative += row.n * 100 / context.quote_count
        color = ("#185f52","#60bb65","#44c4b9","#4488ae","#e5af46")[i % 5]
        context.ring_stops.append(f"{color} {start}% {cumulative}%")
    context.positions = []
    if "tracking" in context.links:
        try:
            context.positions = get_live_positions()
        except frappe.PermissionError:
            pass
    context.markers = []
    for pos in context.positions:
        if pos["lng"] is None or pos["lat"] is None:
            continue
        # Projection and extent of the preview's 1200 x 660 HCM basemap.
        x = (float(pos["lng"]) - 106.665) * 14500 / 12
        y = (10.817 - float(pos["lat"])) * 14500 / 6.6
        if 0 <= x <= 100 and 0 <= y <= 100:
            context.markers.append((pos["plate"], x, y))
    current = today()
    confirmations = records("Delivery Confirmation", ["received_at","delivery_stop","delivery_trip","delivery_order"],
        {"docstatus":1,"received_at":[">=",current]})
    deadlines = {}
    names = {r.delivery_order for r in confirmations if r.delivery_order}
    if names:
        deadlines = {r.name:r.delivery_date for r in records("Delivery Order",["name","delivery_date"],{"name":["in",list(names)]})}
    trip_names = {r.delivery_trip for r in confirmations}
    stops = set()
    for trip in records("Delivery Trip", ["name"], {"name":["in",list(trip_names)]}) if trip_names else []:
        doc = frappe.get_doc("Delivery Trip",trip.name)
        doc.apply_fieldlevel_read_permissions()
        stops.update(r.name for r in doc.get("delivery_stops") or [] if r.get("custom_stop_type") == "Delivery")
    done, late = [0]*24, [0]*24
    for row in confirmations:
        moment = get_datetime(row.received_at)
        if row.delivery_stop not in stops or str(moment.date()) != current:
            continue
        done[moment.hour] += 1
        deadline = deadlines.get(row.delivery_order)
        if deadline and moment > get_datetime(deadline):
            late[moment.hour] += 1
    context.peak = max(done)
    context.chart = [[(round(45+i*390/23,1), round(190-v*160/max(1,context.peak),1)) for i,v in enumerate(series)] for series in (done,late)]

def quotation_summary(name):
    doc = frappe.get_doc("Quotation", name)
    doc.check_permission("read")
    can_record = doc.docstatus == 1 and doc.has_permission("write")
    doc.apply_fieldlevel_read_permissions()
    pending = False
    if doc.docstatus == 0:
        state, color = "Nháp", "gray"
    elif doc.docstatus == 2:
        state, color = "Đã hủy", "gray"
    elif doc.delivery_order:
        state, color = "Đã tạo đơn", "blue"
    elif doc.custom_customer_accepted:
        state, color = "Khách đã đồng ý", "green"
    else:
        state, color, pending = "Chờ khách duyệt", "amber", True
    lines = []
    freight = bool(doc.get('custom_freight_calculation'))
    groups = {}
    for line in doc.get("items") or []:
        if line.get("is_alternative"):
            continue
        if freight:
            key = (line.item_code, line.description, line.uom, line.weight_per_unit, line.weight_uom)
            if key in groups:
                group = groups[key]
                group['qty'] += line.qty
                group['amount'] += line.amount
                continue
        lines.append({"label": line.item_name or line.item_code, "code": line.item_code,
                      "qty": line.qty if freight else line.get_formatted("qty", doc),
                      "unit": "kiện" if freight and line.uom == "Nos" else line.uom,
                      "mass": f"{line.weight_per_unit:g} {line.weight_uom}" if line.weight_per_unit and line.weight_uom else "",
                      "rate": line.get_formatted("rate", doc)})
        if freight:
            groups[key] = lines[-1]
            groups[key]['amount'] = line.amount
    for group in groups.values():
        group['qty'] = f"{group['qty']:g}"
        group['line_total'] = format_value(group['amount'], df=frappe._dict(fieldtype="Currency"), currency=doc.currency)
    url, action = quotation_order_action(doc)
    return {"name": doc.name, "customer": doc.customer_name or doc.party_name,
            "contact": doc.contact_display or doc.contact_person, "state": state,
            "color": color, "total": doc.get_formatted("grand_total"), "lines": lines,
            "modified": str(doc.modified), "pending": pending and can_record,
            "url": url,"action": action,
            "detail_url": "?"+urlencode({"view":"sales","quotation":doc.name})}

def routing_addresses():
    from dp_dispatch.coordinates import valid_pair
    if not frappe.has_permission("Address","read"):
        return []
    rows = frappe.get_list("Address",filters={"disabled":0,"custom_routing_confirmed":1},
        fields=["name","address_line1","address_line2","city","country","custom_latitude","custom_longitude"],
        order_by="address_line1",limit_page_length=0)
    return [dict(name=r.name,label=address_label(r),city=r.city,country=r.country)
            for r in rows if valid_pair(r.custom_latitude,r.custom_longitude)]

def fleet_overview(context):
    context.can_add_vehicle = frappe.has_permission("Vehicle", "create") and frappe.get_cached_value("User", frappe.session.user, "user_type") == "System User"
    context.title = "Đội xe"
    vehicles = frappe.get_list("Vehicle", fields=["name","license_plate","custom_payload_capacity_kg","custom_technical_status","custom_vehicle_photo"],
                               order_by="modified desc", limit_page_length=0)
    context.maintenance_count = sum(v.custom_technical_status == "Under Maintenance" for v in vehicles)
    context.plan_name = None
    context.plan_orders = None
    context.plan_weight = None
    assigned = {}
    if "planning" in context.links:
        plans = frappe.get_list("Transport Plan", pluck="name", order_by="modified desc", page_length=1)
        context.plan_orders = 0
        if plans:
            plan = frappe.get_doc("Transport Plan",plans[0])
            plan.check_permission("read")
            plan.apply_fieldlevel_read_permissions()
            context.plan_name = plan.name
            assigned = {r.vehicle:r.driver for r in plan.get("vehicles") or []}
            order_ids = [r.delivery_order for r in plan.get("orders") or []]
            if "orders" in context.links and order_ids:
                weights = frappe.get_list("Delivery Order", filters={"name":["in",order_ids]}, pluck="total_weight_kg", limit_page_length=0)
                context.plan_orders = len(weights)
                context.plan_weight = sum(w or 0 for w in weights)
            elif "orders" not in context.links:
                context.plan_orders = None
    context.plan_plates = [v.license_plate or v.name for v in vehicles if v.name in assigned]
    trips = {}
    if vehicles and "tracking" in context.links:
        active = frappe.get_list("Delivery Trip", filters={"docstatus":1,"status":["in",["Scheduled","In Transit"]],
                                 "vehicle":["in",[v.name for v in vehicles]]},
                                 fields=["name","vehicle","driver_name","status","custom_onboard_weight_kg"],
                                 order_by="departure_time asc", limit_page_length=0)
        for trip in active:
            previous = trips.get(trip.vehicle)
            if not previous or (trip.status == "In Transit" and previous.status != "In Transit"):
                trips[trip.vehicle] = trip

    for vehicle in vehicles:
        vehicle.can_edit_photo = frappe.has_permission("Vehicle", "write", doc=vehicle.name)
        trip = trips.get(vehicle.name)
        vehicle.driver = assigned.get(vehicle.name) or ""
        vehicle.route = ""
        vehicle.percent = None
        if trip:
            vehicle.driver = trip.driver_name or vehicle.driver
            doc = frappe.get_doc("Delivery Trip",trip.name)
            doc.check_permission("read")
            doc.apply_fieldlevel_read_permissions()
            stops = [r.customer_address or r.address or r.customer for r in (doc.get("delivery_stops") or [])]
            stops = [stop for stop in stops if stop]
            vehicle.route = " → ".join([stops[0],stops[-1]]) if len(stops)>1 else next(iter(stops),"")
            if vehicle.custom_payload_capacity_kg and trip.custom_onboard_weight_kg is not None:
                vehicle.percent = round(100 * trip.custom_onboard_weight_kg / vehicle.custom_payload_capacity_kg)
        if vehicle.custom_technical_status == "Under Maintenance":
            vehicle.state,vehicle.color = "Bảo dưỡng","#ef4444"
        elif vehicle.custom_technical_status == "Out of Service":
            vehicle.state,vehicle.color = "Ngừng hoạt động","#ef4444"
        elif trip:
            vehicle.state,vehicle.color = ("Đang chạy","#16a34a") if trip.status=="In Transit" else ("Chờ xuất phát","#f59e0b")
        elif vehicle.name in assigned:
            vehicle.state,vehicle.color = "Trong kế hoạch","#16a34a"
        else:
            vehicle.state,vehicle.color = "Chưa phân chuyến","#6b7280"
    context.vehicles = vehicles
    context.fleet_states = sorted({v.state for v in vehicles})

TARIFF_FIELDS = ("cost_per_km", "cost_per_kg", "minimum_cost", "handling_per_package", "margin_percent")


@frappe.whitelist(methods=["POST"])
def update_tariff(name, modified, values):
    doc = frappe.get_doc("Freight Tariff", name, for_update=True)
    doc.check_permission("write")
    if str(doc.modified) != modified:
        frappe.throw("Biểu cước đã thay đổi. Hãy tải lại trang.")
    values = frappe.parse_json(values)
    if not isinstance(values, dict) or set(values) != set(TARIFF_FIELDS):
        frappe.throw("Cần nhập đủ năm hệ số.")
    from dp_dispatch.freight_pricing import amount
    try:
        for field in TARIFF_FIELDS:
            doc.set(field, float(amount(values[field])))
    except ValueError as exc:
        frappe.throw(str(exc))
    doc.price(1, 1, 1)
    doc.save()
    return str(doc.modified)
