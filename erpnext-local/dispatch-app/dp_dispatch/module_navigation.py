"""Business workspaces; standard DocTypes keep their upstream module ownership."""
import json

import frappe


AREAS = (
    ('DP Sales', 'Khách hàng và báo giá', 'Selling', (
        ('Khách hàng', 'Customer'), ('Báo giá', 'Quotation'),
        ('Dịch vụ', 'Item'), ('Bảng giá', 'Item Price'),
        ('Bảng giá cước vận chuyển', 'Freight Tariff'),
    )),
    ('DP Transport Orders', 'Đơn vận chuyển', 'DP Transport Orders', (
        ('Đơn vận chuyển', 'Delivery Order'),
    )),
    ('DP Fleet Operations', 'Xe, tài xế và vận hành', 'DP Fleet Operations', (
        ('Xe', 'Vehicle'), ('Tài xế', 'Driver'), ('Nhân viên', 'Employee'),
        ('Nhật ký xe', 'Vehicle Log'), ('Hạng mục bảo dưỡng', 'Vehicle Service Item'),
        ('Kế hoạch bảo dưỡng', 'Fleet Maintenance Plan'),
        ('Ghi nhận bảo dưỡng', 'Fleet Maintenance Record'),
    )),
    ('DP Transport Planning', 'Điều phối và quản lý chuyến', 'DP Transport Planning', (
        ('Kế hoạch vận chuyển', 'Transport Plan'), ('Chuyến vận chuyển', 'Delivery Trip'),
    )),
    ('DP Tracking and POD', 'Theo dõi và giao nhận', 'DP Tracking and POD', (
        ('Xác nhận giao hàng', 'Delivery Confirmation'),
        ('Lịch sử GPS', 'GPS Log'), ('Thiết bị GPS', 'GPS Device'),
    )),
    ('DP Accounts', 'Hóa đơn, công nợ và báo cáo', 'Accounts', (
        ('Hóa đơn bán hàng', 'Sales Invoice'), ('Thanh toán', 'Payment Entry'),
        ('Hóa đơn mua hàng', 'Purchase Invoice'), ('Bút toán chi phí', 'Journal Entry'),
    )),
)


HOME_GROUPS = (
    ('Khách hàng và báo giá', (
        ('Khách hàng', 'Customer', 'DocType', 'user-round'),
        ('Báo giá', 'Quotation', 'DocType', 'file-text'),
        ('Dịch vụ vận chuyển', 'Item', 'DocType', 'package'),
        ('Bảng giá dịch vụ', 'Item Price', 'DocType', 'tag'),
        ('Bảng giá cước vận chuyển', 'Freight Tariff', 'DocType', 'tag'),
    )),
    ('Đơn vận chuyển', (
        ('Đơn vận chuyển', 'Delivery Order', 'DocType', 'truck'),
    )),
    ('Xe, tài xế và vận hành', (
        ('Xe', 'Vehicle', 'DocType', 'truck'),
        ('Tài xế', 'Driver', 'DocType', 'user-round'),
        ('Nhân viên', 'Employee', 'DocType', 'users-round'),
        ('Nhật ký xe', 'Vehicle Log', 'DocType', 'clipboard-list'),
        ('Hạng mục bảo dưỡng xe', 'Vehicle Service Item', 'DocType', 'wrench'),
        ('Kế hoạch bảo dưỡng', 'Fleet Maintenance Plan', 'DocType', 'calendar-check'),
        ('Ghi nhận bảo dưỡng', 'Fleet Maintenance Record', 'DocType', 'clipboard-check'),
    )),
    ('Điều phối và quản lý chuyến', (
        ('Kế hoạch vận chuyển', 'Transport Plan', 'DocType', 'calendar-check'),
        ('Chuyến vận chuyển', 'Delivery Trip', 'DocType', 'route'),
        ('Giám sát điều phối', 'dispatch-monitor', 'Page', 'monitor'),
        ('Lịch sử xử lý cảnh báo', 'GPS Incident', 'DocType', 'triangle-alert'),
    )),
    ('Theo dõi và giao nhận', (
        ('Xác nhận giao hàng', 'Delivery Confirmation', 'DocType', 'circle-check'),
        ('Lịch sử GPS', 'GPS Log', 'DocType', 'history'),
        ('Thiết bị GPS', 'GPS Device', 'DocType', 'map-pin'),
        ('Bản đồ theo chuyến', 'fleet-map', 'Page', 'map'),
        ('Lịch trình tài xế', 'driver-gps', 'Page', 'map-pin'),
    )),
    ('Hóa đơn, công nợ và báo cáo', (
        ('Hóa đơn bán hàng', 'Sales Invoice', 'DocType', 'file-text'),
        ('Thanh toán', 'Payment Entry', 'DocType', 'credit-card'),
        ('Hóa đơn mua hàng', 'Purchase Invoice', 'DocType', 'file-text'),
        ('Bút toán chi phí', 'Journal Entry', 'DocType', 'book-open'),
        ('Đối soát vận tải', 'Transport Reconciliation', 'Report', 'clipboard-check'),
    )),
    ('Quản trị hệ thống', (
        ('Tài khoản & Role', 'User', 'DocType', 'user-round'),
    )),
)


