"""Fresh, bounded queries of Philadelphia's public closure-permit feed."""
from datetime import date, datetime, time, timedelta, timezone
import math
import re
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
from intent_matching import normalize

LOCAL = ZoneInfo("America/New_York")
BASE = "https://services.arcgis.com/fLeGjb7u4uXqeF9q/arcgis/rest/services/"
LAYER = BASE + "StreetSmartPHL/FeatureServer/1"
STREETS = BASE + "Street_Centerline/FeatureServer/0"
RADIUS_METERS = 402.336  # One quarter mile; straight-line distance, not route distance.
PAGE_SIZE = 200
MAX_RECORDS = 1000
DISPLAY_LIMIT = 20


def date_window(message="", start=None, end=None, now=None):
    today = (now or datetime.now(LOCAL)).astimezone(LOCAL).date()
    phrase = normalize(message)
    if start is None and end is None:
        explicit = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", message)
        if explicit:
            start, end = explicit[0], explicit[-1]
        elif re.search(r'\b(esta manana|hoy por la manana)\b', phrase):
            start = end = today.isoformat()
        elif re.search(r'\b(tomorrow|manana)\b', phrase):
            start = end = (today + timedelta(days=1)).isoformat()
        elif re.search(r'\b(weekend|fin de semana)\b', phrase):
            # On Sunday, show the remaining day of the current weekend.
            saturday = today + timedelta(days=(5 - today.weekday()) % 7)
            first = today if today.weekday() == 6 else saturday
            last = first if today.weekday() == 6 else saturday + timedelta(days=1)
            if re.search(r'\b(next|proximo)\b', phrase):
                first = saturday
                if today.weekday() == 5:
                    first += timedelta(days=7)
                last = first + timedelta(days=1)
            start, end = first.isoformat(), last.isoformat()
        elif re.search(r'\b(next week|proxima semana|semana que viene)\b', phrase):
            first = today + timedelta(days=7 - today.weekday())
            start, end = first.isoformat(), (first + timedelta(days=6)).isoformat()
        elif re.search(r"\b(week|7 days|seven days|semana)\b", phrase):
            start, end = today.isoformat(), (today + timedelta(days=6)).isoformat()
        else:
            start = end = today.isoformat()
    try:
        first = date.fromisoformat(start)
        last = date.fromisoformat(end)
    except (ValueError, TypeError):
        raise ValueError("Choose valid start and end dates in YYYY-MM-DD format.") from None
    if not 0 <= (last - first).days <= 30:
        raise ValueError("Choose an end date on or after the start date, with a range of at most 31 days.")
    start_utc = datetime.combine(first, time.min, LOCAL).astimezone(timezone.utc)
    end_utc = datetime.combine(last + timedelta(days=1), time.min, LOCAL).astimezone(timezone.utc)
    return first, last, start_utc, end_utc


