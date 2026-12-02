"""Preserve browser Origin so Frappe can enforce its same-origin check."""
from pathlib import Path

path = Path('/templates/nginx/frappe.conf.template')
source = path.read_text()
old = 'proxy_set_header Origin $proxy_x_forwarded_proto://${FRAPPE_SITE_NAME_HEADER};'
assert old in source, 'Upstream Nginx template changed; review the socket proxy configuration.'
origin_map = '''map $http_origin $gps_socket_origin {
    default $http_origin;
    "" $scheme://$http_host;
}
'''
# Same-origin Engine.IO polling GETs may omit Origin. Keep any supplied
# Origin intact so cross-origin requests still fail Frappe authentication.
path.write_text(origin_map + source.replace(old, 'proxy_set_header Origin $gps_socket_origin;'))
