"""Permission-aware context for the operational screens of the logistics portal."""
import json
from datetime import timedelta
from itertools import combinations

import frappe
from frappe.utils import now_datetime

from dp_dispatch import completion, tracking
from dp_dispatch.dp_dispatch.api.gps import get_driver_schedule, get_gps_history
from dp_dispatch.dp_tracking_and_pod import incidents, monitor


def planning_conflict(snapshot, proposal):
    vehicles = snapshot.get("vehicles", [])
    orders = snapshot.get("orders", [])
    for order in orders:
        compatible = [v for v in vehicles if not order.get("vehicle_type") or v.get("vehicle_type") == order["vehicle_type"]]
        if compatible and all(v["capacity"] < order["weight"] for v in compatible):
            return f"Đơn {order['name']} nặng {order['weight']/1000:g} kg, vượt tải trọng của từng xe phù hợp. Hãy chọn xe có tải trọng lớn hơn."

    seconds = proposal.get("seconds")
    if len(vehicles) != 1 or not seconds:
        return
    # Shortest paths give lower bounds even when an intermediate stop is faster.
    travel = [row[:] for row in seconds]
    for k in range(len(travel)):
        for i, row in enumerate(travel):
            for j in range(len(row)):
                row[j] = min(row[j], row[k] + travel[k][j])

    def pickup_delay(first, second):
        a, b = orders[first]["pickup"], orders[second]["pickup"]
        i, j = 1 + 2 * first, 1 + 2 * second
        arrival = max(travel[0][i], a["window"][0])
        return max(arrival - a["window"][1], arrival + a["service"] + travel[i][j] - b["window"][1])

    for first, second in combinations(range(len(orders)), 2):
        delay = min(pickup_delay(first, second), pickup_delay(second, first))
        if delay > 0:
            return (f"Xe {vehicles[0]['name']} không kịp lấy cả hai đơn {orders[first]['name']} và "
                    f"{orders[second]['name']}. Kể cả khi đổi thứ tự, ít nhất một điểm lấy vẫn trễ "
                    f"từ {delay // 60} phút {delay % 60} giây. Hãy cho xe xuất phát sớm hơn, điều chỉnh giờ lấy hoặc bổ sung xe.")


def read_doc(dt, name):
    doc = frappe.get_doc(dt, name)
    doc.check_permission("read")
    doc.apply_fieldlevel_read_permissions()
    return doc


def recent(dt):
    return frappe.get_list(dt, pluck="name", order_by="modified desc", limit_page_length=0)


def vehicle_detail_groups(doc):
    summary_fields = {"license_plate", "make", "model", "company", "custom_payload_capacity_kg",
                      "custom_technical_status", "custom_vehicle_photo"}
    permitted = set(doc.meta.get_permitted_fieldnames(user=frappe.session.user))
    groups = []
    fields = []
    title = "Thông tin vận hành"
    for field in doc.meta.fields:
        if field.fieldtype in ("Section Break", "Tab Break"):
            if fields:
                groups.append((title, fields))
            title = frappe._(field.label) if field.label else "Thông tin khác"
            fields = []
            continue
        if field.hidden or field.fieldtype == "Password" or field.fieldname not in permitted - summary_fields:
            continue
        value = doc.get(field.fieldname)
        if value is None or value == "":
            continue
        fields.append((frappe._(field.label or field.fieldname), doc.get_formatted(field.fieldname)))
    if fields:
        groups.append((title, fields))
    return groups


