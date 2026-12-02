"""Cleans the messy species sheet: en-dashes, narrow spaces, '(25-35°C)' inside sunlight, etc."""
import re

_DASH = re.compile(r"[\u2010-\u2015\u2212]")

_SOIL = [("sandy", r"sand"), ("loamy", r"loam"), ("clayey", r"clay"), ("silty", r"silt"),
         ("laterite", r"laterit"), ("black", r"black"), ("rocky", r"rock|gravel|ston"),
         ("alluvial", r"alluvi")]


def clean(v) -> str:
    if v is None:
        return ""
    s = str(v)
    if s.strip().lower() == "nan":
        return ""
    s = s.replace("\u202f", " ").replace("\u00a0", " ").replace(",", "")
    return _DASH.sub("-", s).strip()


def parse_range(v):
    nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", clean(v))]
    if not nums:
        return None, None
    if len(nums) == 1:
        return nums[0], nums[0]
    return min(nums[:2]), max(nums[:2])


def soil_tokens(v) -> list:
    t = clean(v).lower()
    return sorted({name for name, pat in _SOIL if re.search(pat, t)})


def parse_sunlight(v):
    t = clean(v).lower()
    if "partial to full" in t or ("partial" in t and "full" in t):
        return "BOTH"
    if "partial" in t or "shade" in t:
        return "PARTIAL"
    if "full" in t:
        return "FULL"
    return None


def split_diseases(v) -> list:
    """Split on commas that are NOT inside brackets: 'Fruit rot (Koleroga, Phytophthora), Bud rot'."""
    s = str(v or "").strip()
    if not s or s.lower() == "nan" or s == "-":
        return []
    parts = re.split(r",\s*(?![^()]*\))", s)
    return [p.strip() for p in parts if p.strip() and p.strip() != "-"]


def row_to_species(row: dict) -> dict:
    ph = parse_range(row.get("Input_SoilPH"))
    temp = parse_range(row.get("Input_TemperatureRange"))
    rain = parse_range(row.get("Input_Rainfall (mm)"))
    return dict(
        tree_cd=int(row["TreeCd"]) if clean(row.get("TreeCd")) else None,
        local_name=clean(row.get("LocalName")) or "Unknown",
        scientific_name=clean(row.get("ScientificName")),
        tree_type=clean(row.get("TreeType")),
        soil_text=clean(row.get("Input_SoilType")),
        soil_tokens=soil_tokens(row.get("Input_SoilType")),
        water_need=clean(row.get("Input_WaterCondition")),
        weather=clean(row.get("Input_Weather")),
        sunlight_text=clean(row.get("Input_Sunlight")),
        sunlight=parse_sunlight(row.get("Input_Sunlight")),
        ph_min=ph[0], ph_max=ph[1], temp_min=temp[0], temp_max=temp[1],
        rain_min=rain[0], rain_max=rain[1],
        suitability=str(row.get("Output_Suitability") or "").strip(),
        planting_suggestion=str(row.get("Output_PlantingSuggestion") or "").strip(),
        growth_notes=str(row.get("Output_GrowthNotes") or "").strip(),
        fertilizers=str(row.get("Required_Fertilizers") or "").strip(),
    )
