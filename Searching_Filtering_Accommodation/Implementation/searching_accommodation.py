def search_accommodations(search_request: Dict) -> Tuple[Optional[List], Optional[str]]:
    """
    Tìm kiếm nơi ở bằng OpenStreetMap Overpass API với retry và fallback
    
    Args:
        search_request: Dict chứa thông tin tìm kiếm
            - lat: Latitude tọa độ trung tâm
            - lon: Longitude tọa độ trung tâm
            - type: Loại hình accommodation (guest_house, hotel, resort...)
            - radius: Bán kính tìm kiếm (meters)
    
    Returns:
        Tuple (osm_elements, error_message)
        - Thành công: (list of elements, None)
        - Thất bại: (None, error_message)
    """
    # BƯỚC 1: Extract parameters từ search_request
    lat = search_request['lat']
    lon = search_request['lon']
    acc_type = search_request['type']
    radius = search_request['radius']
    
    # BƯỚC 2: Danh sách các Overpass API servers (để fallback khi 1 server fail)
    overpass_servers = [
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
        "https://overpass.openstreetmap.ru/api/interpreter"
    ]
    
    # BƯỚC 3: Mở rộng tìm kiếm - Thử với nhiều loại tourism tags
    # Lý do: OSM data không nhất quán, hotel có thể được tag là hotel/guest_house/apartment
    tourism_types = [acc_type, 'hotel', 'guest_house', 'apartment', 'hostel']
    
    # BƯỚC 4: Xây dựng Overpass QL (Query Language)
    # Cú pháp: [out:json][timeout:20]; - format JSON, timeout 20s
    # (node|way)["tourism"~"regex"](around:radius,lat,lon) - tìm node/way có tag tourism khớp regex
    # out body 50 - trả về max 50 kết quả với đầy đủ thông tin
    query = f"""
    [out:json][timeout:20];
    (
      node["tourism"~"^({"|".join(tourism_types)})$"](around:{radius},{lat},{lon});
      way["tourism"~"^({"|".join(tourism_types)})$"](around:{radius},{lat},{lon});
    );
    out body 50;
    """
    
    last_error = None
    
    # BƯỚC 5: Retry loop - Thử với từng server cho đến khi thành công
    for server_url in overpass_servers:
        try:
            # BƯỚC 5.1: Gọi API với timeout 25s (lớn hơn query timeout 20s)
            response = requests.post(
                server_url, 
                data={'data': query}, 
                timeout=25,
                headers={'User-Agent': 'BeachAccommodationFinder/1.0'}
            )
            
            # BƯỚC 5.2: Kiểm tra HTTP status code
            if response.status_code == 200:
                data = response.json()
                
                # BƯỚC 5.3: Kiểm tra có elements trong response không
                if 'elements' in data and len(data['elements']) > 0:
                    return data['elements'], None  # SUCCESS
                else:
                    # Server trả về OK nhưng không có kết quả - thử server khác
                    last_error = f"Server {server_url.split('/')[2]} không trả về kết quả"
                    continue
            
            elif response.status_code == 504 or response.status_code == 429:
                # 504 Gateway Timeout hoặc 429 Too Many Requests
                last_error = f"Server {server_url.split('/')[2]} quá tải (HTTP {response.status_code})"
                time.sleep(2)  # Đợi 2s trước khi thử server khác
                continue
            
            else:
                # HTTP error khác
                last_error = f"Server {server_url.split('/')[2]} trả về lỗi HTTP {response.status_code}"
                continue
                
        except requests.exceptions.Timeout:
            # Request timeout sau 25s
            last_error = f"Server {server_url.split('/')[2]} timeout"
            continue
        
        except requests.exceptions.RequestException as e:
            # Lỗi kết nối (network error, DNS fail...)
            last_error = f"Lỗi kết nối {server_url.split('/')[2]}: {str(e)}"
            continue
        
        except Exception as e:
            # Lỗi không xác định khác
            last_error = f"Lỗi không xác định: {str(e)}"
            continue
    
    # BƯỚC 6: Nếu tất cả servers đều thất bại
    return None, f"Không thể kết nối Overpass API. Lỗi cuối: {last_error}"