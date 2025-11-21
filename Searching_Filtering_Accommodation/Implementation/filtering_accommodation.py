def filter_results(accommodations: List[Dict], search_request: Dict) -> List[Dict]:
    """
    Lọc các kết quả theo criteria - 2 filters chính: Distance và Tag matching
    
    Args:
        accommodations: List các Accommodation objects (đã normalize)
            Mỗi object có: id, name, location, type, tags, score, distance
        search_request: Search request chứa filters
            - lat, lon: Tọa độ trung tâm
            - radius: Bán kính (meters)
            - tags: Required tags (list)
    
    Returns:
        List các Accommodation đã lọc (pass cả 2 filters)
    """
    # BƯỚC 1: Khởi tạo list kết quả và extract parameters
    filtered = []
    
    center_lat = search_request['lat']
    center_lon = search_request['lon']
    max_distance = search_request['radius'] / 1000  # Convert meters sang kilometers
    required_tags = search_request.get('tags', [])  # Lấy tags, default = []
    
    # BƯỚC 2: Loop qua từng accommodation
    for acc in accommodations:
        # BƯỚC 2.1: Tính khoảng cách sử dụng Haversine formula
        acc_lat, acc_lon = acc['location']  # Unpack tuple (lat, lon)
        distance = haversine_distance(center_lat, center_lon, acc_lat, acc_lon)
        
        # BƯỚC 2.2: FILTER 1 - Distance filter
        # Loại bỏ những nơi ở quá xa (> max_distance)
        if distance > max_distance:
            continue  # Skip accommodation này
        
        # BƯỚC 2.3: FILTER 2 - Tag matching filter
        # Chỉ áp dụng nếu có required_tags
        if required_tags:
            # Kiểm tra có ít nhất 1 tag khớp (partial matching)
            # Sử dụng any() - trả về True nếu có bất kỳ tag nào trong required_tags
            # xuất hiện trong acc['tags']
            has_match = any(tag in acc['tags'] for tag in required_tags)
            
            if not has_match:
                continue  # Skip nếu không có tag nào khớp
        
        # BƯỚC 3: Pass all filters - Thêm vào kết quả
        acc['distance'] = distance  # Gán distance đã tính vào object
        filtered.append(acc)
    
    # BƯỚC 4: Return danh sách đã lọc
    return filtered