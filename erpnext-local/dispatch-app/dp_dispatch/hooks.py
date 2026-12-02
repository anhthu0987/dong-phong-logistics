app_name = 'dp_dispatch'
app_title = 'Dong Phong Dispatch'
app_publisher = 'Dong Phong Project'
app_description = 'Delivery orders, dispatch, driver operations, and fleet management'
app_email = 'project@example.invalid'
app_license = 'MIT'
required_apps = ['erpnext']

after_install = 'dp_dispatch.setup.install'
after_migrate = 'dp_dispatch.setup.install'

doctype_js = {
    'Delivery Trip': 'public/js/delivery_trip.js',
    'Delivery Order': 'public/js/delivery_order.js',
    'Delivery Confirmation': 'public/js/delivery_confirmation.js',
    'Fleet Maintenance Record': 'public/js/fleet_maintenance_record.js',
}

permission_query_conditions = {
    'GPS Log': 'dp_dispatch.tracking.gps_log_query',
	'Vehicle Log': 'dp_dispatch.permissions.vehicle_log_query',
	'Vehicle': 'dp_dispatch.permissions.vehicle_query',
    'Delivery Trip': 'dp_dispatch.permissions.trip_query',
    'Delivery Confirmation': 'dp_dispatch.permissions.confirmation_query',
    'Delivery Order': 'dp_dispatch.permissions.delivery_order_query',
}
has_permission = {
    'GPS Log': 'dp_dispatch.tracking.has_gps_log_permission',
	'Vehicle Log': 'dp_dispatch.permissions.has_vehicle_log_permission',
	'Vehicle': 'dp_dispatch.permissions.has_vehicle_permission',
    'Delivery Trip': 'dp_dispatch.permissions.has_trip_permission',
    'Delivery Confirmation': 'dp_dispatch.permissions.has_confirmation_permission',
    'Delivery Order': 'dp_dispatch.permissions.has_delivery_order_permission',
}

doc_events = {
	'Quotation': {
		'validate': 'dp_dispatch.sales.prevent_unaccepting_quotation_with_order',
	},
	'Delivery Order': {
        'validate': 'dp_dispatch.transport.validate_order',
        'before_cancel': 'dp_dispatch.transport.before_cancel_order',
        'on_submit': 'dp_dispatch.delivery_confirmation.on_submit_order',
    },
    'Delivery Trip': {
        'before_cancel': 'dp_dispatch.transport.before_cancel_trip',
        'on_cancel': 'dp_dispatch.transport.on_cancel_trip',
        'validate': 'dp_dispatch.validation.validate_trip',
        'before_submit': 'dp_dispatch.validation.validate_trip',
        'before_update_after_submit': 'dp_dispatch.validation.validate_odometer',
    },
    'Vehicle': {'validate': 'dp_dispatch.validation.validate_vehicle'},
    'Vehicle Log': {
        'validate': 'dp_dispatch.maintenance.validate_vehicle_log',
        'before_submit': 'dp_dispatch.maintenance.validate_vehicle_log',
    },
    'Delivery Confirmation': {
        'validate': 'dp_dispatch.delivery_confirmation.validate_confirmation',
        'before_submit': 'dp_dispatch.delivery_confirmation.validate_confirmation',
        'on_submit': 'dp_dispatch.delivery_confirmation.on_submit_confirmation',
        'on_cancel': 'dp_dispatch.delivery_confirmation.on_cancel_confirmation',
        'before_cancel': 'dp_dispatch.delivery_confirmation.before_cancel_confirmation',
    },
    'Fleet Maintenance Plan': {
        'validate': 'dp_dispatch.maintenance.validate_plan',
        'on_update': 'dp_dispatch.maintenance.sync_plan_vehicle_status',
    },
    'Fleet Maintenance Record': {
        'validate': 'dp_dispatch.maintenance.validate_record',
        'before_submit': 'dp_dispatch.maintenance.validate_record',
        'on_submit': 'dp_dispatch.maintenance.accept_record',
    },
}

# GPS pages use the standard Page loader under dp_dispatch/page/.
# Do not also register page_js: Frappe would append the same script twice.

scheduler_events = {
    "cron": {
        # fallback only; the 3s loop is run_flusher (see compose service)
        "* * * * *": ["dp_dispatch.dp_dispatch.api.gps_redis.scheduled_flush"],
    }
}


# Extend hooks without replacing operational validation.
app_include_js = ['/assets/dp_dispatch/js/accounting.js']
for _dt, _validator in {
    'Sales Invoice': 'validate_invoice',
    'Payment Entry': 'validate_payment',
    'Journal Entry': 'validate_expense_entry',
}.items():
    doc_events.setdefault(_dt, {})['validate'] = 'dp_dispatch.accounting.' + _validator
    doc_events[_dt]['before_submit'] = 'dp_dispatch.accounting.' + _validator

for _dt in ('Delivery Order', 'Delivery Trip', 'Delivery Confirmation', 'Vehicle Log'):
    _events = doc_events.setdefault(_dt, {})
    _old = _events.get('before_cancel')
    _events['before_cancel'] = ([_old] if _old else []) + ['dp_dispatch.accounting.guard_source_cancel']

doc_events['Expense Claim'] = {'validate': 'dp_dispatch.accounting.validate_expense_claim',
                               'before_submit': 'dp_dispatch.accounting.validate_expense_claim'}

doctype_js['Transport Plan'] = 'public/js/transport_plan.js'
doctype_js['Address'] = 'public/js/address_coordinates.js'
doc_events['Transport Plan'] = {'validate': 'dp_dispatch.planning.validate_plan'}
doc_events['Delivery Trip']['before_submit'] = ['dp_dispatch.planning.require_plan', 'dp_dispatch.validation.validate_trip']
