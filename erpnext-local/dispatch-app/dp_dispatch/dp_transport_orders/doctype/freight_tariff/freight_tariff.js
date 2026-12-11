frappe.ui.form.on('Freight Tariff', {
    refresh(frm) {
        if (frm.is_new() || !frm.doc.enabled) return;
        frm.add_custom_button(__('Tính thử cước'), () => {
            if (frm.is_dirty()) return frappe.msgprint(__('Lưu bảng giá trước khi tính thử.'));
            frappe.prompt([
                {fieldname: 'km', fieldtype: 'Float', label: __('Quãng đường bộ (km)'), reqd: 1},
                {fieldname: 'packages', fieldtype: 'Int', label: __('Số kiện'), reqd: 1},
                {fieldname: 'total_kg', fieldtype: 'Float', label: __('Tổng khối lượng cả đơn (kg)'), reqd: 1}
            ], async values => {
                const {message} = await frappe.call({
                    method: 'dp_dispatch.dp_transport_orders.doctype.freight_tariff.freight_tariff.estimate',
                    args: {name: frm.doc.name, ...values}
                });
                frappe.msgprint(__('Cước trước thuế') + ' · ' + new Intl.NumberFormat('vi-VN', {
                    style: 'currency', currency: 'VND'
                }).format(message));
            }, __('Tính cước theo km'), __('Tính cước'));
        });
    }
});
