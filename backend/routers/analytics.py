from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from models import AttackAttempt

router = APIRouter()


@router.get("/analytics/heatmap")
def heatmap(db: Session = Depends(get_db)):
    """
    Returns per-technique success/fail counts across ALL runs.
    Powers the Attack Coverage chart on the dashboard.
    """
    all_attempts = db.query(AttackAttempt).all()
    by_technique: dict[tuple, dict] = {}

    for a in all_attempts:
        key = (a.technique_id, a.technique_name, a.tactic)
        if key not in by_technique:
            by_technique[key] = {"success": 0, "fail": 0}
        if a.success:
            by_technique[key]["success"] += 1
        else:
            by_technique[key]["fail"] += 1

    return [
        {
            "technique_id": tid,
            "technique_name": tname,
            "tactic": tactic,
            "success_count": counts["success"],
            "fail_count": counts["fail"],
        }
        for (tid, tname, tactic), counts in sorted(by_technique.items())
    ]
