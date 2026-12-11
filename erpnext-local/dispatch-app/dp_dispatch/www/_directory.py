"""Permission-scoped logistics directories and pickup/delivery address entry."""
from urllib.parse import urlencode

import frappe
from frappe.utils import cint
from dp_dispatch.coordinates import valid_pair
from dp_dispatch.module_navigation import HOME_GROUPS

LABELS = {dt: label for _, entries in HOME_GROUPS for label, dt, kind, _ in entries if kind == 'DocType'}
LABELS.update({'Address': 'Sổ địa chỉ', 'Expense Claim': 'Đề nghị thanh toán chi phí', 'User': 'Tài khoản & Role'})

ADDRESS_FIELDS = {
    'address_title': 'Tên gợi nhớ', 'address_line1': 'Số nhà, đường', 'address_line2': 'Địa chỉ bổ sung',
    'city': 'Tỉnh / thành phố', 'country': 'Quốc gia', 'custom_latitude': 'Vĩ độ',
    'custom_longitude': 'Kinh độ', 'custom_routing_confirmed': 'Đã kiểm tra tọa độ',
}


def url(dt, name=None):
    args = dict(view='records', dt=dt)
    if name:
        args['selected'] = name
    return '/logistics?' + urlencode(args)


def module_menu(links, view, selected_dt):
    screens = {'Quotation':'sales', 'Delivery Order':'orders', 'Vehicle':'fleet',
               'Transport Plan':'planning', 'Freight Tariff':'tariffs', 'Sales Invoice':'accounts',
               'fleet-map':'tracking', 'dispatch-monitor':'monitor'}
    additions = {'Customer': ('Sổ địa chỉ', 'Address'),
                 'Payment Entry': ('Đề nghị thanh toán chi phí', 'Expense Claim')}
    groups = []
    for title, entries in HOME_GROUPS:
        items = []
        for label, target, kind, icon in entries:
            if target == "Item Price":
                continue
            screen = screens.get(target)
            if screen and screen in links:
                items.append((label, '?view='+screen, view==screen))
            elif kind=='DocType' and frappe.db.exists('DocType',target) and frappe.has_permission(target,'read'):
                items.append((label, url(target), view=='records' and selected_dt==target))
            elif kind=='Report' and 'accounts' in links and frappe.get_doc('Report',target).is_permitted():
                items.append((label, '?view=accounts', False))
            if target in additions:
                caption, dt = additions[target]
                if frappe.has_permission(dt,'read'):
                    items.append((caption,url(dt),view=='records' and selected_dt==dt))
        if items:
            groups.append((title,items,any(active for _,_,active in items)))
    return groups


# Documents entered directly by staff. Other transactions start from their source document.
MANUAL_RECORDS = {'Driver', 'Employee', 'Vehicle Log', 'Vehicle Service Item', 'Fleet Maintenance Plan',
                  'Fleet Maintenance Record', 'Item', 'Item Price', 'GPS Device',
                  'Purchase Invoice', 'Journal Entry', 'Expense Claim', 'Payment Entry', 'Sales Order'}


def record_sections(meta, doc, readable):
    groups = {}
    section = "Thông tin chính"
    for field in meta.fields:
        if field.fieldtype in ("Section Break", "Tab Break"):
            if field.label:
                section = frappe._(field.label, lang="vi")
            continue
        key = field.fieldname
        if key not in readable or field.hidden or field.get("mask") or field.fieldtype in (
            "Password", "Table", "Table MultiSelect", "HTML", "Button", "Code", "Column Break"
        ) or doc.get(key) in (None, ""):
            continue
        value = doc.get_formatted(key)
        if field.fieldtype == "Check":
            value = "Có" if cint(doc.get(key)) else "Không"
        groups.setdefault(section, []).append((frappe._(field.label or key, lang="vi"), value))
    sections = list(groups.items())
    if sections and len(sections[0][1]) > 6:
        heading, fields = sections[0]
        sections[:1] = [(heading, fields[:6]), ("Chi tiết bổ sung", fields[6:])]
    return sections


