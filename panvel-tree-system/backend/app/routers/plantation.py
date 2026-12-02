from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from .. import constants as C
from ..config import settings
from ..database import get_db
from ..models import Location, TreeSpecies, Plantation, PlannedTree, Tree, User
from ..security import current_user
from ..services.matching import SiteProfile, rank_species

router = APIRouter(tags=["plantation"])


def _own_location(db, loc_id, u):
    loc = db.get(Location, loc_id)
    if not loc:
        raise HTTPException(404, "Location not found")
    if u.role == C.CITIZEN and loc.allotted_to != u.id:
        raise HTTPException(403, "This location is not allotted to you")
    return loc


@router.get("/locations/{loc_id}/suggestions")
def suggestions(loc_id: int, tree_type: str | None = None, limit: int = 20, min_score: float = 40,
                db: Session = Depends(get_db), u: User = Depends(current_user)):
    loc = _own_location(db, loc_id, u)
    site = SiteProfile(ph=loc.soil_ph, soil_type=loc.soil_type, sunlight=loc.sunlight,
                       rainfall_mm=loc.rainfall_mm or settings.default_rainfall_mm,
                       temp_c=settings.default_temp_c)
    ranked = rank_species(db.scalars(select(TreeSpecies)).all(), site, tree_type, limit, min_score)
    return {"site": site.__dict__, "capacity": loc.capacity, "suggestions": ranked}


@router.get("/species/{sid}")
def species_detail(sid: int, db: Session = Depends(get_db), _=Depends(current_user)):
    s = db.get(TreeSpecies, sid)
    if not s:
        raise HTTPException(404, "Species not found")
    return {"id": s.id, "local_name": s.local_name, "scientific_name": s.scientific_name,
            "soil_type": s.soil_text, "sunlight": s.sunlight_text, "water_need": s.water_need,
            "ph_range": [s.ph_min, s.ph_max], "planting_suggestion": s.planting_suggestion,
            "growth_notes": s.growth_notes, "fertilizers": s.fertilizers,
            "diseases": [{"name": d.name, "cure": d.cure or "Cure not yet recorded - see fertilizer/prevention notes"}
                         for d in s.diseases]}


class Pick(BaseModel):
    species_id: int
    count: int = Field(gt=0)


class SelectIn(BaseModel):
    location_id: int
    items: list[Pick] = Field(min_length=1)


@router.post("/plantations", status_code=201)
def select_trees(b: SelectIn, db: Session = Depends(get_db), u: User = Depends(current_user)):
    loc = _own_location(db, b.location_id, u)
    if len({i.species_id for i in b.items}) != len(b.items):
        raise HTTPException(422, "Duplicate species in selection")
    total = sum(i.count for i in b.items)
    if total > loc.capacity:
        raise HTTPException(422, f"Selected {total} trees but location capacity is {loc.capacity}")
    for i in b.items:
        if not db.get(TreeSpecies, i.species_id):
            raise HTTPException(422, f"Unknown species {i.species_id}")
    if db.scalar(select(Plantation).where(Plantation.location_id == loc.id)):
        raise HTTPException(409, "A plantation plan already exists for this location")
    p = Plantation(user_id=u.id, location_id=loc.id,
                   planned=[PlannedTree(species_id=i.species_id, count=i.count) for i in b.items])
    db.add(p); db.commit()
    return {"plantation_id": p.id, "total_trees": total}


@router.get("/plantations/mine")
def my_plantations(db: Session = Depends(get_db), u: User = Depends(current_user)):
    """Plans with how many trees of each species are already registered (active only)."""
    out = []
    for p in db.scalars(select(Plantation).where(Plantation.user_id == u.id)):
        items = []
        for pt in p.planned:
            sp = db.get(TreeSpecies, pt.species_id)
            done = db.scalar(select(func.count(Tree.id)).where(
                Tree.plantation_id == p.id, Tree.species_id == pt.species_id, Tree.deleted_at.is_(None)))
            items.append({"species_id": pt.species_id, "local_name": sp.local_name, "count": pt.count, "registered": done})
        out.append({"id": p.id, "location_id": p.location_id, "planned": items})
    return out
