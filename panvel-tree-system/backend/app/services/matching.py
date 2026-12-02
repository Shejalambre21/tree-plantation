"""Transparent rule-based species matching (no AI). Rules are documented in README.md.

score = points earned / points available * 100, where a criterion is only 'available'
if BOTH the site and the species have data for it (missing data is never silently scored).
"""
from dataclasses import dataclass
from .parsing import soil_tokens

WEIGHTS = {"soil": 25, "ph": 25, "rainfall": 20, "sunlight": 15, "temperature": 15}
TOLERANCE = {"ph": 0.5, "rainfall": 300.0, "temperature": 3.0}   # 'near miss' = half points


@dataclass
class SiteProfile:
    ph: float | None
    soil_type: str | None
    sunlight: str | None        # FULL | PARTIAL
    rainfall_mm: float | None
    temp_c: float | None


def _range_fraction(value, lo, hi, tol):
    if value is None or lo is None or hi is None:
        return None, None
    if lo <= value <= hi:
        return 1.0, "inside"
    gap = lo - value if value < lo else value - hi
    return (0.5, "near") if gap <= tol else (0.0, "outside")


def _sun_fraction(site, sp):
    if not site or not sp:
        return None
    if sp == "BOTH":
        return 1.0
    if site == sp:
        return 1.0
    return 0.4      # one step off (e.g. full-sun species on partial-shade site)


def score_species(sp, site: SiteProfile) -> dict:
    earned, avail = 0.0, 0.0
    good, near, bad, skipped = [], [], [], []

    def add(key, frac, label, detail):
        nonlocal earned, avail
        if frac is None:
            skipped.append(f"{label} not scored (no data)")
            return
        avail += WEIGHTS[key]
        earned += WEIGHTS[key] * frac
        (good if frac == 1 else near if frac > 0 else bad).append(f"{label}: {detail}")

    # soil type
    site_soil = set(soil_tokens(site.soil_type)) if site.soil_type else set()
    sp_soil = set(sp.soil_tokens or [])
    if site_soil and sp_soil:
        hit = site_soil & sp_soil
        add("soil", 1.0 if hit else 0.0, "soil type",
            f"site {'/'.join(sorted(site_soil))} vs species {'/'.join(sorted(sp_soil))}")
    else:
        add("soil", None, "soil type", "")

    f, w = _range_fraction(site.ph, sp.ph_min, sp.ph_max, TOLERANCE["ph"])
    add("ph", f, "soil pH", f"{site.ph} vs {sp.ph_min}-{sp.ph_max} ({w})")
    f, w = _range_fraction(site.rainfall_mm, sp.rain_min, sp.rain_max, TOLERANCE["rainfall"])
    add("rainfall", f, "rainfall", f"{site.rainfall_mm:.0f} mm vs {sp.rain_min:.0f}-{sp.rain_max:.0f} ({w})"
        if f is not None else "")
    f, w = _range_fraction(site.temp_c, sp.temp_min, sp.temp_max, TOLERANCE["temperature"])
    add("temperature", f, "temperature", f"{site.temp_c} C vs {sp.temp_min}-{sp.temp_max} ({w})"
        if f is not None else "")
    add("sunlight", _sun_fraction(site.sunlight, sp.sunlight), "sunlight",
        f"site {site.sunlight} vs species {sp.sunlight}")

    score = round(earned / avail * 100, 1) if avail else 0.0
    parts = []
    if good: parts.append("Matches " + "; ".join(good))
    if near: parts.append("Near-miss " + "; ".join(near))
    if bad:  parts.append("Mismatch " + "; ".join(bad))
    return {"score": score, "reason": ". ".join(parts) or "Insufficient data",
            "matched": len(good), "mismatched": len(bad), "not_scored": skipped}


def rank_species(species, site: SiteProfile, tree_type: str | None = None,
                 limit: int = 20, min_score: float = 40.0) -> list:
    out = []
    for sp in species:
        if tree_type and tree_type.lower() not in (sp.tree_type or "").lower():
            continue
        r = score_species(sp, site)
        if r["score"] < min_score:
            continue
        out.append({"species_id": getattr(sp, "id", None), "local_name": sp.local_name,
                    "scientific_name": sp.scientific_name, "tree_type": sp.tree_type, **r})
    out.sort(key=lambda x: (-x["score"], -x["matched"], x["local_name"]))
    return out[:limit]
