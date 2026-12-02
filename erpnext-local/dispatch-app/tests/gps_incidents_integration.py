"""Incident lifecycle regression against MariaDB; all fixtures rolled back."""
import json
import frappe
from dp_dispatch.dp_tracking_and_pod import incidents


def run():
    frappe.set_user('Administrator')
    trip=frappe.get_doc('Delivery Trip', frappe.get_all('Delivery Trip',
        filters={'docstatus':1},pluck='name',limit=1)[0])
    trip.status='In Transit'
    # Existing records remain untouched through the final rollback.
    existing=set(frappe.get_all('GPS Incident',pluck='name'))
    alert=dict(code='signal_lost',message='Không nhận được tọa độ mới.')
    incidents.sync(trip,[alert]);incidents.sync(trip,[alert])
    new=[n for n in frappe.get_all('GPS Incident',pluck='name') if n not in existing]
    assert len(new)==1
    name=new[0];checks=['Repeated sensor scans create one episode']
    def deny(fn):
        try: fn()
        except frappe.ValidationError: return
        raise AssertionError('Invalid transition accepted')
    deny(lambda:incidents.update_incident(name,'resolve','Đã liên hệ tài xế'))
    doc=incidents.update_incident(name,'acknowledge')
    assert doc.status=='Acknowledged' and doc.assigned_to=='Administrator'
    deny(lambda:incidents.update_incident(name,'acknowledge'))
    deny(lambda:incidents.update_incident(name,'note',' '))
    incidents.update_incident(name,'note','Đã liên hệ tài xế, kiểm tra kết nối.')
    deny(lambda:incidents.update_incident(name,'resolve',' '))
    doc=incidents.update_incident(name,'resolve','Đã xác minh tình trạng, tiếp tục theo dõi tín hiệu.')
    assert doc.status=='Resolved' and doc.condition_active==1
    assert [h.action for h in doc.history]==['Phát hiện','Tiếp nhận','Ghi chú','Đã xử lý']
    checks.append('Acknowledge, notes and resolve preserve timestamped actor history; required notes enforced')
    incidents.sync(trip,[alert])
    assert len(frappe.get_all('GPS Incident',filters={'delivery_trip':trip.name,'condition_active':1}))==1
    deny(lambda:incidents.update_incident(name,'note','Sửa sau đóng'))
    checks.append('Manual resolution does not hide ongoing condition or recreate duplicate episode')
    incidents.sync(trip,[])
    doc=incidents.get_incident(name)
    assert doc['condition_active']==0 and doc['cleared_at'] and doc['status']=='Resolved'
    incidents.sync(trip,[alert])
    active=frappe.get_all('GPS Incident',filters={'delivery_trip':trip.name,'condition_active':1},pluck='name')
    assert len(active)==1 and active[0]!=name
    incidents.sync(trip,[])
    assert incidents.get_incident(active[0])['status']=='Open'
    checks.append('Recovery retains operator status; recurring condition creates a new episode')
    assert name in [d.name for d in incidents.list_incidents(trip.name)]
    for user in ['Guest','minh.tran@dongphong.example']:
        frappe.set_user(user)
        for fn in [lambda:incidents.list_incidents(),lambda:incidents.get_incident(name),
                   lambda:incidents.update_incident(name,'acknowledge')]:
            try:fn()
            except frappe.PermissionError:pass
            else:raise AssertionError('Unauthorized incident access')
    checks.append('Guest and driver cannot read or change incident workflow')
    return dict(checks=checks,retained=False)


if __name__=='__main__':
    frappe.init(site='logistics-v16.localhost',sites_path='/home/frappe/frappe-bench/sites');frappe.connect()
    try:print(json.dumps(run(),ensure_ascii=False,default=str))
    finally:frappe.db.rollback();frappe.destroy()