def vehicle_registers(vehicle):
    from dp_dispatch.www.logistics import desk

    registers = (
        ("Lịch bảo dưỡng", "Fleet Maintenance Plan", "vehicle", "next_service_date", "asc", "service_item"),
        ("Lịch sử bảo dưỡng", "Fleet Maintenance Record", "vehicle", "work_date", "desc", "service_item"),
        ("Nhật ký xe", "Vehicle Log", "license_plate", "date", "desc", "odometer"),
    )
    for title, doctype, link, date_field, direction, detail in registers:
        if not frappe.has_permission(doctype, "read"):
            continue
        readable = set(frappe.get_meta(doctype).get_permitted_fieldnames(user=frappe.session.user))
        if link not in readable:
            continue
        fields = ["name", *(key for key in (date_field, detail) if key in readable)]
        order = f"{date_field} {direction}, name asc" if date_field in readable else "name asc"
        rows = frappe.get_list(doctype, filters={link: vehicle}, fields=fields,
                               order_by=order, limit_page_length=0)
        entries = [(row.name, desk(doctype, row.name), row.get(date_field), row.get(detail)) for row in rows]
        yield title, entries


DEADLINE_FIELDS = ("pickup_window_end", "delivery_window_end", "delivery_date")


def order_overdue(order, current):
    from frappe.utils import get_datetime
    deadlines = (order.get("pickup_window_end"), order.get("delivery_window_end") or order.get("delivery_date"))
    return (order.docstatus == 1 and order.delivery_status == "Pending Assignment"
            and any(value and get_datetime(value) < current for value in deadlines))


def available_orders():
    from frappe.utils import now_datetime
    current = now_datetime()
    rows = frappe.get_list("Delivery Order", filters={"docstatus": 1, "delivery_status": "Pending Assignment"},
                           fields=["name", "docstatus", "delivery_status", *DEADLINE_FIELDS], limit_page_length=0)
    return [row.name for row in rows if not order_overdue(row, current)]


def fleet_for_period(company, start, end):
    from frappe.utils import get_datetime
    trips = frappe.get_list("Delivery Trip", filters={"docstatus": 1, "status": ["in", ["Scheduled", "In Transit"]],
        "departure_time": ["<", end]}, fields=["vehicle", "driver", "custom_expected_end_time"], limit_page_length=0)
    busy = [t for t in trips if not t.custom_expected_end_time or get_datetime(t.custom_expected_end_time) > start]
    vehicles = frappe.get_list("Vehicle", filters={"company": company, "custom_technical_status": "Available",
        "custom_payload_capacity_kg": [">", 0]}, fields=["name", "employee","custom_routing_vehicle_type","custom_payload_capacity_kg"], order_by="custom_payload_capacity_kg desc, name", limit_page_length=0)
    drivers = frappe.get_list("Driver", filters={"status": "Active"}, fields=["name", "employee", "expiry_date"],
                              order_by="name", limit_page_length=0)
    free = [d for d in drivers if d.name not in {t.driver for t in busy} and
            (not d.expiry_date or d.expiry_date >= end.date())]
    driver_names = [d.name for d in free]
    pairs = []
    for v in vehicles:
        if v.name not in {t.vehicle for t in busy}:
            driver = next((d for d in free if v.employee and d.employee == v.employee), None)
            if driver:
                free.remove(driver)
            pairs.append(dict(vehicle=v.name, vehicle_type=v.custom_routing_vehicle_type, capacity=v.custom_payload_capacity_kg, driver=driver.name if driver else None))
    return pairs, driver_names


def batch_window(rows):
    from frappe.utils import get_datetime
    start = max(now_datetime() + timedelta(minutes=1), min(get_datetime(r.pickup_window_start) for r in rows))
    end = max(get_datetime(r.delivery_window_end) for r in rows)
    return start, end


