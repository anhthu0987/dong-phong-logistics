"""Advisory rules over valid fixes, never inferred positions in a tunnel."""
import math
from datetime import datetime

DEFAULTS = dict(signal_seconds=120, route_meters=200, route_seconds=30,
                stop_seconds=600, stop_radius_meters=50, max_gap_seconds=60)


def dt(value):
    return value if isinstance(value, datetime) else datetime.fromisoformat(str(value))


def distance(point, a, b=None):
    """Local equirectangular point-to-segment distance, metres."""
    b = b or a
    scale = math.cos(math.radians(point[0]))
    ax, ay = (a[1]-point[1])*111195*scale, (a[0]-point[0])*111195
    bx, by = (b[1]-point[1])*111195*scale, (b[0]-point[0])*111195
    dx, dy = bx-ax, by-ay
    t = max(0, min(1, -(ax*dx+ay*dy)/(dx*dx+dy*dy))) if dx or dy else 0
    return math.hypot(ax+t*dx, ay+t*dy)


def route_lines(route):
    try:
        lines = [s['geometry']['coordinates'] for s in route['segments']]
        if not lines or any(len(line)<2 for line in lines):
            return []
        if any(len(c)!=2 or not all(isinstance(n,(int,float)) and math.isfinite(n) for n in c)
               or abs(c[0])>180 or abs(c[1])>90 for line in lines for c in line):
            return []
        return [[(lat,lng) for lng,lat in line] for line in lines]
    except (KeyError, TypeError):
        return []


def evaluate(points, route, stops, started_at, now, settings=None):
    cfg = {**DEFAULTS, **(settings or {})}
    now = dt(now)
    points = sorted((p for p in points if dt(p['recorded_at']) <= now), key=lambda p: dt(p['recorded_at']))
    # Duplicate timestamps cannot satisfy consecutive-fix thresholds.
    points = list({str(p['recorded_at']): p for p in points}.values())
    last = points[-1] if points else None
    reference = dt(last['recorded_at']) if last else dt(started_at)
    age = max(0, (now-reference).total_seconds())
    result = dict(alerts=[], signal='fresh' if last else 'waiting', age_seconds=round(age),
                  checked_at=str(now), route_available=bool(route_lines(route)), thresholds=cfg)
    if age >= cfg['signal_seconds']:
        result['signal'] = 'lost'
        result['alerts'].append(dict(code='signal_lost', message='Không nhận được tọa độ mới. Giữ vị trí cuối; chưa xác định mất mạng hay mất GNSS.'))
        return result  # No stationary/deviation conclusion from stale positions.
    if not last:
        return result
    xy = lambda p: (float(p['latitude']), float(p['longitude']))
    anchor = xy(last)
    continuous = [last]
    for p in reversed(points[:-1]):
        if (dt(continuous[-1]['recorded_at'])-dt(p['recorded_at'])).total_seconds() > cfg['max_gap_seconds']:
            break
        continuous.append(p)
    still = []
    for p in continuous:
        if distance(xy(p), anchor) > cfg['stop_radius_meters']:
            break
        still.append(p)
    allowed = cfg['stop_seconds']
    for s in stops:
        if s.get('lat') is not None and s.get('lng') is not None and distance(anchor,(s['lat'],s['lng'])) <= 100:
            allowed = max(allowed, float(s.get('service_minutes') or 0)*60+300)
    if len(still)>=3 and (dt(last['recorded_at'])-dt(still[-1]['recorded_at'])).total_seconds() >= allowed:
        result['alerts'].append(dict(code='long_stop', message='Xe ít dịch chuyển lâu hơn ngưỡng theo dõi; cần kiểm tra thực tế.'))
    lines = route_lines(route)
    if lines:
        off = []
        for p in continuous:
            nearest = min(distance(xy(p),a,b) for line in lines for a,b in zip(line,line[1:]))
            if nearest <= cfg['route_meters']:
                break
            off.append(p)
            if len(off)>=3 and (dt(last['recorded_at'])-dt(p['recorded_at'])).total_seconds() >= cfg['route_seconds']:
                result['alerts'].append(dict(code='off_route', message=f'Vị trí cách tuyến đã duyệt trên {cfg["route_meters"]} m liên tục; cần điều phối kiểm tra.'))
                break
    return result


def reroute_reason(report, now):
    checked = report.get('checked_at')
    fix = report.get('eta_fix')
    if report.get('signal') != 'fresh' or not checked or not fix:
        return None
    if not 0 <= (now - dt(checked)).total_seconds() <= 45 or not 0 <= (now - dt(fix)).total_seconds() < 120:
        return None
    alerts = {row['code']: row['message'] for row in report.get('alerts', [])}
    cause = alerts.get('off_route') or alerts.get('long_stop')
    if cause and alerts.get('late_eta'):
        return cause + ' ' + alerts['late_eta']
