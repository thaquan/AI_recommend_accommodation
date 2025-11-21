def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Tính khoảng cách giữa 2 tọa độ GPS bằng công thức Haversine
    
    Công thức Haversine được sử dụng để tính khoảng cách great-circle
    (đường tròn lớn) giữa 2 điểm trên bề mặt hình cầu dựa trên
    kinh độ và vĩ độ của chúng.
    
    Args:
        lat1, lon1: Tọa độ điểm 1 (độ)
        lat2, lon2: Tọa độ điểm 2 (độ)
    
    Returns:
        Khoảng cách tính bằng kilometers
    """
    # Chuyển độ (degrees) sang radian (vì các hàm lượng giác dùng radian)
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)
    
    # Tính delta (sự chênh lệch)
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    # Công thức Haversine:
    # a = sin²(Δlat/2) + cos(lat1) × cos(lat2) × sin²(Δlon/2)
    a = math.sin(dlat / 2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2)**2
    
    # c = 2 × arcsin(√a)
    c = 2 * math.asin(math.sqrt(a))
    
    # Bán kính Trái Đất (km)
    radius = 6371
    
    # distance = R × c
    return radius * c