def delivery_batch(context, query):
    from frappe.utils import getdate
    today = now_datetime().date()
    company = query.get("company") or next(iter(context.companies), "")
    first = getdate(query.get("first") or today)
    last = getdate(query.get("last") or first)
    if last < first:
        frappe.throw("Ngày cuối phải từ ngày đầu trở đi.")
    context.batch_company, context.first, context.last = company, first, last
    quotes = frappe.get_list("Quotation", filters={"company": company}, pluck="name", limit_page_length=0)
    rows = frappe.get_list("Delivery Order", filters={"docstatus": 1, "delivery_status": "Pending Assignment",
        "quotation": ["in", quotes], "delivery_window_end": ["between", [str(first), str(last) + " 23:59:59"]],
        "pickup_window_start": ["is", "set"], "pickup_window_end": [">=", now_datetime()],
        "delivery_window_start": ["is", "set"]}, fields=["name","pickup_address","delivery_address","total_weight_kg","custom_required_vehicle_type",
        "pickup_window_start","delivery_window_end"], order_by="delivery_window_end", limit_page_length=0) if quotes else []
    context.batch_orders = [r for r in rows if r.delivery_window_end > now_datetime()]
    context.batch_pairs = []
    if context.batch_orders:
        start, end = batch_window(context.batch_orders)
        context.batch_pairs, context.drivers = fleet_for_period(company, start, end)
        context.vehicles = [v["vehicle"] for v in context.batch_pairs]


