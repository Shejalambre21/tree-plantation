"""Usage (from backend/):  python -m scripts.import_data --species ../data/Tree_Suggestion_Sheet_Enriched.csv \
                              --wards ../data/Ward_Master.xlsx [--kml-dir ../data/kml]
Idempotent: re-running updates species and wards in place."""
import argparse, os, xml.etree.ElementTree as ET
import pandas as pd, requests
from shapely.geometry import Polygon, MultiPolygon
from geoalchemy2.shape import from_shape
from sqlalchemy import text
from app.database import SessionLocal, engine, Base
from app import models as m
from app.services.parsing import row_to_species, split_diseases


def _coords(el):
    pts = []
    for tok in (el.text or "").split():
        p = tok.split(",")
        if len(p) >= 2:
            pts.append((float(p[0]), float(p[1])))          # KML order = lon,lat
    return pts


def kml_to_multipolygon(xml_bytes):
    root = ET.fromstring(xml_bytes)
    polys = []
    for pg in (e for e in root.iter() if e.tag.endswith("Polygon")):
        outer, inners = None, []
        for b in pg:
            ring = next((e for e in b.iter() if e.tag.endswith("coordinates")), None)
            if ring is None:
                continue
            if b.tag.endswith("outerBoundaryIs"):
                outer = _coords(ring)
            elif b.tag.endswith("innerBoundaryIs"):
                inners.append(_coords(ring))
        if outer and len(outer) >= 4:
            poly = Polygon(outer, [i for i in inners if len(i) >= 4])
            polys.append(poly if poly.is_valid else poly.buffer(0))
    if not polys:
        raise ValueError("No polygons found in KML")
    flat = [g for p in polys for g in (p.geoms if p.geom_type == "MultiPolygon" else [p])]
    return MultiPolygon(flat)


def fetch_kml(url, ward_no, kml_dir):
    cache = os.path.join(kml_dir, f"ward_{ward_no}.kml") if kml_dir else None
    if cache and os.path.exists(cache):
        return open(cache, "rb").read()
    r = requests.get(url.replace("/action/../", "/"), timeout=60)
    r.raise_for_status()
    if cache:
        os.makedirs(kml_dir, exist_ok=True); open(cache, "wb").write(r.content)
    return r.content


def import_species(db, path):
    df = pd.read_csv(path)
    for rec in df.to_dict("records"):
        d = row_to_species(rec)
        if d["local_name"].lower() == "unidentified":
            continue
        sp = db.query(m.TreeSpecies).filter_by(tree_cd=d["tree_cd"]).first() or m.TreeSpecies()
        for k, v in d.items():
            setattr(sp, k, v)
        if sp.id is None:
            db.add(sp); db.flush()
        existing = {x.name for x in sp.diseases}
        for name in split_diseases(rec.get("Possible_Diseases")):
            if name not in existing:
                sp.diseases.append(m.TreeDisease(name=name, cure=None))   # sheet has no per-disease cure
    db.commit()


def import_wards(db, path, kml_dir):
    for r in pd.read_excel(path).to_dict("records"):
        w = db.get(m.Ward, int(r["ward_id"])) or m.Ward(id=int(r["ward_id"]))
        w.ward_no, w.name, w.kml_url = int(r["ward_no"]), str(r["ward_name_eng"]), str(r["kml_file_url"])
        try:
            w.geom = from_shape(kml_to_multipolygon(fetch_kml(w.kml_url, w.ward_no, kml_dir)), srid=4326)
        except Exception as e:
            print(f"  ! ward {w.ward_no}: KML not loaded ({e}). Download it manually into --kml-dir as ward_{w.ward_no}.kml")
        db.add(w)
    db.commit()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--species"); ap.add_argument("--wards"); ap.add_argument("--kml-dir", default="../data/kml")
    a = ap.parse_args()
    with engine.begin() as c:
        c.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if a.species: import_species(db, a.species); print("species imported")
        if a.wards: import_wards(db, a.wards, a.kml_dir); print("wards imported")
