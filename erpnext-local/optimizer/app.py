"""Internal optimizer. No public port, authenticated, limited one solve at a time."""
import os
import secrets
import threading
from fastapi import FastAPI, Header, HTTPException
from solver import solve, validate_payload
from osrm_routes import matrix, geometry, RoutesError

app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
lock=threading.Lock()

@app.get('/health')
def health():
    return {'status':'ok','routing_provider':'OSRM / OpenStreetMap'}

@app.post('/solve')
def optimize(data:dict,x_optimizer_token:str=Header(default='')):
    token=os.getenv('OPTIMIZER_TOKEN','')
    if not token or not secrets.compare_digest(token,x_optimizer_token):
        raise HTTPException(403,'Unauthorized')
    if not lock.acquire(blocking=False):
        raise HTTPException(429,'Dịch vụ đang tính phương án khác; thử lại sau.')
    try:
        validate_payload(data)
        seconds,meters=matrix(data)
        result=solve(data,seconds,meters)
        if result['status']=='Ready':
            geometry(data,result,seconds)
        result.update({'provider':'OSRM / OpenStreetMap','seconds':seconds,'meters':meters,
                       'traffic':'Static road speeds; no live traffic','return_to_origin':all(v.get('destination',v['origin'])==v['origin'] for v in data['vehicles'])})
        return result
    except (ValueError,KeyError,TypeError) as error:
        raise HTTPException(422,str(error)) from None
    finally:
        lock.release()

@app.post('/leg-times')
def leg_times(data:dict, x_optimizer_token:str=Header(default='')):
    token = os.getenv('OPTIMIZER_TOKEN', '')
    if not token or not secrets.compare_digest(token, x_optimizer_token):
        raise HTTPException(403, 'Unauthorized')
    from osrm_routes import call, number
    import math
    try:
        points = data['points']
        if not 2 <= len(points) <= 100:
            raise ValueError('Số điểm ngoài giới hạn.')
        for point in points:
            for key, limit in [('lat', 90), ('lng', 180)]:
                value = point[key]
                if not math.isfinite(value) or abs(value) > limit:
                    raise ValueError('Tọa độ không hợp lệ.')
        route = call('route', points, overview='false', steps='false')
        legs = route['routes'][0]['legs']
        if len(legs) != len(points) - 1:
            raise ValueError('OSRM trả thiếu chặng.')
        return {'seconds': [number(leg['duration']) for leg in legs],
                'meters': [number(leg['distance']) for leg in legs]}
    except (ValueError, KeyError, TypeError, IndexError) as error:
        raise HTTPException(422, str(error)) from None

@app.post('/reoptimize')
def reoptimize(data:dict, x_optimizer_token:str=Header(default='')):
    from osrm_routes import call, number
    from remaining import optimize_remaining
    token = os.getenv('OPTIMIZER_TOKEN', '')
    if not token or not secrets.compare_digest(token, x_optimizer_token):
        raise HTTPException(403, 'Unauthorized')
    try:
        if not 1 <= len(data['stops']) <= 20:
            raise ValueError('Chuyến cần từ 1 đến 20 điểm còn lại.')
        points = [data['origin'], *data['stops'], data['depot']]
        table = call('table', points, annotations='duration')['durations']
        if len(table) != len(points) or any(len(row) != len(points) for row in table):
            raise ValueError('Ma trận đường đi thiếu chặng.')
        result = optimize_remaining(data, [[number(v) for v in row] for row in table])
        path = [points[0], *(points[i] for i in result['sequence']), points[-1]]
        route = call('route', path, overview='full', geometries='geojson', steps='false')['routes'][0]
        coords = route['geometry']['coordinates']
        if route['geometry']['type'] != 'LineString' or len(coords) < 2:
            raise ValueError('Thiếu hình học của tuyến mới.')
        result['segments'] = [dict(geometry=route['geometry'], distance_m=number(route['distance']))]
        return result
    except (ValueError, TypeError, KeyError, IndexError) as error:
        raise HTTPException(422, str(error)) from None
