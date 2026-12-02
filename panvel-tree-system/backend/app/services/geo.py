import math, os, uuid
from PIL import Image

ALLOWED_EXT = {".jpg", ".jpeg", ".png"}
ALLOWED_FORMATS = {"JPEG", "PNG"}


class GeoError(ValueError):
    pass


def haversine_m(lat1, lon1, lat2, lon2) -> float:
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def _deg(v):
    d, m, s = (float(x) for x in v)
    return d + m / 60 + s / 3600


def read_exif_gps(path):
    """Returns (lat, lon) from EXIF GPS IFD or None."""
    try:
        with Image.open(path) as img:
            gps = img.getexif().get_ifd(0x8825)
    except Exception:
        return None
    if not gps or 2 not in gps or 4 not in gps:
        return None
    try:
        lat, lon = _deg(gps[2]), _deg(gps[4])
    except Exception:
        return None
    if str(gps.get(1, "N")).upper().startswith("S"):
        lat = -lat
    if str(gps.get(3, "E")).upper().startswith("W"):
        lon = -lon
    return lat, lon


def validate_image(path):
    try:
        with Image.open(path) as img:
            if img.format not in ALLOWED_FORMATS:
                raise GeoError("Only JPEG or PNG photos are allowed")
            img.verify()
    except GeoError:
        raise
    except Exception:
        raise GeoError("File is not a valid image")


def resolve_gps(path, lat=None, lon=None, captured_live=False):
    """EXIF first; otherwise browser/device location ONLY if the photo was taken live."""
    g = read_exif_gps(path)
    if g:
        return g[0], g[1], "EXIF"
    if captured_live and lat is not None and lon is not None:
        return float(lat), float(lon), "DEVICE"
    raise GeoError("Photo has no GPS. Enable location tagging on the camera or capture the photo live in the app.")


def check_distance(lat, lon, ref_lat, ref_lon, max_m):
    d = haversine_m(lat, lon, ref_lat, ref_lon)
    if d > max_m:
        raise GeoError(f"Photo location is {d:.0f} m from the required spot (limit {max_m:.0f} m)")
    return d
