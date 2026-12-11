"""VND freight pricing for one consignment using the road distance."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def amount(value):
    try:
        result = Decimal(str(value))
    except InvalidOperation:
        raise ValueError("Giá trị phải là số hợp lệ.") from None
    if not result.is_finite() or result < 0:
        raise ValueError("Giá trị phải hữu hạn và không âm.")
    return result


def freight_price(minimum, per_kg, per_package, margin, packages, total_kg, km, per_km):
    minimum, per_kg, per_package, margin, packages, total_kg, km, per_km = map(
        amount, (minimum, per_kg, per_package, margin, packages, total_kg, km, per_km))
    if km <= 0 or per_km <= 0:
        raise ValueError("Khoảng cách đường bộ và giá vốn/km phải lớn hơn 0.")
    if margin >= 100:
        raise ValueError("Biên lãi phải nhỏ hơn 100%.")
    if packages < 1 or packages != packages.to_integral_value() or total_kg <= 0:
        raise ValueError("Nhập số kiện nguyên dương và tổng khối lượng lớn hơn 0.")
    cost = max(minimum, per_km * km + per_kg * total_kg) + per_package * packages
    return int((cost / (1 - margin / 100)).quantize(Decimal(1), rounding=ROUND_HALF_UP))
