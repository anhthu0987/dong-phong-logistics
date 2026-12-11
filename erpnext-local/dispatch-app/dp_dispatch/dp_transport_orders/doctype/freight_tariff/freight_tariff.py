import frappe
from frappe.model.document import Document

from dp_dispatch.freight_pricing import freight_price


class FreightTariff(Document):
    def price(self, packages, total_kg, km):
        try:
            return freight_price(self.minimum_cost or 0, self.cost_per_kg or 0,
                                 self.handling_per_package or 0, self.margin_percent or 0,
                                 packages, total_kg, km, self.cost_per_km or 0)
        except ValueError as error:
            frappe.throw(str(error))

    def validate(self):
        if self.enabled:
            self.price(1, 1, 1)
            frappe.db.sql('SELECT name FROM `tabCompany` WHERE name=%s FOR UPDATE', self.company)
            if frappe.db.sql("""SELECT name FROM `tabFreight Tariff`
                WHERE company=%s AND enabled=1 AND cost_per_km>0 AND name!=%s LIMIT 1 FOR UPDATE""",
                (self.company, self.name or '')):
                frappe.throw("Công ty đã có biểu cước theo km đang áp dụng.")


@frappe.whitelist()
def estimate(name, packages, total_kg, km):
    tariff = frappe.get_doc("Freight Tariff", name)
    tariff.check_permission("read")
    if not tariff.enabled:
        frappe.throw("Bảng giá tuyến này đã ngừng áp dụng.")
    return tariff.price(packages, total_kg, km)