def load(context, view):
    from dp_dispatch.www.logistics import detail_rows, desk
    query = frappe.form_dict
    selected = query.get("selected")
    context.ops = view
    context.dispatcher = completion.is_dispatcher()
    context.can_review = frappe.session.user == "Administrator" or "System Manager" in frappe.get_roles()
    from dp_dispatch.permissions import is_driver
    context.driver_role = is_driver()
    if view == "monitor":
        context.board = monitor.get_dispatch_board()
        context.incidents = incidents.list_incidents()
        name = query.get("incident") or (context.incidents[0].name if context.incidents else None)
        context.incident = incidents.get_incident(name) if name else None
    elif view == "planning":
        context.choices = recent("Transport Plan")
        name = selected or next(iter(context.choices), None)
        context.plan = read_doc("Transport Plan",name) if name else None
        proposal = json.loads(context.plan.proposal or "{}") if name else {}
        context.routes = proposal.get("routes", [])
        if name and context.plan.status in ("Failed", "Infeasible"):
            context.failure_reason = context.plan.error_message or "Hệ thống chưa ghi nhận được nguyên nhân cụ thể."
            if context.plan.status == "Infeasible":
                snapshot = json.loads(context.plan.snapshot or "{}")
                context.failure_reason = planning_conflict(snapshot, proposal) or context.failure_reason
        context.capacities = {v["name"]:v["capacity"]/1000 for v in json.loads(context.plan.snapshot or "{}").get("vehicles",[])} if name else {}
        context.trips = json.loads(context.plan.published_trips or "[]") if name else []
        context.can_new = frappe.has_permission("Transport Plan","create") and context.dispatcher
        context.can_edit = bool(context.plan and context.plan.status=="Draft" and context.plan.has_permission("write") and context.dispatcher)
        if (query.get("new") and context.can_new) or (query.get("edit") and context.can_edit):
            context.editing = bool(query.get("edit") and context.can_edit)
            context.new_plan = True
            context.companies = recent("Company")
            context.orders = available_orders()
            context.vehicles = recent("Vehicle")
            context.drivers = recent("Driver")
            from dp_dispatch.www.logistics import routing_addresses
            context.address_book = routing_addresses()
            if not context.editing:
                delivery_batch(context, query)
            company = context.plan.company if context.editing else context.batch_company
            context.shared_depot = frappe.db.get_value("Company", company, "custom_dispatch_depot")
    elif view in ("tracking","driver"):
        if view == "tracking":
            rows = tracking.list_trips()
            name = selected or (rows[0].name if rows else None)
            data = tracking.get_trip_tracking(name) if name else {}
        else:
            data = get_driver_schedule(selected)
            rows = data["trips"]
        context.choices = [r.name for r in rows]
        context.trip = data.get("trip")
        context.stops = data.get("stops", [])
        context.route_update = data.get("route_update") or {}
        context.position = data.get("position")
        if context.trip:
            trip_doc = read_doc("Delivery Trip", context.trip["name"])
            if trip_doc.driver and frappe.has_permission("Driver", "read", doc=trip_doc.driver):
                context.driver_url = desk("Driver", trip_doc.driver)
            context.trip_details = detail_rows(trip_doc, {"departure_time":"Giờ xuất phát", "custom_expected_end_time":"Kết thúc dự kiến", "custom_planned_load_kg":"Tải kế hoạch (kg)", "custom_start_odometer":"Công-tơ-mét đầu chuyến (km)", "custom_end_odometer":"Công-tơ-mét cuối chuyến (km)"})
        if context.trip and context.trip["name"] not in context.choices:
            context.choices.insert(0,context.trip["name"])
        if context.trip and view == "tracking":
            points = get_gps_history(delivery_trip=context.trip["name"], limit=3000)
            def point(row):
                return {key:str(row[key]) for key in ("recorded_at","latitude","longitude")}
            context.trace = [point(row) for row in points]
            context.position = point(context.position) if context.position else None
        if query.get("confirmation"):
            doc = read_doc("Delivery Confirmation",query.confirmation)
            if not context.trip or doc.delivery_trip != context.trip["name"]:
                frappe.throw("Phiếu không thuộc chuyến đã chọn.")
            context.receipt = doc
            context.receipt_details = detail_rows(doc, {"notes":"Ghi chú", "window_exception":"Ngoại lệ khung giờ", "shipping_fee_due":"Cước phải thu", "fee_collection_method":"Hình thức thu", "fee_collected_at":"Thời điểm thu", "fee_collected_by":"Người thu"})
        if view == "driver" and context.trip and query.get("stop"):
            from dp_dispatch.delivery_confirmation import get_stop_details
            context.stop_data = get_stop_details(context.trip["name"],query.stop)
            context.stop_name = query.stop
            context.local_now = now_datetime().isoformat(timespec="milliseconds")
    elif view == "accounts":
        registers = (("Payment Entry", "Phiếu thu / chi"), ("Journal Entry", "Bút toán kế toán"),
                     ("Expense Claim", "Đề nghị thanh toán chi phí"))
        context.account_registers = [(label, desk(dt)) for dt, label in registers if frappe.has_permission(dt, "read")]
        from dp_dispatch.dp_dispatch.report.transport_reconciliation.transport_reconciliation import execute
        context.report_allowed = frappe.get_doc("Report","Transport Reconciliation").is_permitted()
        context.companies = recent("Company") if context.report_allowed else []
        company = query.get("company") or frappe.defaults.get_user_default("Company") or next(iter(context.companies),None)
        if company and context.report_allowed:
            if company not in context.companies:
                frappe.throw("Không có quyền xem công ty.",frappe.PermissionError)
            context.company = company
            context.columns,context.ledger,_ = execute({"company":company,"from_date":query.get("from_date"),"to_date":query.get("to_date")})
            context.date_from, context.date_to = query.get("from_date") or "",query.get("to_date") or ""
        context.invoices = frappe.get_list("Sales Invoice", fields=["name","customer","grand_total","currency"], filters={"company":company} if company else {}, order_by="modified desc",limit_page_length=0)
        if selected:
            context.invoice = read_doc("Sales Invoice", selected)
            context.invoice_details = detail_rows(context.invoice, {"posting_date":"Ngày ghi sổ", "due_date":"Hạn thanh toán", "custom_delivery_order":"Đơn vận chuyển", "custom_delivery_trip":"Chuyến xe", "net_total":"Trước thuế", "total_taxes_and_charges":"Thuế và phụ phí", "grand_total":"Tổng sau thuế"})
    elif view == "fleet":
        context.vehicle = read_doc("Vehicle",selected)
        context.vehicle_groups = vehicle_detail_groups(context.vehicle)
        context.vehicle_registers = list(vehicle_registers(selected))
        from urllib.parse import quote
        context.vehicle_desk_url = "/desk/vehicle/" + quote(selected, safe="")
        context.can_edit_vehicle = frappe.has_permission("Vehicle", "write", doc=selected)