def _workspace(name, title, module, groups, sequence):
    doc = (frappe.get_doc('Workspace', name)
           if frappe.db.exists('Workspace', name) else frappe.new_doc('Workspace'))
    doc.name = name
    doc.label = name
    doc.title = name
    doc.module = module
    doc.type = 'Workspace'
    doc.icon = 'truck'
    doc.public = 1
    doc.is_hidden = 0
    doc.standard = 0
    doc.sequence_id = sequence
    doc.content = json.dumps([
        {'id': f'area_{index}', 'type': 'card', 'data': {'card_name': label, 'col': 4}}
        for index, (label, links) in enumerate(groups)
    ], ensure_ascii=False)
    doc.set('links', [])
    for label, links in groups:
        doc.append('links', {'type': 'Card Break', 'label': label})
        for caption, target, kind in links:
            if frappe.db.exists(kind, target):
                doc.append('links', {'type': 'Link', 'label': caption,
                                    'link_type': kind, 'link_to': target})
    doc.save(ignore_permissions=True)


def install_workspaces():
    def links_for(name, doctypes):
        links = [(label, dt, 'DocType') for label, dt in doctypes]
        if name == 'DP Transport Planning':
            links += [('Giám sát điều phối', 'dispatch-monitor', 'Page')]
            links += [('Lịch sử xử lý cảnh báo', 'GPS Incident', 'DocType')]
        if name == 'DP Tracking and POD':
            links += [('Bản đồ theo chuyến', 'fleet-map', 'Page'), ('Lịch trình tài xế', 'driver-gps', 'Page')]
        if name == 'DP Accounts':
            links += [('Đối soát vận tải', 'Transport Reconciliation', 'Report')]
        return links
    for index, (name, title, module, doctypes) in enumerate(AREAS):
        _workspace(name, title, module,
                   [(title, links_for(name, doctypes))], 51 + index)
    _workspace('DP Dispatch', 'DP Dispatch', 'DP Dispatch', [
        (group, [(label, target, kind) for label, target, kind, icon in entries])
        for group, entries in HOME_GROUPS
    ], 50)


def install_sidebar():
    if not frappe.db.exists('DocType', 'Sidebar'):
        return
    doc = (frappe.get_doc('Sidebar', 'DP Dispatch')
           if frappe.db.exists('Sidebar', 'DP Dispatch') else frappe.new_doc('Sidebar'))
    doc.title = 'DP Dispatch'
    doc.module = 'DP Dispatch'
    doc.app = 'dp_dispatch'
    doc.header_icon = 'truck'
    doc.standard = 0
    doc.set('items', [])
    doc.append('items', {'type': 'Link', 'label': 'Trang chủ', 'link_type': 'Workspace',
                         'link_to': 'DP Dispatch', 'icon': 'house'})
    for group, entries in HOME_GROUPS:
        doc.append('items', {'type': 'Section Break', 'label': group,
                             'indent': 1, 'collapsible': 1, 'keep_closed': 0})
        for label, target, kind, icon in entries:
            if frappe.db.exists(kind, target):
                doc.append('items', {'type': 'Link', 'label': label, 'link_type': kind,
                                     'link_to': target, 'icon': icon, 'child': 1})
    doc.save(ignore_permissions=True)
