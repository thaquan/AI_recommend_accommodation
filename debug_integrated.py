"""
Debug File - Kết nối Searching_Filtering_Accommodation với Beach Accommodation Finder
Mục đích: Kiểm tra và demo các chức năng Search & Filter một cách chi tiết

Author: thaquan
Date: 2025-11-21
"""

import sys
import os

# Thêm đường dẫn để import từ folder gốc
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'beach-accommodation-finder'))

from dotenv import load_dotenv
from src.input_processing import (
    clean_location_input,
    validate_and_geocode,
    normalize_filters,
    build_search_request
)
from src.backend_execution import (
    search_accommodations,
    normalize_osm_data,
    filter_results,
    rank_results
)

# Load environment variables
load_dotenv('beach-accommodation-finder/.env')

def print_section(title):
    """In tiêu đề phần để dễ đọc"""
    print("\n" + "="*80)
    print(f"   {title}")
    print("="*80 + "\n")

def debug_search_and_filter():
    """
    Hàm debug chính - Thể hiện rõ từng bước Search và Filter
    """
    
    print_section("🎯 BẮT ĐẦU DEBUG - SEARCH & FILTER ACCOMMODATION")
    
    # ========================================================================
    # BƯỚC 1: CHUẨN BỊ DỮ LIỆU ĐẦU VÀO
    # ========================================================================
    print_section("📝 BƯỚC 1: CHUẨN BỊ DỮ LIỆU ĐẦU VÀO")
    
    # Input giả lập từ người dùng
    location_input = "Vũng Tàu"
    budget_input = "Trung bình"
    type_input = "Homestay"
    ambiance_input = "yên tĩnh, gần biển"
    
    print(f"📍 Địa điểm: {location_input}")
    print(f"💰 Ngân sách: {budget_input}")
    print(f"🏠 Loại hình: {type_input}")
    print(f"✨ Không khí: {ambiance_input}")
    
    # ========================================================================
    # BƯỚC 2: AI CLEANING
    # ========================================================================
    print_section("🤖 BƯỚC 2: AI CLEANING - Làm sạch input bằng Gemini")
    
    gemini_api_key = os.getenv('GEMINI_API_KEY')
    if not gemini_api_key:
        print("❌ Lỗi: Không tìm thấy GEMINI_API_KEY trong file .env")
        print("💡 Hướng dẫn: Thêm GEMINI_API_KEY vào file beach-accommodation-finder/.env")
        return
    
    print(f"Input gốc: '{location_input}'")
    cleaned_location, error = clean_location_input(location_input, gemini_api_key)
    
    if error:
        print(f"❌ Lỗi AI Cleaning: {error}")
        return
    
    print(f"✅ Sau khi clean: '{cleaned_location}'")
    print(f"📊 Kết quả: Input đã được chuẩn hóa và sẵn sàng cho geocoding")
    
    # ========================================================================
    # BƯỚC 3: GEOCODING - Lấy tọa độ
    # ========================================================================
    print_section("🗺️ BƯỚC 3: GEOCODING - Xác thực và lấy tọa độ")
    
    print(f"Đang geocode: '{cleaned_location}'...")
    geo_data, error = validate_and_geocode(cleaned_location)
    
    if error:
        print(f"❌ Lỗi Geocoding: {error}")
        return
    
    print(f"✅ Tìm thấy địa điểm:")
    print(f"   - Tên: {geo_data['name']}")
    print(f"   - Latitude: {geo_data['lat']:.6f}")
    print(f"   - Longitude: {geo_data['lon']:.6f}")
    
    # ========================================================================
    # BƯỚC 4: NORMALIZE FILTERS
    # ========================================================================
    print_section("🔄 BƯỚC 4: NORMALIZE FILTERS - Chuẩn hóa bộ lọc")
    
    print(f"Input filters:")
    print(f"   - Budget: {budget_input}")
    print(f"   - Type: {type_input}")
    print(f"   - Ambiance: {ambiance_input}")
    
    filters = normalize_filters(budget_input, type_input, ambiance_input)
    
    print(f"\n✅ Filters sau khi chuẩn hóa:")
    print(f"   - Budget level: {filters['budget']}")
    print(f"   - Type: {filters['type']}")
    print(f"   - Ambiance tags: {filters.get('tags', [])}")
    
    # ========================================================================
    # BƯỚC 5: BUILD SEARCH REQUEST
    # ========================================================================
    print_section("📦 BƯỚC 5: BUILD SEARCH REQUEST - Tạo yêu cầu tìm kiếm")
    
    search_request = build_search_request(geo_data, filters)
    
    print(f"✅ Search Request đã tạo:")
    # SỬA LỖI: Dùng 'lat' và 'lon' thay vì 'center'
    print(f"   - Center: ({search_request['lat']:.6f}, {search_request['lon']:.6f})")
    print(f"   - Radius: {search_request['radius']} meters")
    print(f"   - Type: {search_request['type']}")
    print(f"   - Budget: {search_request['budget']}")
    print(f"   - Tags: {search_request.get('tags', [])}")
    
    # ========================================================================
    # BƯỚC 6: SEARCHING - TÌM KIẾM TRÊN OSM
    # ========================================================================
    print_section("🔍 BƯỚC 6: SEARCHING - Tìm kiếm trên OpenStreetMap")
    
    print(f"Đang tìm kiếm trong bán kính {search_request['radius']}m...")
    osm_elements, error = search_accommodations(search_request)
    
    if error:
        print(f"❌ Lỗi Search: {error}")
        print("💡 Có thể do Overpass API bận, thử lại sau vài giây...")
        return
    
    print(f"✅ Tìm thấy {len(osm_elements)} kết quả thô từ OSM")
    print(f"\n📊 Mẫu dữ liệu thô (3 kết quả đầu):")
    for i, elem in enumerate(osm_elements[:3], 1):
        print(f"\n   [{i}] ID: {elem.get('id', 'N/A')}")
        print(f"       Type: {elem.get('type', 'N/A')}")
        tags = elem.get('tags', {})
        print(f"       Name: {tags.get('name', 'Unnamed')}")
        print(f"       Tourism: {tags.get('tourism', 'N/A')}")
    
    # ========================================================================
    # BƯỚC 7: NORMALIZE OUTPUT - Chuẩn hóa dữ liệu
    # ========================================================================
    print_section("🔄 BƯỚC 7: NORMALIZE OUTPUT - Chuẩn hóa dữ liệu OSM")
    
    normalized = normalize_osm_data(osm_elements)
    
    print(f"✅ Đã chuẩn hóa {len(normalized)} nơi ở")
    print(f"\n📊 Cấu trúc dữ liệu sau khi normalize (1 ví dụ):")
    if normalized:
        example = normalized[0]
        print(f"   - Name: {example.get('name', 'N/A')}")
        print(f"   - Type: {example.get('type', 'N/A')}")
        print(f"   - Location: {example.get('location', 'N/A')}")
        print(f"   - Tags: {example.get('tags', [])}")
    
    # ========================================================================
    # BƯỚC 8: FILTERING - LỌC KẾT QUẢ
    # ========================================================================
    print_section("🔎 BƯỚC 8: FILTERING - Lọc kết quả theo yêu cầu")
    
    print(f"Số kết quả trước khi lọc: {len(normalized)}")
    print(f"Điều kiện lọc:")
    print(f"   - Type matching: {search_request['type']}")
    print(f"   - Radius: {search_request['radius']}m")
    print(f"   - Required tags: {search_request.get('tags', [])}")
    
    filtered = filter_results(normalized, search_request)
    
    print(f"\n✅ Số kết quả sau khi lọc: {len(filtered)}")
    if len(normalized) > 0:
        print(f"📊 Tỷ lệ lọc: {len(filtered)}/{len(normalized)} ({len(filtered)/len(normalized)*100:.1f}%)")
    
    if not filtered:
        print("\n⚠️ Không có kết quả nào phù hợp sau khi lọc!")
        print("💡 Thử mở rộng bán kính hoặc giảm yêu cầu về tags")
        return
    
    # ========================================================================
    # BƯỚC 9: RANKING - XẾP HẠNG
    # ========================================================================
    print_section("⭐ BƯỚC 9: RANKING - Xếp hạng kết quả")
    
    print(f"Đang xếp hạng {len(filtered)} kết quả...")
    print(f"Tiêu chí xếp hạng:")
    print(f"   - Khoảng cách từ trung tâm (proximity)")
    print(f"   - Số lượng tags phù hợp (tag matching)")
    print(f"   - Độ ưu tiên theo type")
    
    ranked = rank_results(filtered, search_request)
    
    print(f"\n✅ Đã xếp hạng xong!")
    
    # ========================================================================
    # BƯỚC 10: HIỂN THỊ KẾT QUẢ CUỐI CÙNG
    # ========================================================================
    print_section("🎯 BƯỚC 10: KẾT QUẢ CUỐI CÙNG - TOP RECOMMENDATIONS")
    
    print(f"Top {len(ranked)} nơi ở được đề xuất:\n")
    
    for acc in ranked:
        print(f"📍 #{acc['rank']} - {acc['name']}")
        print(f"   ├─ Loại: {acc['type']}")
        print(f"   ├─ Khoảng cách: {acc['distance']:.2f} km")
        print(f"   ├─ Điểm: {acc['score']:.2f}")
        print(f"   ├─ Tags: {', '.join(acc['tags'])}")
        print(f"   └─ Tọa độ: ({acc['location'][0]:.6f}, {acc['location'][1]:.6f})\n")
    
    # ========================================================================
    # PHÂN TÍCH CHI TIẾT THUẬT TOÁN
    # ========================================================================
    print_section("📊 PHÂN TÍCH CHI TIẾT THUẬT TOÁN SEARCH & FILTER")
    
    print("1️⃣ SEARCH ALGORITHM:")
    print("   - Phương pháp: Radius-based geospatial search")
    print("   - API sử dụng: Overpass API (OpenStreetMap)")
    print("   - Query type: Around bbox với radius động")
    print(f"   - Số kết quả tìm được: {len(osm_elements)}")
    print(f"   - Độ phức tạp: O(n) với n là số POI trong radius")
    
    print("\n2️⃣ FILTER ALGORITHM:")
    print("   - Phương pháp: Multi-criteria filtering")
    print("   - Tiêu chí: Type matching + Tag matching + Distance")
    print(f"   - Trước filter: {len(normalized)} kết quả")
    print(f"   - Sau filter: {len(filtered)} kết quả")
    print(f"   - Độ phức tạp: O(n*m) với n là số kết quả, m là số tags")
    
    print("\n3️⃣ RANKING ALGORITHM:")
    print("   - Phương pháp: Weighted scoring system")
    print("   - Trọng số:")
    print("     * Proximity (khoảng cách): Tối đa 5 điểm")
    print("     * Tag relevance: 2 điểm/tag")
    print("     * Type matching: 3 điểm bonus")
    print(f"   - Độ phức tạp: O(n log n) - Sorting")
    print(f"   - Top result score: {ranked[0]['score']:.2f}")
    
    print_section("✅ DEBUG HOÀN TẤT")
    print("Tất cả các chức năng Search & Filter đã được kiểm tra thành công!")
    print("="*80 + "\n")

if __name__ == "__main__":
    debug_search_and_filter()