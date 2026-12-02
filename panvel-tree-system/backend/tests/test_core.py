import os, sys, tempfile
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pandas as pd
from PIL import Image
from app.services.parsing import row_to_species, split_diseases
from app.services.matching import SiteProfile, rank_species
from app.services.geo import read_exif_gps, resolve_gps, haversine_m, GeoError
from app.services.canopy import analyze_canopy

CSV = os.path.join(os.path.dirname(__file__), "../../data/Tree_Suggestion_Sheet_Enriched.csv")


def load():
    df = pd.read_csv(CSV)
    return [NS(id=i + 1, **row_to_species(r)) for i, r in enumerate(df.to_dict("records"))]


def test_parsing_coverage():
    sp = load()
    assert len(sp) == 164
    assert all(s.sunlight for s in sp if s.sunlight_text not in ("", "-")), "unparsed sunlight"
    assert sum(1 for s in sp if s.ph_min is None) <= 2
    print("species:", len(sp), "| no soil tokens:", sum(1 for s in sp if not s.soil_tokens))


def test_disease_split():
    d = split_diseases("Fruit rot (Koleroga, Phytophthora), Foot rot (Ganoderma), Bud rot")
    assert d == ["Fruit rot (Koleroga, Phytophthora)", "Foot rot (Ganoderma)", "Bud rot"], d


def test_ranking():
    site = SiteProfile(ph=6.5, soil_type="Loamy", sunlight="FULL", rainfall_mm=2400, temp_c=27)
    top = rank_species(load(), site, limit=5)
    for t in top:
        print(t["score"], t["local_name"], "|", t["reason"][:110])
    assert top and top[0]["score"] >= 80


def test_gps_and_canopy():
    d = tempfile.mkdtemp()
    p = os.path.join(d, "t.jpg")
    img = Image.new("RGB", (64, 64), (30, 160, 40))
    ex = img.getexif()
    ex.get_ifd(0x8825)  # create GPS IFD
    ex[0x8825] = {1: "N", 2: (18.0, 59.0, 24.0), 3: "E", 4: (73.0, 6.0, 36.0)}
    img.save(p, exif=ex)
    g = read_exif_gps(p)
    print("exif gps:", g)
    assert g and abs(g[0] - 18.99) < 0.01 and abs(g[1] - 73.11) < 0.01
    # no-GPS photo -> rejected unless live
    q = os.path.join(d, "n.jpg"); Image.new("RGB", (64, 64), (200, 120, 40)).save(q)
    try:
        resolve_gps(q); assert False
    except GeoError:
        pass
    assert resolve_gps(q, 18.9, 73.1, True)[2] == "DEVICE"
    assert abs(haversine_m(18.99, 73.11, 18.99, 73.1102) - 21) < 3
    green = analyze_canopy(p); brown = analyze_canopy(q)
    print("green img:", green, "| brown img:", brown)
    assert green.green_fraction > 0.9 and brown.yellow_brown_fraction > 0.9


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f(); print("PASS", n)
