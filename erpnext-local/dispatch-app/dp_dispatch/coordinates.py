"""Coordinate validation shared by planning and tracking."""
import math


def valid_pair(lat, lng):
    try:
        if lat is None or lng is None or lat == '' or lng == '':
            return False
        lat, lng = float(lat), float(lng)
        return (math.isfinite(lat) and math.isfinite(lng)
                and -90 <= lat <= 90 and -180 <= lng <= 180
                and (lat != 0 or lng != 0))
    except (ValueError, TypeError):
        return False
