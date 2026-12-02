import time
import requests
import argparse
import json
import os
import uuid
import hashlib
try:
    from .offline_buffer import Outbox
except ImportError:
    from offline_buffer import Outbox
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_URL = "http://127.0.0.1:8000"
ENDPOINT = "/api/method/dp_dispatch.dp_dispatch.api.gps.log_location"

VEHICLE = "51C-123.45"
DELIVERY_TRIP = "MAT-DT-2026-00001"
INTERVAL_SECONDS = 5

SIMULATED_ROUTE = [
    (10.8670, 106.6410), (10.8685, 106.6425), (10.8701, 106.6440),
    (10.8720, 106.6462), (10.8745, 106.6490), (10.8770, 106.6521),
    (10.8800, 106.6555), (10.8835, 106.6590), (10.8870, 106.6625),
    (10.8910, 106.6660), (10.8950, 106.6700), (10.8995, 106.6740),
    (10.9040, 106.6785), (10.9085, 106.6830), (10.9130, 106.6875),
    (10.9200, 106.6920), (10.9350, 106.6800), (10.9500, 106.6700),
    (10.9650, 106.6600), (10.9804, 106.6519)
]

def run_simulation(config):
    api_key = os.environ.get('DP_GPS_API_KEY') or config.get('api_key')
    api_secret = os.environ.get('DP_GPS_API_SECRET') or config.get('api_secret')
    if not api_key or not api_secret:
        raise ValueError('Thiếu api_key/api_secret trong cấu hình riêng hoặc biến môi trường.')
    base_url = (os.environ.get('DP_GPS_BASE_URL') or config.get('base_url', BASE_URL)).rstrip('/')
    vehicle = config.get('vehicle', VEHICLE)
    delivery_trip = config.get('delivery_trip', DELIVERY_TRIP)
    interval = float(config.get('interval_seconds', INTERVAL_SECONDS))
    if not 0 <= interval <= 3600:
        raise ValueError('interval_seconds phải nằm trong khoảng 0–3600.')
    zone = ZoneInfo(config.get('time_zone', 'Asia/Ho_Chi_Minh'))
    run_id = uuid.uuid4().hex
    print("=" * 60)
    print("BẮT ĐẦU CHƯƠNG TRÌNH GIẢ LẬP GPS")
    print(f"Xe: {vehicle} | Chuyến: {delivery_trip} | Run ID: {run_id}")
    print(f"Tần suất: {interval}s/bản tin | Tổng số điểm: {len(SIMULATED_ROUTE)}")
    print("=" * 60)

    url = f"{base_url}{ENDPOINT}"
    headers = {
        "Authorization": f"token {api_key}:{api_secret}"
    }
    if config.get('site'):
        headers['Host'] = config['site']

    target = hashlib.sha256(f"{base_url}|{config.get('site', '')}|{vehicle}|{delivery_trip}".encode()).hexdigest()
    buffer_path = Path(config.get('buffer_path', '.gps-outbox.sqlite3'))
    buffer_path.parent.mkdir(parents=True, exist_ok=True)
    outbox = Outbox(buffer_path, target)
    captured = skipped = delivered = 0

    def drain():
        nonlocal delivered
        for point in outbox.pending():
            try:
                res = requests.post(url, data={**point, 'buffered': 1}, headers=headers, timeout=15, allow_redirects=False)
            except requests.RequestException:
                return False
            if res.status_code in (408, 429) or res.status_code >= 500:
                return False
            if res.status_code != 200:
                raise RuntimeError(f'API trả HTTP {res.status_code}; giữ bản tin trong bộ đệm, kiểm tra quyền/cấu hình.')
            try:
                result = res.json().get('message', {})
            except ValueError:
                return False
            if result.get('status') not in ('success', 'ignored'):
                return False
            outbox.ack(point['source_event_id'])
            delivered += 1
        return True

    try:
        route = config.get('route', SIMULATED_ROUTE)
        if config.get('replay_only'):
            route = []
        offline = set(config.get('offline_points', []))
        no_fix = set(config.get('no_fix_points', []))
        for idx, (lat, lng) in enumerate(route, 1):
            if idx in no_fix:
                skipped += 1
                print(f'[{idx}] Không có GNSS fix; giữ vị trí cuối, không tạo tọa độ giả.')
            else:
                payload = dict(vehicle=vehicle, delivery_trip=delivery_trip,
                    recorded_at=datetime.now(zone).strftime('%Y-%m-%d %H:%M:%S.%f'),
                    latitude=lat, longitude=lng, source_event_id=f'{run_id}-point-{idx:03d}', source_type='Simulated')
                outbox.add(payload)
                captured += 1
            if idx not in offline:
                drain()
            print(f'[{idx}/{len(route)}] Đang chờ gửi: {outbox.count()}')
            if idx < len(route):
                time.sleep(interval)
        for attempt in range(int(config.get('recovery_attempts', 3))):
            if not outbox.count():
                break
            if attempt:
                time.sleep(float(config.get('retry_seconds', 1)))
            drain()
        report = dict(captured=captured, skipped_no_fix=skipped, delivered=delivered, pending=outbox.count())
        print(json.dumps(report, ensure_ascii=False))
        if report['pending']:
            print('Mất kết nối: dữ liệu còn trong bộ đệm; chạy lại với replay_only để gửi bù.')
        else:
            print('HOÀN THÀNH: máy chủ đã xác nhận mọi bản tin có tọa độ.')
        return report
    finally:
        outbox.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Gửi tọa độ GPS giả lập bằng tài khoản API riêng.')
    parser.add_argument('--config', type=Path, default=Path(__file__).with_name('gps_config.local.json'))
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding='utf-8-sig'))
        config.setdefault('buffer_path', str(args.config.with_suffix('.outbox.sqlite3')))
        report = run_simulation(config)
        if report['pending']:
            parser.exit(2, 'Còn bản tin trong bộ đệm.\n')
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f'Lỗi: {exc}\n')