@frappe.whitelist(methods=["POST"])
def save_receipt(trip,stop,fields,quantities,mode,name=None,modified=None):
    from dp_dispatch.delivery_confirmation import get_stop_details
    if mode not in ("save","submit"):
        frappe.throw("Thao tác không hợp lệ.")
    completion.lock_trip(trip)
    source = get_stop_details(trip,stop)
    if name:
        doc = frappe.get_doc("Delivery Confirmation",name,for_update=True)
        doc.check_permission("write")
        if doc.docstatus or str(doc.modified)!=modified or (doc.delivery_trip,doc.delivery_stop)!=(trip,stop):
            frappe.throw("Phiếu đã thay đổi. Hãy tải lại trang.")
    else:
        frappe.has_permission("Delivery Confirmation","create",throw=True)
        if frappe.db.exists("Delivery Confirmation",{"delivery_trip":trip,"delivery_stop":stop,"docstatus":["<",2]}):
            frappe.throw("Điểm này đã có phiếu. Hãy tải lại chuyến.")
        doc=frappe.new_doc("Delivery Confirmation")
    doc.update({"delivery_trip":trip,"delivery_stop":stop,"delivery_note":source.get("delivery_note"),
                "delivery_order":source.get("delivery_order"),"operation":source.get("operation") or "Delivery"})
    values=frappe.parse_json(fields)
    proof=None
    proof_url=values.get("proof_file")
    if proof_url and proof_url != doc.get("proof_file"):
        proof_name=frappe.db.get_value("File",{"file_url":proof_url,"owner":frappe.session.user,"is_private":1},"name")
        if not proof_name:
            frappe.throw("Hãy tải chứng từ riêng tư bằng tài khoản đang đăng nhập.")
        proof=frappe.get_doc("File",proof_name)
        proof.check_permission("write")
        if proof.attached_to_name and (proof.attached_to_doctype,proof.attached_to_name)!=("Delivery Confirmation",doc.name):
            frappe.throw("Chứng từ đã liên kết với hồ sơ khác.")
    for field in ("recipient","received_at","notes","proof_file","shipping_fee_collected","fee_collection_method"):
        if field in values:
            doc.set(field,values[field] or None)
    qty=frappe.parse_json(quantities)
    doc.set("items",[])
    for row in source["items"]:
        key=row.get("delivery_order_item_ref") or row.get("delivery_note_item_ref")
        counts=qty.get(key,{})
        doc.append("items",{**row,**{f:counts.get(f,0) for f in ("picked_up_qty","delivered_qty","returned_qty","returned_to_sender_qty","pending_qty")}})
    doc.save()
    if proof:
        proof.attached_to_doctype="Delivery Confirmation"
        proof.attached_to_name=doc.name
        proof.attached_to_field="proof_file"
        proof.save()
    if mode=="submit":
        doc.submit()
    return doc.name

@frappe.whitelist(methods=["POST"])
def propose_batch(company, first=None, last=None):
    from dp_dispatch.planning import authorize
    authorize()
    read_doc("Company", company)
    batch = frappe._dict(companies=[company])
    delivery_batch(batch, dict(company=company, first=first, last=last))
    orders = batch.batch_orders[:10]
    if not orders:
        frappe.throw("Không có đơn còn hạn chờ xếp chuyến.")
    start, end = batch_window(orders)
    candidates, drivers = fleet_for_period(company, start, end)
    # Give constrained orders first choice of a compatible vehicle.
    chosen = []
    for order in sorted(orders, key=lambda r: (not r.custom_required_vehicle_type, -r.total_weight_kg)):
        def fits(v):
            return v["capacity"] >= order.total_weight_kg and (not order.custom_required_vehicle_type or
                    v["vehicle_type"] == order.custom_required_vehicle_type)
        if not any(fits(v) for v in chosen):
            match = next((v for v in candidates if fits(v)), None)
            if match:
                chosen.append(match)
    fleet = (chosen + [v for v in candidates if v not in chosen])[:min(5, len(drivers))]
    if not fleet:
        frappe.throw("Chưa có đủ xe và tài xế rảnh trong khung giờ của đợt giao.")
    spare = iter(d for d in drivers if d not in {v["driver"] for v in fleet})
    vehicles = [dict(vehicle=v["vehicle"], driver=v["driver"] or next(spare)) for v in fleet]
    return save_plan(dict(company=company, batch=True, optimize=True, vehicles=vehicles,
                          orders=[dict(delivery_order=o.name) for o in orders]))