def load(context):
    dt = frappe.form_dict.get('dt') or 'Address'
    if dt not in LABELS or not frappe.db.exists('DocType', dt):
        frappe.throw('Loại hồ sơ không hợp lệ.')
    frappe.has_permission(dt, 'read', throw=True)
    context.title = LABELS[dt]
    context.directory_dt = dt
    context.directory_url = url(dt)
    if dt in MANUAL_RECORDS and frappe.has_permission(dt, 'create') and frappe.get_cached_value('User', frappe.session.user, 'user_type') == 'System User':
        slug = frappe.scrub(dt).replace('_','-')
        context.new_record_url = '/desk/' + slug + '/new-' + slug
    name = frappe.form_dict.get('selected')
    meta = frappe.get_meta(dt)
    readable = set(meta.get_permitted_fieldnames(user=frappe.session.user))
    if dt == 'Customer':
        context.can_add_customer = frappe.has_permission(dt, 'create')
        if frappe.form_dict.get('new'):
            frappe.has_permission(dt, 'create', throw=True)
            context.new_customer = True
            context.groups = frappe.get_list('Customer Group', filters={'is_group': 0}, pluck='name', limit_page_length=0)
            context.territories = frappe.get_list('Territory', filters={'is_group': 0}, pluck='name', limit_page_length=0)
            return
    if dt == 'Address':
        context.can_add_address = frappe.has_permission(dt, 'create')
    if name or (dt == 'Address' and frappe.form_dict.get('new')):
        if name:
            doc = frappe.get_doc(dt, name)
            doc.check_permission('read')
            doc.apply_fieldlevel_read_permissions()
        else:
            frappe.has_permission(dt, 'create', throw=True)
            doc = frappe.new_doc(dt)
            doc.country = doc.country or 'Vietnam'
        context.directory_name = name
        if dt == 'Address':
            context.address_form = True
            context.address_fields = [(k,v,doc.get(k)) for k,v in ADDRESS_FIELDS.items() if k in readable]
            context.can_save_address = not name or doc.has_permission('write')
            context.address_modified = str(doc.modified or '')
        elif dt == 'Customer':
            context.customer_title = doc.get('customer_name') or name
            labels = {'customer_type':'Loại khách hàng','customer_group':'Nhóm khách hàng','territory':'Khu vực',
                'tax_id':'Mã số thuế','mobile_no':'Điện thoại','email_id':'Email','customer_primary_address':'Địa chỉ chính',
                'is_internal_customer':'Khách hàng nội bộ','represents_company':'Công ty đại diện',
                'disabled':'Ngừng sử dụng','is_frozen':'Đóng băng tài khoản','on_hold':'Tạm khóa giao dịch',
                'allow_sales_invoice_creation_without_sales_order':'Cho lập hóa đơn khi chưa có đơn dịch vụ',
                'allow_sales_invoice_creation_without_delivery_note':'Cho lập hóa đơn khi chưa có phiếu giao hàng',
                'default_commission_rate':'Tỷ lệ hoa hồng','language':'Ngôn ngữ in','restrict_to_domain':'Giới hạn lĩnh vực',
                'represents_company':'Công ty đại diện','is_group':'Là nhóm','restrict_to_companies':'Giới hạn theo công ty'}
            context.customer_main, context.customer_options = [], []
            for field in meta.fields:
                key = field.fieldname
                if key not in readable or field.hidden or field.get('mask') or key == 'customer_name' or field.fieldtype in ('Password','Table','Table MultiSelect','HTML','Button','Code'):
                    continue
                value = doc.get(key)
                if value in (None, ''):
                    continue
                text = ('Có' if value else 'Không') if field.fieldtype == 'Check' else doc.get_formatted(key)
                if key == 'customer_type':
                    text = {'Company':'Doanh nghiệp','Individual':'Cá nhân','Partnership':'Hợp danh'}.get(value,value)
                target = context.customer_main if key in ('customer_type','customer_group','territory','tax_id','mobile_no','email_id','customer_primary_address') else context.customer_options
                target.append((labels.get(key,frappe._(field.label or key)),text))
        else:
            context.record_groups = record_sections(meta, doc, readable)
            context.record_title = doc.get(meta.title_field) if meta.title_field in readable else name
        return
    keys = [k for k in (('address_title','address_line1','city') if dt=='Address' else (meta.title_field,)) if k and k in readable and k!='name']
    search = (frappe.form_dict.get('q') or '').strip()[:120]
    start = max(0,cint(frappe.form_dict.get('offset')))
    rows = frappe.get_list(dt,fields=['name',*keys],or_filters=[[dt,k,'like','%'+search+'%'] for k in ['name',*keys]] if search else None,
                           order_by='modified desc, name',limit_start=start, limit_page_length=31)
    context.directory_rows = [(r.name,' · '.join(str(r[k]) for k in keys if r[k]),url(dt,r.name)) for r in rows[:30]]
    context.search = search
    def paging(offset):
        return url(dt)+'&'+urlencode(dict(offset=offset,q=search))
    context.more_url = paging(start+30) if len(rows)>30 else ''
    context.back_url = paging(max(0,start-30)) if start else ''


@frappe.whitelist(methods=['POST'])
def save_address(values, name=None, modified=None):
    values = frappe.parse_json(values)
    if not isinstance(values, dict) or set(values)-set(ADDRESS_FIELDS):
        frappe.throw('Trường địa chỉ không hợp lệ.')
    doc = frappe.get_doc('Address',name,for_update=True) if name else frappe.new_doc('Address')
    doc.check_permission('write' if name else 'create')
    if name and str(doc.modified)!=modified:
        frappe.throw('Địa chỉ đã thay đổi. Hãy tải lại trang.')
    allowed = set(doc.meta.get_permitted_fieldnames(user=frappe.session.user, permission_type='write'))
    if set(values)-allowed:
        frappe.throw('Không có quyền sửa trường này.',frappe.PermissionError)
    if not name:
        doc.address_type = 'Shipping'
    if cint(values.get('custom_routing_confirmed')) and not valid_pair(values.get('custom_latitude'),values.get('custom_longitude')):
        frappe.throw('Cần tọa độ hợp lệ để xác nhận dùng cho tính cước.')
    doc.update(values)
    doc.save()
    return url('Address',doc.name)


@frappe.whitelist(methods=['POST'])
def create_customer(customer_name, customer_type, customer_group=None, territory=None):
    frappe.has_permission('Customer', 'create', throw=True)
    if not customer_name.strip() or customer_type not in ('Company','Individual','Partnership'):
        frappe.throw('Kiểm tra tên và loại khách hàng.')
    doc = frappe.new_doc('Customer')
    doc.update(dict(customer_name=customer_name.strip(), customer_type=customer_type))
    for key, value in [('customer_group',customer_group),('territory',territory)]:
        if value:
            doc.set(key,value)
    doc.insert()
    return url('Customer',doc.name)
