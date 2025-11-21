"""
Debug helper: focused on SEARCH and FILTER steps.

This version robustly locates the project source directory by walking
up from the script location to find a folder that contains the expected
module `src/input_processing.py` (or a `beach-accommodation-finder/src` path).
It then inserts that parent to sys.path so imports work regardless of CWD.

Usage:
  # mock mode (default, no network)
  python debug_search_filter.py

  # live mode (use real Overpass/Nominatim calls) - network required
  DEBUG_MODE=live python debug_search_filter.py
  # or
  python debug_search_filter.py --live
"""
import os
import sys
import json
import time
from pprint import pformat

# ---------------------------
# Robust project root discovery
# ---------------------------
def find_and_add_src_to_path(max_levels=6):
    """
    Walk upwards from this file directory up to `max_levels` parents,
    looking for:
      - a directory that contains 'src/input_processing.py', OR
      - a directory that contains 'beach-accommodation-finder/src'
    If found, insert that directory (the one that contains 'src') into sys.path
    and return the path added. If not found, return None.
    """
    current = os.path.abspath(os.path.dirname(__file__))
    for _ in range(max_levels + 1):
        # Candidate: current/src
        candidate_src = os.path.join(current, "src")
        candidate_beach = os.path.join(current, "beach-accommodation-finder", "src")
        # Check for expected module file
        if os.path.isdir(candidate_src) and os.path.isfile(os.path.join(candidate_src, "input_processing.py")):
            if current not in sys.path:
                sys.path.insert(0, current)
            return current
        if os.path.isdir(candidate_beach) and os.path.isfile(os.path.join(candidate_beach, "input_processing.py")):
            parent = os.path.join(current, "beach-accommodation-finder")
            if parent not in sys.path:
                sys.path.insert(0, parent)
            return parent
        # move up one directory
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    return None

added = find_and_add_src_to_path()
if added:
    print(f"[DEBUG] Added to sys.path: {added}")
else:
    print("[WARNING] Could not automatically locate 'src/input_processing.py' in parent folders.")
    print("If imports still fail, run the script from the repository root or set PYTHONPATH.")
    print("Current working directory:", os.getcwd())
    print("Current sys.path (first 6 entries):")
    for p in sys.path[:6]:
        print("  ", p)

# ---------------------------
# Now attempt imports
# ---------------------------
try:
    from src.input_processing import normalize_filters, build_search_request, validate_and_geocode, clean_location_input
    from src.backend_execution import search_accommodations, normalize_osm_data, filter_results
    from src.utils import format_distance
except Exception as e:
    print("\nERROR importing project modules after attempting to fix sys.path.")
    print("Exception:", e)
    print("Hint: make sure this repository has a 'src' folder containing input_processing.py, or run this script from repository root.")
    raise

# ---------------------------
# Demo / Mock data defaults
# ---------------------------
DEFAULT_RAW_INPUT = "vung tau"
DEFAULT_BUDGET = "Rẻ"
DEFAULT_TYPE = "Homestay"
DEFAULT_AMBIANCE = "gần biển, yên tĩnh"

def build_search_request_from_inputs(cleaned_name, geo_data, budget, acc_type, ambiance):
    """Builds search_request dict consistent with app.py/build_search_request"""
    filters = normalize_filters(budget, acc_type, ambiance)
    search_request = {
        'location_name': geo_data.get('name', cleaned_name) if geo_data else cleaned_name,
        'lat': geo_data.get('lat') if geo_data else 0.0,
        'lon': geo_data.get('lon') if geo_data else 0.0,
        'budget': filters.get('budget'),
        'type': filters.get('type'),
        'tags': filters.get('tags'),
        'radius': 5000,
        'max_results': 10
    }
    return search_request

def run_search(search_request, live=False):
    """
    Run search step. If live=False returns mocked OSM-like elements.
    Returns (elements_list, error_message)
    Also prints each raw element line-by-line.
    """
    print("\n--- SEARCH STEP ---")
    print(f"Search request: location={search_request['location_name']}, lat={search_request['lat']}, lon={search_request['lon']}, type={search_request['type']}, tags={search_request['tags']}, radius={search_request['radius']}")
    if live:
        print("Mode: LIVE - calling search_accommodations (Overpass)")
        elements, err = search_accommodations(search_request)
        if err:
            print(f"[SEARCH ERROR] {err}")
        if not elements:
            print("[SEARCH] No elements returned from Overpass.")
            return [], err
        print(f"[SEARCH] Raw elements returned: {len(elements)}")
        for i, el in enumerate(elements, 1):
            summary = {
                'idx': i,
                'id': el.get('id'),
                'type': el.get('type'),
                'lat': el.get('lat'),
                'lon': el.get('lon'),
                'name': el.get('tags', {}).get('name')
            }
            print(json.dumps(summary, ensure_ascii=False))
        return elements, None
    else:
        print("Mode: MOCK - generating sample OSM-like elements")
        lat = search_request['lat'] or 10.3428
        lon = search_request['lon'] or 107.0839
        elements = [
            {'id': 101, 'type': 'node', 'lat': lat + 0.003, 'lon': lon + 0.002, 'tags': {'name': 'Homestay Blue', 'tourism': 'guest_house', 'amenity': 'lodging'}},
            {'id': 102, 'type': 'node', 'lat': lat + 0.012, 'lon': lon - 0.005, 'tags': {'name': 'Resort Paradise', 'tourism': 'resort', 'building': 'resort'}},
            {'id': 103, 'type': 'node', 'lat': lat + 0.04,  'lon': lon,       'tags': {'name': 'Guest House Peaceful', 'tourism': 'guest_house', 'amenity': 'hotel'}},
            {'id': 104, 'type': 'node', 'lat': lat + 0.06,  'lon': lon,       'tags': {'name': 'Far Hotel', 'tourism': 'hotel'}},  # outside radius
            {'id': 105, 'type': 'node', 'lat': lat - 0.002, 'lon': lon - 0.003, 'tags': {'tourism': 'apartment'}}  # unnamed
        ]
        print(f"[SEARCH MOCK] Raw elements (count={len(elements)}):")
        for i, el in enumerate(elements, 1):
            summary = {
                'idx': i,
                'id': el.get('id'),
                'type': el.get('type'),
                'lat': el.get('lat'),
                'lon': el.get('lon'),
                'name': el.get('tags', {}).get('name', 'Unnamed')
            }
            print(json.dumps(summary, ensure_ascii=False))
        return elements, None