def timestamp(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return datetime.fromtimestamp(value / 1000, timezone.utc)
    except (ValueError, OverflowError, OSError):
        return None


def iso(value):
    return value.isoformat(timespec="seconds") if value else None


def permit_url(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = urlsplit(value)
    except ValueError:
        return None
    return value if parsed.scheme == "https" and parsed.hostname == "stsweb.phila.gov" and not parsed.username and not parsed.password else None


def distance_meters(geometry, x, y):
    """Approximate distance to a nearby line, only used to order results."""
    best = float("inf")
    scale_x = 111320 * math.cos(math.radians(y))
    for path in geometry.get("paths", []):
        for a, b in zip(path, path[1:]):
            ax, ay = (a[0] - x) * scale_x, (a[1] - y) * 111320
            bx, by = (b[0] - x) * scale_x, (b[1] - y) * 111320
            dx, dy = bx - ax, by - ay
            t = max(0, min(1, -(ax * dx + ay * dy) / (dx * dx + dy * dy))) if dx or dy else 0
            best = min(best, math.hypot(ax + t * dx, ay + t * dy))
    return best


def street_labels(get_json, segments):
    labels = {}
    ids = sorted({value for value in segments if isinstance(value, int) and not isinstance(value, bool)})
    for offset in range(0, len(ids), 100):
        result = get_json(STREETS + "/query", {
            "f": "json", "where": "seg_id IN (" + ",".join(map(str, ids[offset:offset + 100])) + ")",
            "outFields": "seg_id,stname,l_f_add,l_t_add,r_f_add,r_t_add", "returnGeometry": "false",
        })
        for feature in result.get("features", []):
            attrs = feature["attributes"]
            name = str(attrs.get("stname") or "").strip()
            numbers = [attrs.get(key) for key in ("l_f_add", "l_t_add", "r_f_add", "r_t_add")]
            numbers = [n for n in numbers if isinstance(n, int) and n > 0]
            if name:
                labels[attrs["seg_id"]] = f"{name} · {min(numbers)}–{max(numbers)}" if numbers else name
    return labels


def lookup(get_json, x, y, message="", start=None, end=None, include_sidewalks=False, now=None):
    first, last, start_utc, end_utc = date_window(message, start, end, now)
    result = {"status": "ok", "date_start": first.isoformat(), "date_end": last.isoformat(),
              "include_sidewalks": bool(include_sidewalks), "radius_miles": 0.25,
              "records": [], "undated": [], "truncated": False, "source_updated_at": None,
              "checked_at": iso(datetime.now(timezone.utc)), "street_names_unavailable": False}
    def sql(dt):
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    where = (f"(EffectiveDate < TIMESTAMP '{sql(end_utc)}' OR EffectiveDate IS NULL) "
             f"AND (ExpirationDate >= TIMESTAMP '{sql(start_utc)}' OR ExpirationDate IS NULL)")
    if not include_sidewalks:
        where += " AND OccupancyType IN ('Full Street Closure','Partial Street Closure')"
    features = []
    try:
        for offset in range(0, MAX_RECORDS, PAGE_SIZE):
            page = get_json(LAYER + "/query", {
                "f": "json", "where": where, "geometry": f"{x},{y}", "geometryType": "esriGeometryPoint",
                "inSR": 4326, "outSR": 4326, "distance": RADIUS_METERS, "units": "esriSRUnit_Meter",
                "spatialRel": "esriSpatialRelIntersects", "outFields": "OBJECTID,PermitType,OccupancyType,PermitNumber,EffectiveDate,ExpirationDate,Purpose,Status,SEG_ID,PermitURL",
                "returnGeometry": "true", "orderByFields": "OBJECTID ASC",
                "resultOffset": offset, "resultRecordCount": PAGE_SIZE,
            })
            if not isinstance(page.get("features"), list):
                raise ValueError("Missing closure records")
            features.extend(page["features"])
            if not page.get("exceededTransferLimit"):
                break
            if not page["features"]:
                raise ValueError("Incomplete closure response")
        else:
            result["truncated"] = True
    except Exception:
        result["status"] = "unavailable"
        return result
    # Metadata failure must not discard a successful records query.
    try:
        metadata = get_json(LAYER, {"f": "json"})
        result["source_updated_at"] = iso(timestamp(metadata.get("editingInfo", {}).get("dataLastEditDate")))
    except Exception:
        pass
    try:
        labels = street_labels(get_json, [f.get("attributes", {}).get("SEG_ID") for f in features])
    except Exception:
        labels = {}
        result["street_names_unavailable"] = True
    grouped = {}
    for feature in features:
        attrs = feature.get("attributes", {})
        status = str(attrs.get("Status") or "Not supplied").strip()
        if status.lower() in {"cancelled", "canceled", "expired", "denied", "void", "withdrawn"}:
            continue
        kind = str(attrs.get("OccupancyType") or "Closure type not supplied").strip()
        if not include_sidewalks and kind not in {"Full Street Closure", "Partial Street Closure"}:
            continue
        begins, ends = timestamp(attrs.get("EffectiveDate")), timestamp(attrs.get("ExpirationDate"))
        if (begins and begins >= end_utc) or (ends and ends < start_utc):
            continue
        dated = bool(begins and ends and begins <= ends)
        number = str(attrs.get("PermitNumber") or "Not supplied").strip()
        # One permit may affect multiple road segments. Keep those together.
        key = (number if number != "Not supplied" else attrs.get("OBJECTID"), kind, iso(begins), iso(ends))
        segment = attrs.get("SEG_ID")
        street = labels.get(segment, f"Street segment {segment} (name unavailable)" if segment is not None else "Street name unavailable")
        distance = distance_meters(feature.get("geometry") or {}, x, y)
        if key not in grouped:
            grouped[key] = {"permit_number": number, "closure_type": kind, "permit_type": str(attrs.get("PermitType") or "Not supplied").strip(),
                "purpose": str(attrs.get("Purpose") or "Purpose not supplied").strip(), "published_status": status,
                "starts_at": iso(begins), "ends_at": iso(ends), "dates_verified": dated,
                "streets": [], "permit_url": permit_url(attrs.get("PermitURL")), "distance_meters": None if not math.isfinite(distance) else round(distance)}
        record = grouped[key]
        if street not in record["streets"]:
            record["streets"].append(street)
        if math.isfinite(distance):
            record["distance_meters"] = min(record["distance_meters"] if record["distance_meters"] is not None else distance, round(distance))
    records = sorted(grouped.values(), key=lambda r: (r["distance_meters"] if r["distance_meters"] is not None else float("inf"), r["permit_number"]))
    dated = [r for r in records if r["dates_verified"]]
    undated = [r for r in records if not r["dates_verified"]]
    result.update({"matched_count": len(dated), "undated_count": len(undated),
                   "records": dated[:DISPLAY_LIMIT], "undated": undated[:5]})
    return result
