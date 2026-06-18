import json
import os
import threading
import time
import uuid

_lock = threading.Lock()

def _storage_path():
    this_dir = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(this_dir)
    data_dir = os.path.join(root, "backend_data")
    os.makedirs(data_dir, exist_ok=True)
    path = os.path.join(data_dir, "store.json")
    print(f"[DATA_STORE] Storage path: {path}")
    return path

def _load():
    path = _storage_path()
    if not os.path.exists(path):
        return {"donors": [], "recipients": []}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"donors": [], "recipients": []}

def _save(data):
    path = _storage_path()
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"[DATA_STORE] Saved {len(data.get('donors', []))} donors and {len(data.get('recipients', []))} recipients to {path}")
    except Exception as e:
        print(f"[DATA_STORE] ERROR writing to {path}: {e}")

def add_donor(donor: dict):
    """Add a donor entry to the store. Returns the assigned id."""
    with _lock:
        store = _load()
        if "id" not in donor or not donor.get("id"):
            donor["id"] = f"donor-{uuid.uuid4().hex[:8]}"
        donor.setdefault("matched", False)
        donor.setdefault("qr_filename", None)
        donor.setdefault("timestamp", time.time())
        store["donors"].append(donor)
        _save(store)
        return donor["id"]

def add_recipient(recipient: dict):
    with _lock:
        store = _load()
        if "id" not in recipient or not recipient.get("id"):
            recipient["id"] = f"recipient-{uuid.uuid4().hex[:8]}"
        recipient.setdefault("matched", False)
        recipient.setdefault("matched_donor_id", None)
        recipient.setdefault("timestamp", time.time())
        store["recipients"].append(recipient)
        _save(store)
        return recipient["id"]

def get_donors():
    with _lock:
        store = _load()
        return store.get("donors", [])

def get_recipients():
    with _lock:
        store = _load()
        return store.get("recipients", [])

def update_donor(donor_id: str, updates: dict):
    with _lock:
        store = _load()
        for d in store.get("donors", []):
            if d.get("id") == donor_id:
                d.update(updates)
                _save(store)
                return True
    return False

def update_recipient(recipient_id: str, updates: dict):
    with _lock:
        store = _load()
        for r in store.get("recipients", []):
            if r.get("id") == recipient_id:
                r.update(updates)
                _save(store)
                return True
    return False

def find_matching_donors(recipient: dict):
    """Return list of donors that match basic criteria: organType and bloodGroup.

    Matching priority (as requested):
      1. Same country
      2. Same state
      3. Same city/town
      4. Nearest by Haversine distance (global)

    The function returns a list of donor dicts augmented with `priority_level` (0 best .. 3 worst)
    and `distance_km` when available.
    """
    import math
    donors = get_donors()
    matches = []

    def parse_location(place: str):
        # Split by commas and strip; expect formats like "City, State, Country" or "City,Country"
        if not place:
            return {"city": None, "state": None, "country": None}
        parts = [p.strip().lower() for p in place.split(',') if p.strip()]
        if len(parts) >= 3:
            city = parts[0]
            state = parts[1]
            country = parts[-1]
        elif len(parts) == 2:
            city = parts[0]
            state = None
            country = parts[1]
        else:
            city = parts[0]
            state = None
            country = None
        return {"city": city, "state": state, "country": country}

    # Simple geocoding lookup for common places (fallback). In production replace with geocoding API.
    geo_lookup = {
        "bengaluru": (12.9716, 77.5946),
        "bangalore": (12.9716, 77.5946),
        "kgf": (12.9570, 78.2754),
        "kerala": (10.8505, 76.2711),
        "chennai": (13.0827, 80.2707),
        "bangarpet": (12.9922, 78.1791),
        "india": (20.5937, 78.9629),
        "mumbai": (19.0760, 72.8777),
        "delhi": (28.7041, 77.1025),
        "hyderabad": (17.3850, 78.4867),
        "kolkata": (22.5726, 88.3639)
    }

    def get_latlon_from_place(place: str):
        if not place:
            return None
        pl = place.lower()
        for key, coords in geo_lookup.items():
            if key in pl:
                return coords
        return None

    def haversine(lat1, lon1, lat2, lon2):
        R = 6371.0
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)
        a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
        return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

    r_loc_parsed = parse_location(recipient.get("location", ""))
    r_coords = get_latlon_from_place(recipient.get("location", ""))

    for d in donors:
        if d.get("matched"):
            continue
        if d.get("organType") != recipient.get("organType") or d.get("bloodGroup") != recipient.get("bloodGroup"):
            continue

        d_loc_parsed = parse_location(d.get("location", ""))
        d_coords = get_latlon_from_place(d.get("location", ""))

        # Determine priority level
        # 0 = same country, 1 = same state, 2 = same city/town, 3 = global (nearest)
        priority = 3
        distance_km = None

        if r_loc_parsed.get("country") and d_loc_parsed.get("country") and r_loc_parsed.get("country") == d_loc_parsed.get("country"):
            priority = 0
        elif r_loc_parsed.get("state") and d_loc_parsed.get("state") and r_loc_parsed.get("state") == d_loc_parsed.get("state"):
            priority = 1
        elif r_loc_parsed.get("city") and d_loc_parsed.get("city") and r_loc_parsed.get("city") == d_loc_parsed.get("city"):
            priority = 2
        else:
            # fallback: compute distance if possible
            if r_coords and d_coords:
                try:
                    distance_km = haversine(r_coords[0], r_coords[1], d_coords[0], d_coords[1])
                except Exception:
                    distance_km = None

        matches.append({**d, "priority_level": priority, "distance_km": distance_km})

    # Sort by priority_level ascending (0 best). For same level, sort by distance if available.
    def sort_key(item):
        dist = item.get("distance_km")
        return (item.get("priority_level", 3), dist if dist is not None else float('inf'))

    matches.sort(key=sort_key)
    return matches