@frappe.whitelist(methods=["POST"])
def save_plan(data):
    from dp_dispatch.planning import authorize
    from dp_dispatch.coordinates import valid_pair
    authorize()
    values = frappe.parse_json(data)
    if values.get("name"):
        plan=frappe.get_doc("Transport Plan",values["name"],for_update=True)
        plan.check_permission("write")
        if plan.status!="Draft" or str(plan.modified)!=values.get("modified"):
            frappe.throw("Kế hoạch đã thay đổi. Vui lòng tải lại.")
    else:
        plan=frappe.new_doc("Transport Plan")
    eligible = set(available_orders())
    if any(row["delivery_order"] not in eligible for row in values["orders"]):
        frappe.throw("Có đơn đã quá hạn hoặc không còn chờ phân chuyến. Vui lòng tải lại danh sách.")
    if not values.get("name") and values.get("batch"):
        selected = [read_doc("Delivery Order", row["delivery_order"]) for row in values["orders"]]
        if not selected:
            frappe.throw("Chọn ít nhất một đơn cần giao.")
        values["departure"], values["end_time"] = batch_window(selected)
        values["title"] = "Đợt giao " + str(values["end_time"].date())
        if values["end_time"] - values["departure"] > timedelta(hours=48):
            frappe.throw("Các đơn đã chọn cần hơn 48 giờ. Hãy chia thành các đợt ngắn hơn.")
    depot = frappe.db.get_value("Company", values["company"], "custom_dispatch_depot")
    if not depot:
        frappe.throw("Hãy cấu hình Bãi xe chung trong hồ sơ công ty.")
    address = read_doc("Address", depot)
    if address.disabled or not address.custom_routing_confirmed or not valid_pair(address.custom_latitude, address.custom_longitude):
        frappe.throw("Bãi xe chung cần có tọa độ đã xác minh.")
    plan.set("vehicles", [])
    for field in ("title", "company", "departure", "end_time", "orders"):
        plan.set(field, values[field])
    for vehicle in values["vehicles"]:
        plan.append("vehicles", dict(vehicle=vehicle["vehicle"], driver=vehicle["driver"],
            origin_lat=address.custom_latitude, origin_lng=address.custom_longitude, origin_confirmed=1))
    plan.save()
    if values.get("optimize"):
        from dp_dispatch.planning import request_plan
        request_plan(plan.name)
    return plan.name


@frappe.whitelist(methods=["POST"])
def save_vehicle_photo(vehicle):
    from io import BytesIO
    from PIL import Image
    from frappe.utils.file_manager import get_max_file_size, save_file

    doc = frappe.get_doc("Vehicle", vehicle, for_update=True)
    doc.check_permission("write")
    upload = frappe.request.files.get("photo")
    if not upload:
        frappe.throw("Vui lòng chọn ảnh xe.")
    limit = get_max_file_size()
    content = upload.stream.read(limit + 1)
    if len(content) > limit:
        frappe.throw("Ảnh vượt quá dung lượng cho phép.")
    try:
        with Image.open(BytesIO(content)) as image:
            extension = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}.get(image.format)
            image.verify()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        extension = None
    if not extension:
        frappe.throw("Vui lòng chọn ảnh JPG, PNG hoặc WebP hợp lệ.")
    photo = save_file(f"vehicle.{extension}", content, "Vehicle", doc.name,
                      is_private=1, df="custom_vehicle_photo")
    doc.custom_vehicle_photo = photo.file_url
    doc.save()
    return photo.file_url