def normalize_results(osm_elements):
    """Call normalize_osm_data and print each normalized accommodation one per line."""
    print("\n--- NORMALIZE STEP ---")
    try:
        accs = normalize_osm_data(osm_elements)
    except Exception as e:
        print(f"[NORMALIZE ERROR] {e}")
        accs = []
    print(f"[NORMALIZE] Normalized accommodations (count={len(accs)}):")
    for i, a in enumerate(accs, 1):
        line = {
            'idx': i,
            'id': a.get('id'),
            'name': a.get('name'),
            'type': a.get('type'),
            'location': a.get('location'),
            'tags': a.get('tags')
        }
        print(json.dumps(line, ensure_ascii=False))
    return accs

def run_filter(normalized_accommodations, search_request):
    """Run filter_results and print each filtered result one per line (with distance)."""
    print("\n--- FILTER STEP ---")
    try:
        filtered = filter_results(normalized_accommodations, search_request)
    except Exception as e:
        print(f"[FILTER ERROR] {e}")
        filtered = []
    print(f"[FILTER] Items after filter (count={len(filtered)}):")
    for i, a in enumerate(filtered, 1):
        line = {
            'rank_candidate_idx': i,
            'id': a.get('id'),
            'name': a.get('name'),
            'type': a.get('type'),
            'distance_km': round(a.get('distance', 0), 3),
            'distance_display': format_distance(a.get('distance', 0)),
            'tags': a.get('tags')
        }
        print(json.dumps(line, ensure_ascii=False))
    return filtered

def demo_flow(raw_input=DEFAULT_RAW_INPUT, budget=DEFAULT_BUDGET, acc_type=DEFAULT_TYPE, ambiance=DEFAULT_AMBIANCE, live=False):
    """
    Full focused flow: clean (mocked if not live), geocode (mocked if not live),
    build request, run_search, normalize, run_filter.
    """
    print("\n=== DEMO: SEARCH & FILTER FLOW ===")
    print(f"Inputs: raw_input='{raw_input}', budget='{budget}', type='{acc_type}', ambiance='{ambiance}'")
    # Clean location (mocked unless live and GEMINI configured)
    cleaned = raw_input
    if live:
        try:
            if 'GEMINI_API_KEY' in os.environ:
                cleaned_res, err = clean_location_input(raw_input, os.environ.get('GEMINI_API_KEY'))
                if cleaned_res and not err:
                    cleaned = cleaned_res
                    print(f"[CLEAN] Gemini cleaned -> {cleaned}")
                else:
                    print("[CLEAN] Gemini returned error or empty, using raw input")
            else:
                print("[CLEAN] GEMINI_API_KEY not set -> skipping AI cleaning")
        except Exception as e:
            print(f"[CLEAN ERROR] {e} -> using raw input")

    # Geocode (mocked unless live)
    geo_data = None
    if live:
        try:
            geo_data, ge_err = validate_and_geocode(cleaned)
            if geo_data:
                print(f"[GEOCODE] Found: {geo_data.get('name')} lat={geo_data.get('lat')} lon={geo_data.get('lon')}")
            else:
                print(f"[GEOCODE] No geocode result: {ge_err}")
        except Exception as e:
            print(f"[GEOCODE ERROR] {e}")
            geo_data = None

    if not geo_data:
        geo_data = {'name': cleaned, 'lat': 10.3428, 'lon': 107.0839, 'type': 'city', 'importance': 0.8}
        print(f"[GEOCODE MOCK] Using: {geo_data}")

    # Build request
    search_request = build_search_request_from_inputs(cleaned, geo_data, budget, acc_type, ambiance)

    # Search
    elements, err = run_search(search_request, live=live)
    if not elements:
        print("[DEMO] Search returned no elements. Exiting demo.")
        return

    # Normalize
    normalized = normalize_results(elements)
    if not normalized:
        print("[DEMO] No normalized accommodations. Exiting demo.")
        return

    # Filter
    filtered = run_filter(normalized, search_request)
    print("\n=== DEMO COMPLETE ===")
    return {
        'search_request': search_request,
        'raw_elements': elements,
        'normalized': normalized,
        'filtered': filtered
    }

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Debug Search & Filter")
    parser.add_argument("--live", action="store_true", help="Run in live mode (call Overpass/Nominatim). Default: mock")
    parser.add_argument("--input", type=str, default=DEFAULT_RAW_INPUT, help="Raw location input")
    parser.add_argument("--budget", type=str, default=DEFAULT_BUDGET, help="Budget input")
    parser.add_argument("--type", type=str, default=DEFAULT_TYPE, help="Accommodation type input")
    parser.add_argument("--ambiance", type=str, default=DEFAULT_AMBIANCE, help="Ambiance input")
    args = parser.parse_args()

    live_mode = args.live or (os.getenv("DEBUG_MODE", "").lower() == "live")
    demo_flow(raw_input=args.input, budget=args.budget, acc_type=args.type, ambiance=args.ambiance, live=live_mode)