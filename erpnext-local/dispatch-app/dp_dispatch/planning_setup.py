import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

def install():
    def field(n,l,t,**kw):return dict(fieldname=n,label=l,fieldtype=t,**kw)
    create_custom_fields({
      'Delivery Trip':[
        field('custom_transport_plan','Kế hoạch được duyệt','Link',options='Transport Plan',read_only=1,no_copy=1),
        field('custom_plan_version','Phiên bản kế hoạch','Int',read_only=1,no_copy=1),
        field('custom_planned_route','Tuyến OSRM được duyệt','Code',options='JSON',read_only=1,no_copy=1)],
      'Company':[field('custom_dispatch_depot','Bãi xe chung','Link',options='Address')],
      'Transport Plan Vehicle':[
        field('custom_return_address','Bãi về','Link',options='Address'),
        field('custom_end_lat','Vĩ độ bãi về','Float',precision='8'),
        field('custom_end_lng','Kinh độ bãi về','Float',precision='8')],
      'Vehicle':[field('custom_routing_vehicle_type','Loại xe phục vụ điều phối','Data')],
      'Delivery Order':[field('custom_required_vehicle_type','Loại xe yêu cầu','Data')],
      'Address':[field('custom_depot_company','Bãi xe của công ty','Link',options='Company'),field('custom_routing_confirmed','Đã kiểm tra tọa độ dùng lập tuyến','Check',default=0)],
    },update=True)
    legacy = frappe.db.get_value('Custom Field', {'dt':'Vehicle','fieldname':'custom_home_depot'}, 'name')
    if legacy:
        frappe.db.set_value('Custom Field', legacy, 'hidden', 1)
        frappe.clear_cache(doctype='Vehicle')
