import os
import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import CampaignRun, AttackAttempt

router = APIRouter()

ATTACK_ENGINE_URL = os.environ.get("ATTACK_ENGINE_URL", "http://attack-engine:8001")


def compute_severity(attempts: int, time_ms: int, success: bool) -> tuple[int, str]:
    """
    Returns (score, label) where score is 0-100 and represents how easily
    the attack succeeded. High score = severe finding (easy to exploit).
    From the defender's perspective: high ease = high risk.
    """
    if not success:
        return 0, "Resistant"
    if attempts == 1 and time_ms < 1000:
        return 95, "Critical"
    elif attempts <= 3 and time_ms < 3000:
        return 75, "High"
    elif attempts <= 8 and time_ms < 8000:
        return 50, "Medium"
    else:
        return 25, "Low"


@router.get("/runs")
def list_runs(db: Session = Depends(get_db)):
    runs = db.query(CampaignRun).order_by(CampaignRun.started_at.desc()).all()
    result = []
    for run in runs:
        attempts = db.query(AttackAttempt).filter(AttackAttempt.run_id == run.id).all()
        result.append({
            "id": str(run.id),
            "started_at": run.started_at.isoformat() if run.started_at else None,
            "finished_at": run.finished_at.isoformat() if run.finished_at else None,
            "target_url": run.target_url,
            "status": run.status,
            "technique_count": len(attempts),
            "success_count": sum(1 for a in attempts if a.success),
        })
    return result


@router.get("/runs/{run_id}")
def get_run(run_id: str, db: Session = Depends(get_db)):
    run = db.query(CampaignRun).filter(CampaignRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    attempts = db.query(AttackAttempt).filter(AttackAttempt.run_id == run.id).all()
    attempts_data = []
    for a in attempts:
        score, label = compute_severity(
            a.attempts_count or 1, a.time_taken_ms or 9999, bool(a.success)
        )
        attempts_data.append({
            "id": str(a.id),
            "technique_id": a.technique_id,
            "technique_name": a.technique_name,
            "tactic": a.tactic,
            "target_endpoint": a.target_endpoint,
            "payload_summary": a.payload_summary,
            "attempts_count": a.attempts_count,
            "success": a.success,
            "time_taken_ms": a.time_taken_ms,
            "response_signal": a.response_signal,
            "severity_score": score,
            "severity_label": label,
        })

    total_ms = sum(a.get("time_taken_ms") or 0 for a in attempts_data)

    return {
        "id": str(run.id),
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "finished_at": run.finished_at.isoformat() if run.finished_at else None,
        "target_url": run.target_url,
        "status": run.status,
        "attempts": attempts_data,
        "total_duration_ms": total_ms,
    }


@router.post("/runs/trigger")
async def trigger_run():
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(f"{ATTACK_ENGINE_URL}/trigger")
            resp.raise_for_status()
            return {"status": "triggered"}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Could not reach attack engine: {e}")
