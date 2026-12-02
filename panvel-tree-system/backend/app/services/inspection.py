from difflib import SequenceMatcher
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session
from geoalchemy2.shape import to_shape
from .. import constants as C
from ..models import Inspection, Tree, TreeDisease, AuditLog, Location
from .canopy import analyze_canopy
from .health import get_disease_service, classify, DetectionError
from .advice import generate_advice, AdviceError


def lookup_cure(db: Session, species_id: int, detected: str):
    """Match the detected disease name against tree_diseases (this species first, then any)."""
    d = detected.lower()
    rows = db.scalars(select(TreeDisease).order_by(
        (TreeDisease.species_id != species_id))).all()
    best, best_r = None, 0.0
    for row in rows:
        n = row.name.lower()
        r = 1.0 if (d in n or n.split(" (")[0] in d) else SequenceMatcher(None, d, n).ratio()
        if r > best_r:
            best, best_r = row, r
    return best if best and best_r >= 0.7 else None


def run_pipeline(db: Session, insp: Inspection, tree: Tree):
    """Fills an inspection. Third-party failures are stored in insp.error so the UI can show a
    friendly message + Retry button; they never lose the photo or crash the request."""
    errors = []
    canopy = analyze_canopy(insp.photo_path)
    insp.green_fraction, insp.yellow_brown_fraction = canopy.green_fraction, canopy.yellow_brown_fraction

    detection = None
    try:
        detection = get_disease_service().detect(insp.photo_path)
    except DetectionError as e:
        errors.append(f"disease_api: {e}")

    insp.status = classify(canopy, detection)
    if detection and detection.name:
        insp.disease_name, insp.confidence = detection.name, detection.score
        row = lookup_cure(db, tree.species_id, detection.name)
        insp.cure = row.cure if row and row.cure else None

    if insp.status == C.DISEASED:
        insp.fertilizers = tree.species.fertilizers or None   # from Tree_Suggestion_Sheet, no API needed

    if insp.status == C.DISEASED and insp.disease_name:
        loc = db.get(Location, tree.location_id)
        pt = to_shape(tree.geom)
        ctx = f"Panvel ward {loc.ward_id}, lat {pt.y:.5f}, lon {pt.x:.5f}, soil {loc.soil_type}, pH {loc.soil_ph}"
        try:
            insp.advice = generate_advice(insp.disease_name, tree.species.local_name, ctx)
        except AdviceError as e:
            errors.append(f"advice_api: {e}")
    insp.error = "; ".join(errors) or None


def archive_dead_tree(db: Session, tree: Tree, user_id: int, inspection_id: int):
    """Soft delete: keep the row + history, drop it from active counts/map, free the spot."""
    tree.status = C.DEAD
    tree.deleted_at = datetime.now(timezone.utc)
    db.add(AuditLog(entity="tree", entity_id=tree.id, action="ARCHIVED_DEAD",
                    detail={"inspection_id": inspection_id, "tree_code": tree.tree_code}, user_id=user_id))
