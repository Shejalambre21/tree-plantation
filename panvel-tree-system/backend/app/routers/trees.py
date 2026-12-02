import os
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from shapely.geometry import Point
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from geoalchemy2.shape import to_shape, from_shape
from .. import constants as C
from ..config import settings
from ..database import get_db
from ..models import Tree, Plantation, PlannedTree, Location, Inspection, tree_code_seq, User
from ..security import current_user
from ..services.files import save_upload
from ..services.geo import GeoError, resolve_gps, check_distance
from ..services.inspection import run_pipeline, archive_dead_tree
from ..services.advice import DISCLAIMER

router = APIRouter(tags=["trees"])


def _gps_or_422(path, lat, lon, live, ref_pt, max_m):
    try:
        la, lo, src = resolve_gps(path, lat, lon, live)
        d = check_distance(la, lo, ref_pt.y, ref_pt.x, max_m)
        return la, lo, src, d
    except GeoError as e:
        os.remove(path)
        raise HTTPException(422, str(e))


@router.post("/trees/register", status_code=201)
def register_tree(plantation_id: int = Form(...), species_id: int = Form(...),
                  planting_date: date | None = Form(None),
                  lat: float | None = Form(None), lon: float | None = Form(None),
                  captured_live: bool = Form(False), photo: UploadFile = File(...),
                  db: Session = Depends(get_db), u: User = Depends(current_user)):
    plan = db.get(Plantation, plantation_id)
    if not plan or plan.user_id != u.id:
        raise HTTPException(404, "Plantation not found")
    planned = db.scalar(select(PlannedTree.count).where(
        PlannedTree.plantation_id == plan.id, PlannedTree.species_id == species_id))
    if not planned:
        raise HTTPException(422, "Species is not in your selection")
    active = db.scalar(select(func.count(Tree.id)).where(
        Tree.plantation_id == plan.id, Tree.species_id == species_id, Tree.deleted_at.is_(None)))
    if active >= planned:
        raise HTTPException(409, f"All {planned} planned trees of this species are already registered")
    try:
        path = save_upload(photo, "trees")
    except GeoError as e:
        raise HTTPException(422, str(e))
    loc = db.get(Location, plan.location_id)
    la, lo, src, dist = _gps_or_422(path, lat, lon, captured_live, to_shape(loc.geom), settings.max_distance_m)
    n = db.scalar(select(tree_code_seq.next_value()))
    t = Tree(tree_code=f"{settings.tree_code_prefix}{n:06d}", species_id=species_id, plantation_id=plan.id,
             location_id=loc.id, owner_id=u.id, geom=from_shape(Point(lo, la), srid=4326),
             planted_on=planting_date or date.today(), photo_path=path, status=C.PLANTED)
    db.add(t); db.commit()
    return {"tree_id": t.id, "tree_code": t.tree_code, "gps_source": src, "distance_m": round(dist, 1)}


def _inspection_out(i: Inspection):
    return {"id": i.id, "tree_id": i.tree_id, "source": i.source, "status": i.status,
            "disease_name": i.disease_name, "confidence": i.confidence, "cure": i.cure, "fertilizers": i.fertilizers,
            "advice": i.advice, "disclaimer": DISCLAIMER if i.advice else None,
            "green_fraction": i.green_fraction, "yellow_brown_fraction": i.yellow_brown_fraction,
            "created_at": i.created_at, "can_retry": bool(i.error),
            "friendly_error": ("We couldn't reach the plant-health service right now. Please try again."
                               if i.error else None)}


def _get_tree(db, tree_id, u):
    t = db.get(Tree, tree_id)
    if not t or (u.role == C.CITIZEN and t.owner_id != u.id):
        raise HTTPException(404, "Tree not found")
    return t


def _finish(db, t, insp, u):
    if t.deleted_at is None:
        t.status = insp.status
        if insp.status == C.DEAD:
            archive_dead_tree(db, t, u.id, insp.id)
    db.commit()


@router.post("/trees/{tree_id}/inspections", status_code=201)
def inspect(tree_id: int, source: str = Form("GROUND"),
            lat: float | None = Form(None), lon: float | None = Form(None),
            captured_live: bool = Form(False), photo: UploadFile = File(...),
            db: Session = Depends(get_db), u: User = Depends(current_user)):
    t = _get_tree(db, tree_id, u)
    if t.deleted_at:
        raise HTTPException(409, "Tree is archived")
    if source not in ("GROUND", "DRONE"):
        raise HTTPException(422, "source must be GROUND or DRONE")
    try:
        path = save_upload(photo, "inspections")
    except GeoError as e:
        raise HTTPException(422, str(e))
    limit = settings.drone_max_distance_m if source == "DRONE" else settings.max_distance_m
    la, lo, _, _ = _gps_or_422(path, lat, lon, captured_live, to_shape(t.geom), limit)
    insp = Inspection(tree_id=t.id, inspector_id=u.id, source=source, photo_path=path,
                      geom=from_shape(Point(lo, la), srid=4326))
    db.add(insp); db.flush()
    run_pipeline(db, insp, t)
    _finish(db, t, insp, u)
    return _inspection_out(insp)


@router.post("/inspections/{iid}/retry")
def retry(iid: int, db: Session = Depends(get_db), u: User = Depends(current_user)):
    insp = db.get(Inspection, iid)
    if not insp:
        raise HTTPException(404, "Inspection not found")
    t = _get_tree(db, insp.tree_id, u)
    if not insp.error:
        raise HTTPException(409, "Nothing to retry")
    run_pipeline(db, insp, t)       # only re-fills the inspection that failed; older ones untouched
    _finish(db, t, insp, u)
    return _inspection_out(insp)


@router.get("/trees/{tree_id}/inspections")
def history(tree_id: int, db: Session = Depends(get_db), u: User = Depends(current_user)):
    _get_tree(db, tree_id, u)
    rows = db.scalars(select(Inspection).where(Inspection.tree_id == tree_id).order_by(Inspection.id.desc()))
    return [_inspection_out(i) for i in rows]


@router.get("/trees")
def list_trees(ward_id: int | None = None, status: str | None = None, include_archived: bool = False,
               db: Session = Depends(get_db), u: User = Depends(current_user)):
    q = select(Tree, Location.ward_id).join(Location, Location.id == Tree.location_id)
    if u.role == C.CITIZEN:
        q = q.where(Tree.owner_id == u.id)
    if not include_archived:
        q = q.where(Tree.deleted_at.is_(None))
    if ward_id:
        q = q.where(Location.ward_id == ward_id)
    if status:
        q = q.where(Tree.status == status)
    out = []
    for t, w in db.execute(q.order_by(Tree.id)):
        p = to_shape(t.geom)
        out.append({"id": t.id, "tree_code": t.tree_code, "species": t.species.local_name, "ward_id": w,
                    "status": t.status, "planted_on": t.planted_on, "lat": p.y, "lon": p.x})
    return out


@router.get("/trees/geojson")
def trees_geojson(ward_id: int | None = None, db: Session = Depends(get_db), u: User = Depends(current_user)):
    """Active trees only (archived DEAD trees are excluded from the map)."""
    rows = list_trees(ward_id=ward_id, db=db, u=u)
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [r["lon"], r["lat"]]},
         "properties": {k: r[k] for k in ("id", "tree_code", "species", "status", "ward_id")}} for r in rows]}
