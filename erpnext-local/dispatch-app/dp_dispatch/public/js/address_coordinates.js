frappe.ui.form.on('Address', {
    refresh(frm) {
        if (frm.fields_dict.custom_routing_confirmed) {
            frm.set_df_property('custom_latitude', 'description', __('Vĩ độ từ -90 đến 90; nhập vị trí cổng nhận/giao hàng.'));
            frm.set_df_property('custom_longitude', 'description', __('Kinh độ từ -180 đến 180. Kiểm tra vị trí trước khi đánh dấu xác nhận dùng lập tuyến.'));
        }
    },
    custom_latitude(frm) { frm.set_value('custom_routing_confirmed', 0); },
    custom_longitude(frm) { frm.set_value('custom_routing_confirmed', 0); },
    validate(frm) {
        if (!frm.doc.custom_routing_confirmed) return;
        const lat = Number(frm.doc.custom_latitude), lng = Number(frm.doc.custom_longitude);
        if (!Number.isFinite(lat) || !Number.isFinite(lng) || Math.abs(lat) > 90 || Math.abs(lng) > 180 || (!lat && !lng)) {
            frappe.throw(__('Nhập tọa độ hợp lệ trước khi xác nhận dùng lập tuyến.'));
        }
    }
});
