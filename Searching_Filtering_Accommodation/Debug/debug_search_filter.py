#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Debug helper: Focus on SEARCH & FILTER with optional Overpass -> Nominatim fallback.

Usage (mock):
  python debug_search_filter.py --input "da lat"

Usage (live Overpass + fallback):
  python debug_search_filter.py --live --input "đà lạt" --radius 15000 --type "Homestay" --budget "Rẻ"

Optional:
  DEBUG_MODE=live python debug_search_filter.py --input "nha trang" --radius 12000

Features:
 - Auto finds project root containing 'src'
 - Live mode: tries Overpass servers (logs each attempt)
 - On total failure: calls Nominatim fallback (simple POI search)
 - Adjustable radius via --radius
"""

import os
import sys
import json
import time
import argparse
from typing import List, Dict, Optional, Tuple

# --------------------------------------------------
# Locate project root containing src/
# --------------------------------------------------
def find_src_root(max_levels: int = 8) -> Optional[str]:
    cur = os.path.abspath(os.path.dirname(__file__))
    for _ in range(max_levels):
        candidate = os.path.join(cur, "src", "input_processing.py")
        if os.path.isfile(candidate):
            return cur
        # also check if inside beach-accommodation-finder subfolder
        nested = os.path.join(cur, "beach-accommodation-finder", "src", "input_processing.py")
        if os.path.isfile(nested):
            return os.path.join(cur, "beach-accommodation-finder")
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return None

root = find_src_root()
if root and root not in sys.path:
    sys.path.insert(0, root)
    print(f"[PATH] Added project root to sys.path: {root}")
else:
    print("[PATH WARNING] Could not auto-detect src/ structure. Imports may fail.")

# --------------------------------------------------
# Imports
# --------------------------------------------------
try:
    from src.input_processing import (
        normalize_filters,
        build_search_request,
        validate_and_geocode,
        clean_location_input
    )
    from src.backend_execution import (
        search_accommodations,
        search_accommodations_nominatim_fallback,
        normalize_osm_data,
        filter_results
    )
    from src.utils import format_distance
except Exception as e:
    print("[IMPORT ERROR]", e)
    raise

# --------------------------------------------------
# Helpers
# --------------------------------------------------
def build_search_request_manual(cleaned_name: str,
                                geo_data: Dict,
                                filters: Dict,
                                radius: int) -> Dict:
    return {
        'location_name': geo_data.get('name', cleaned_name),
        'lat': geo_data['lat'],
        'lon': geo_data['lon'],
        'budget': filters['budget'],
        'type': filters['type'],
        'tags': filters['tags'],
        'radius': radius,
        'max_results': 50
    }

def run_overpass(search_request: Dict) -> Tuple[List, Optional[str], Dict]:
    """
    Calls search_accommodations; returns (elements, error, diagnostics)
    diagnostics: { 'attempts': [ {server, status, error, duration} ], 'total_time': float }
    """
    # We replicate internal logic by temporarily timing calls.
    attempts_log = []
    start_total = time.time()

    # Because search_accommodations already loops internally,
    # we just call it once; but we cannot see per-attempt details
    # => For richer logging, you'd instrument backend_execution.py.
    # Here we just call and treat overall fail as single entry.
    elements, err = search_accommodations(search_request)
    duration = time.time() - start_total
    attempts_log.append({
        "server": "internal_loop (multiple)",
        "status": "OK" if elements else "FAIL",
        "error": err,
        "duration_sec": round(duration, 2)
    })
    diagnostics = {
        "attempts": attempts_log,
        "total_time": round(duration, 2)
    }
    return elements or [], err, diagnostics

def run_nominatim_fallback(search_request: Dict) -> Tuple[List, Optional[str]]:
    return search_accommodations_nominatim_fallback(search_request)

def normalize(elements: List[Dict]) -> List[Dict]:
    try:
        return normalize_osm_data(elements)
    except Exception as e:
        print("[NORMALIZE ERROR]", e)
        return []

def do_filter(accs: List[Dict], search_request: Dict) -> List[Dict]:
    try:
        return filter_results(accs, search_request)
    except Exception as e:
        print("[FILTER ERROR]", e)
        return []

# --------------------------------------------------
# Main demo flow
# --------------------------------------------------
def demo_flow(raw_input: str,
              budget: str,
              acc_type: str,
              ambiance: str,
              radius: int,
              live: bool):
    print("\n=== DEMO: SEARCH & FILTER (FOCUS) ===")
    print(f"[INPUT] raw='{raw_input}' budget='{budget}' type='{acc_type}' ambiance='{ambiance}' radius={radius}m live={live}")

    # 1. Clean input (optional)
    cleaned = raw_input
    if live and os.getenv("GEMINI_API_KEY"):
        try:
            cleaned_res, err = clean_location_input(raw_input, os.getenv("GEMINI_API_KEY"))
            if cleaned_res and not err:
                cleaned = cleaned_res
                print(f"[CLEAN] Gemini cleaned -> '{cleaned}'")
            else:
                print("[CLEAN] Gemini error or empty; keep raw input")
        except Exception as e:
            print("[CLEAN ERROR]", e)
    else:
        print("[CLEAN] Skip AI cleaning (mock or no key)")

    # 2. Geocode
    geo_data = None
    if live:
        try:
            geo_data, ge_err = validate_and_geocode(cleaned)
            if geo_data:
                print(f"[GEOCODE] Found: {geo_data['name']} (lat={geo_data['lat']}, lon={geo_data['lon']})")
            else:
                print(f"[GEOCODE] No result: {ge_err}")
        except Exception as e:
            print("[GEOCODE ERROR]", e)

    if not geo_data:
        # Mock fallback center (Đà Lạt / Cà Mau sẽ khác, đây chỉ là ví dụ)
        defaults = {
            "đà lạt": (11.9404, 108.4589),
            "da lat": (11.9404, 108.4589),
            "cà mau": (9.1766, 105.1524),
            "ca mau": (9.1766, 105.1524),
            "nha trang": (12.2388, 109.1967)
        }
        key = cleaned.lower()
        latlon = defaults.get(key, (10.3428, 107.0839))
        geo_data = {
            "name": cleaned,
            "lat": latlon[0],
            "lon": latlon[1],
            "type": "city",
            "importance": 0.5
        }
        print(f"[GEOCODE MOCK] Using fallback center: {geo_data}")

    # 3. Normalize filters
    filters = normalize_filters(budget, acc_type, ambiance)
    print(f"[FILTER NORMALIZE] => {filters}")

    # 4. Build search_request (override radius)
    search_request = build_search_request_manual(cleaned, geo_data, filters, radius)
    print(f"[SEARCH REQUEST] => {json.dumps(search_request, ensure_ascii=False)}")

    # 5. Overpass search
    elements, err, diag = run_overpass(search_request) if live else (generate_mock_elements(search_request), None, {"attempts": [], "total_time": 0})
    if live:
        print(f"[OVERPASS DIAGNOSTICS] total_time={diag['total_time']}s")
        for a in diag["attempts"]:
            print(f"  - attempt: server={a['server']} status={a['status']} duration={a['duration_sec']}s error={a['error']}")
    print(f"[RAW ELEMENTS] count={len(elements)}")
    if not elements and live:
        print("[INFO] Overpass failed or empty → trying Nominatim fallback...")
        fallback_elements, fb_err = run_nominatim_fallback(search_request)
        if fallback_elements:
            print(f"[FALLBACK NOMINATIM] count={len(fallback_elements)}")
            elements = fallback_elements
        else:
            print(f"[FALLBACK ERROR] {fb_err}")
            print("[STOP] No data from Overpass or Nominatim.")
            return

    # Print each raw element (compact)
    for i, el in enumerate(elements, 1):
        print(json.dumps({
            "raw_idx": i,
            "id": el.get("id"),
            "type": el.get("type"),
            "lat": el.get("lat"),
            "lon": el.get("lon"),
            "name": el.get("tags", {}).get("name", "Unnamed"),
            "tourism": el.get("tags", {}).get("tourism")
        }, ensure_ascii=False))

    # 6. Normalize
    accs = normalize(elements)
    print(f"[NORMALIZED] count={len(accs)}")
    for i, a in enumerate(accs, 1):
        print(json.dumps({
            "norm_idx": i,
            "id": a["id"],
            "name": a["name"],
            "type": a["type"],
            "tags": a["tags"],
            "lat": a["location"][0],
            "lon": a["location"][1]
        }, ensure_ascii=False))

    # 7. Filter
    filtered = do_filter(accs, search_request)
    print(f"[FILTERED] count={len(filtered)}")
    for i, a in enumerate(filtered, 1):
        print(json.dumps({
            "flt_idx": i,
            "name": a["name"],
            "type": a["type"],
            "distance_km": round(a["distance"], 3),
            "distance_display": format_distance(a["distance"]),
            "tags": a["tags"]
        }, ensure_ascii=False))

    print("\n=== DONE (SEARCH & FILTER) ===")

def generate_mock_elements(search_request: Dict) -> List[Dict]:
    lat = search_request['lat']
    lon = search_request['lon']
    return [
        {'id': 1, 'type': 'node', 'lat': lat + 0.003, 'lon': lon + 0.002, 'tags': {'name': 'Homestay Blue', 'tourism': 'guest_house'}},
        {'id': 2, 'type': 'node', 'lat': lat + 0.012, 'lon': lon - 0.005, 'tags': {'name': 'Resort Paradise', 'tourism': 'resort'}},
        {'id': 3, 'type': 'node', 'lat': lat + 0.04,  'lon': lon,        'tags': {'name': 'Guest House Peaceful', 'tourism': 'guest_house'}},
        {'id': 4, 'type': 'node', 'lat': lat + 0.06,  'lon': lon,        'tags': {'name': 'Far Hotel', 'tourism': 'hotel'}},
        {'id': 5, 'type': 'node', 'lat': lat - 0.002, 'lon': lon - 0.003, 'tags': {'tourism': 'apartment'}}
    ]

# --------------------------------------------------
# CLI
# --------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Debug Search & Filter (live or mock)")
    parser.add_argument("--live", action="store_true", help="Use live Overpass/Nominatim")
    parser.add_argument("--input", type=str, default="đà lạt", help="Raw location input")
    parser.add_argument("--budget", type=str, default="Rẻ")
    parser.add_argument("--type", type=str, default="Homestay")
    parser.add_argument("--ambiance", type=str, default="gần biển, yên tĩnh")
    parser.add_argument("--radius", type=int, default=5000, help="Search radius in meters")
    args = parser.parse_args()

    live_mode = args.live or os.getenv("DEBUG_MODE", "").lower() == "live"
    demo_flow(raw_input=args.input,
              budget=args.budget,
              acc_type=args.type,
              ambiance=args.ambiance,
              radius=args.radius,
              live=live_mode)