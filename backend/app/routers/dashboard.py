import csv, io, zipfile
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import text
from sqlalchemy.orm import Session
from .. import constants as C
from ..config import settings
from ..database import get_db
from ..security import require_roles

router = APIRouter(prefix="/dashboard", tags=["dashboard"], dependencies=[Depends(require_roles(C.OFFICER, C.ADMIN))])

WARD_STATUS = """
SELECT w.ward_no, w.name AS ward,
  COUNT(l.id) FILTER (WHERE l.status='VACANT')   AS vacant,
  COUNT(l.id) FILTER (WHERE l.status='ALLOTTED') AS allotted,
  COUNT(l.id) FILTER (WHERE EXISTS (SELECT 1 FROM trees t WHERE t.location_id=l.id AND t.deleted_at IS NULL)) AS planted
FROM wards w LEFT JOIN locations l ON l.ward_id=w.id
GROUP BY w.id ORDER BY w.ward_no"""

# trees.status always holds the LATEST inspection result; archived (soft-deleted) DEAD trees keep status DEAD.
HEALTH = """
SELECT w.ward_no, w.name AS ward,
  COUNT(t.id) FILTER (WHERE t.deleted_at IS NULL)    AS active_trees,
  COUNT(t.id) FILTER (WHERE t.status='ALIVE_HEALTHY') AS alive,
  COUNT(t.id) FILTER (WHERE t.status='DISEASED')      AS diseased,
  COUNT(t.id) FILTER (WHERE t.status='DEAD')          AS dead,
  COUNT(t.id) FILTER (WHERE t.status='PLANTED')       AS not_inspected
FROM wards w LEFT JOIN locations l ON l.ward_id=w.id LEFT JOIN trees t ON t.location_id=l.id
GROUP BY w.id ORDER BY w.ward_no"""

SPECIES = """
SELECT s.local_name AS species, COUNT(t.id) AS trees
FROM trees t JOIN tree_species s ON s.id=t.species_id
WHERE t.deleted_at IS NULL GROUP BY s.local_name ORDER BY trees DESC"""

PENDING_APPS = """
SELECT a.id AS application_id, a.user_id, a.location_id, a.ward_id, a.created_at
FROM applications a WHERE a.status='PENDING' ORDER BY a.id"""

DUE = """
SELECT t.tree_code, s.local_name AS species, w.ward_no, t.planted_on, MAX(i.created_at) AS last_inspection
FROM trees t JOIN tree_species s ON s.id=t.species_id
JOIN locations l ON l.id=t.location_id LEFT JOIN wards w ON w.id=l.ward_id
LEFT JOIN inspections i ON i.tree_id=t.id
WHERE t.deleted_at IS NULL
GROUP BY t.id, s.local_name, w.ward_no
HAVING (MAX(i.created_at) IS NULL AND t.planted_on <= CURRENT_DATE - CAST(:first AS integer))
    OR (MAX(i.created_at) IS NOT NULL AND MAX(i.created_at)::date <= CURRENT_DATE - CAST(:repeat AS integer))
ORDER BY t.planted_on"""


def _q(db: Session, sql, **p):
    return [dict(r._mapping) for r in db.execute(text(sql), p)]


def _survival(alive, diseased, dead):
    # (Living inspected / Total inspected) x 100. Uninspected (PLANTED) trees are excluded.
    # Diseased trees are living. Archived DEAD trees still count in the denominator.
    total = alive + diseased + dead
    return round((alive + diseased) / total * 100, 1) if total else None


def _health(db):
    rows = _q(db, HEALTH)
    for r in rows:
        r["survival_rate_pct"] = _survival(r["alive"], r["diseased"], r["dead"])
    keys = ("active_trees", "alive", "diseased", "dead", "not_inspected")
    tot = {k: sum(r[k] for r in rows) for k in keys}
    tot["survival_rate_pct"] = _survival(tot["alive"], tot["diseased"], tot["dead"])
    return rows, tot


def _reports(db):
    health, totals = _health(db)
    return {"ward_status": _q(db, WARD_STATUS), "tree_health_by_ward": health,
            "species_distribution": _q(db, SPECIES), "pending_applications": _q(db, PENDING_APPS),
            "due_inspections": _q(db, DUE, first=settings.inspection_first_due_days,
                                  repeat=settings.inspection_repeat_days)}, totals


@router.get("")
def dashboard(db: Session = Depends(get_db)):
    reports, totals = _reports(db)
    return {**reports, "health_totals": totals}


def _csv(rows):
    buf = io.StringIO()
    if rows:
        w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    return buf.getvalue()


@router.get("/export")
def export_all(db: Session = Depends(get_db)):
    """One click -> ZIP containing one CSV per dashboard report."""
    reports, _ = _reports(db)
    mem = io.BytesIO()
    with zipfile.ZipFile(mem, "w", zipfile.ZIP_DEFLATED) as z:
        for name, rows in reports.items():
            z.writestr(f"{name}.csv", _csv(rows))
    return Response(mem.getvalue(), media_type="application/zip",
                    headers={"Content-Disposition": "attachment; filename=panvel_dashboard_reports.zip"})


@router.get("/export/{report}")
def export_one(report: str, db: Session = Depends(get_db)):
    reports, _ = _reports(db)
    if report not in reports:
        raise HTTPException(404, f"Unknown report. Choose: {', '.join(reports)}")
    return Response(_csv(reports[report]), media_type="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={report}.csv"})
