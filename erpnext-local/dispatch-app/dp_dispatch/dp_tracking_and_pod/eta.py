"""Forecast the remaining approved stops from a timestamped GPS fix."""
from datetime import datetime, timedelta
import math


def forecast(recorded_at, stops, seconds):
    if len(seconds) != len(stops):
        raise ValueError('Thiếu thời gian di chuyển.')
    clock = datetime.fromisoformat(str(recorded_at))
    rows = []
    for stop, duration in zip(stops, seconds):
        if type(duration) is not int or duration < 0:
            raise ValueError('Thời gian di chuyển không hợp lệ.')
        clock += timedelta(seconds=duration)
        if stop['start']:
            clock = max(clock, datetime.fromisoformat(str(stop['start'])))
        late = 0
        if stop['end']:
            late = max(0, (clock - datetime.fromisoformat(str(stop['end']))).total_seconds())
        rows.append(dict(stop=stop['id'], idx=stop['idx'], eta=str(clock), late_minutes=math.ceil(late / 60)))
        clock += timedelta(minutes=float(stop['service'] or 0))
    return rows


def schedule(trip, fix, stops, redis):
    import frappe
    import json
    from dp_dispatch.dp_dispatch.api.gps_redis import _k
    from dp_dispatch.planning import digest
    key = _k('eta:' + trip.name)
    signature = digest([trip.vehicle, stops])
    raw = redis.get(key)
    cached = json.loads(raw) if raw else {}
    same = cached.get('signature') == signature
    stamp = str(fix['recorded_at'])
    age = (datetime.fromisoformat(stamp) - datetime.fromisoformat(cached['fix'])).total_seconds() if same else None
    if age is None or age >= 30 or age < 0:
        frappe.enqueue(compute, queue='short', job_id='gps-eta-' + digest([trip.name, signature]),
                       deduplicate=True, enqueue_after_commit=True, key=key, signature=signature,
                       stamp=stamp, origin=dict(lat=float(fix['latitude']), lng=float(fix['longitude'])), stops=stops)
    if same and 0 <= age < 60:
        return cached


def compute(key, signature, stamp, origin, stops):
    import json
    import frappe
    import requests
    from dp_dispatch.dp_dispatch.api.gps_redis import _r
    points = [origin] + [dict(lat=s['lat'], lng=s['lng']) for s in stops]
    response = requests.post('http://optimizer:8000/leg-times', json={'points': points},
                             headers={'X-Optimizer-Token': frappe.conf.get('optimizer_token') or ''},
                             timeout=(3, 45))
    response.raise_for_status()
    rows = forecast(stamp, stops, response.json()['seconds'])
    _r().set(key, json.dumps(dict(signature=signature, fix=stamp, rows=rows)), ex=120)
