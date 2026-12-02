from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from shapely.geometry import Point, mapping
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from geoalchemy2.shape import to_shape, from_shape
from .. import constants as C
from ..database import get_db
from ..models import Ward, Location, Application, Notification, User
from ..security import current_user, require_roles

router = APIRouter(tags=["locations"])
officer = require_roles(C.OFFICER, C.ADMIN)


def loc_out(l: Location):
    p = to_shape(l.geom)
    return {"id": l.id, "name": l.name, "ward_id": l.ward_id, "lat": p.y, "lon": p.x,
            "capacity": l.capacity, "soil_ph": l.soil_ph, "soil_type": l.soil_type,
            "sunlight": l.sunlight, "status": l.status}


@router.get("/wards/geojson")
def wards_geojson(db: Session = Depends(get_db)):
    feats = [{"type": "Feature", "properties": {"ward_id": w.id, "ward_no": w.ward_no, "name": w.name},
              "geometry": mapping(to_shape(w.geom))} for w in db.scalars(select(Ward)) if w.geom is not None]
    return {"type": "FeatureCollection", "features": feats}


class LocationIn(BaseModel):
    name: str
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    capacity: int = Field(gt=0, le=10000)
    soil_ph: float = Field(ge=0, le=14)
    soil_type: str
    sunlight: str = Field(pattern="^(FULL|PARTIAL)$")
    rainfall_mm: float | None = None


@router.post("/locations", status_code=201)
def create_location(b: LocationIn, db: Session = Depends(get_db), _=Depends(officer)):
    pt = func.ST_SetSRID(func.ST_MakePoint(b.lon, b.lat), 4326)
    ward = db.scalar(select(Ward).where(func.ST_Contains(Ward.geom, pt)))
    if not ward:
        raise HTTPException(422, "Point is outside all Panvel ward boundaries")
    l = Location(name=b.name, ward_id=ward.id, geom=from_shape(Point(b.lon, b.lat), srid=4326),
                 capacity=b.capacity, soil_ph=b.soil_ph, soil_type=b.soil_type,
                 sunlight=b.sunlight, rainfall_mm=b.rainfall_mm)
    db.add(l); db.commit()
    return loc_out(l)


@router.get("/locations/vacant")
def vacant(ward_id: int | None = None, db: Session = Depends(get_db), _=Depends(current_user)):
    q = select(Location).where(Location.status == C.VACANT)
    if ward_id:
        q = q.where(Location.ward_id == ward_id)
    return [loc_out(l) for l in db.scalars(q.order_by(Location.id))]


@router.get("/locations/mine")
def my_locations(db: Session = Depends(get_db), u: User = Depends(current_user)):
    return [loc_out(l) for l in db.scalars(select(Location).where(Location.allotted_to == u.id))]


# ---------- applications ----------
class ApplyIn(BaseModel):
    location_id: int | None = None
    ward_id: int | None = None
    note: str | None = None


@router.post("/applications", status_code=201)
def apply(b: ApplyIn, db: Session = Depends(get_db), u: User = Depends(current_user)):
    if not b.location_id and not b.ward_id:
        raise HTTPException(422, "Choose a vacant location, or a ward for the system to assign")
    if b.location_id:
        loc = db.get(Location, b.location_id)
        if not loc or loc.status != C.VACANT:
            raise HTTPException(409, "Location is not vacant")
    a = Application(user_id=u.id, location_id=b.location_id, ward_id=b.ward_id, note=b.note)
    db.add(a); db.commit()
    return {"id": a.id, "status": a.status}


@router.get("/applications/mine")
def my_apps(db: Session = Depends(get_db), u: User = Depends(current_user)):
    rows = db.scalars(select(Application).where(Application.user_id == u.id).order_by(Application.id.desc()))
    return [{"id": a.id, "location_id": a.location_id, "ward_id": a.ward_id, "status": a.status,
             "created_at": a.created_at} for a in rows]


@router.get("/applications")
def list_apps(status: str = C.PENDING, db: Session = Depends(get_db), _=Depends(officer)):
    rows = db.scalars(select(Application).where(Application.status == status).order_by(Application.id))
    return [{"id": a.id, "user_id": a.user_id, "location_id": a.location_id,
             "ward_id": a.ward_id, "note": a.note, "created_at": a.created_at} for a in rows]


@router.post("/applications/{app_id}/approve")
def approve(app_id: int, db: Session = Depends(get_db), o: User = Depends(officer)):
    try:
        a = db.scalar(select(Application).where(Application.id == app_id).with_for_update())
        if not a or a.status != C.PENDING:
            raise HTTPException(404, "Pending application not found")
        q = select(Location).where(Location.status == C.VACANT)
        q = q.where(Location.id == a.location_id) if a.location_id else q.where(Location.ward_id == a.ward_id)
        loc = db.scalar(q.order_by(Location.id).limit(1).with_for_update(skip_locked=True))   # row lock
        if not loc:
            raise HTTPException(409, "Location already allotted / none vacant")
        loc.status, loc.allotted_to = C.ALLOTTED, a.user_id
        a.location_id, a.status, a.decided_at = loc.id, C.APPROVED, datetime.now(timezone.utc)
        db.add(Notification(user_id=a.user_id, message=f"Your application #{a.id} was approved: {loc.name}"))
        db.commit()                                   # unique partial index is the last line of defence
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Location already allotted")
    return {"application_id": a.id, "location_id": loc.id, "status": a.status}


@router.post("/applications/{app_id}/reject")
def reject(app_id: int, db: Session = Depends(get_db), o: User = Depends(officer)):
    a = db.get(Application, app_id)
    if not a or a.status != C.PENDING:
        raise HTTPException(404, "Pending application not found")
    a.status, a.decided_at = C.REJECTED, datetime.now(timezone.utc)
    db.add(Notification(user_id=a.user_id, message=f"Your application #{a.id} was rejected"))
    db.commit()
    return {"status": a.status}


@router.get("/notifications")
def notifications(db: Session = Depends(get_db), u: User = Depends(current_user)):
    rows = db.scalars(select(Notification).where(Notification.user_id == u.id).order_by(Notification.id.desc()))
    return [{"id": n.id, "message": n.message, "is_read": n.is_read, "created_at": n.created_at} for n in rows]


@router.post("/notifications/{nid}/read")
def read_notification(nid: int, db: Session = Depends(get_db), u: User = Depends(current_user)):
    n = db.get(Notification, nid)
    if not n or n.user_id != u.id:
        raise HTTPException(404, "Not found")
    n.is_read = True; db.commit()
    return {"ok": True}
