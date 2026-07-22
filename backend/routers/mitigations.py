from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from models import AttckMitigation, TechniqueMitigationMap

router = APIRouter()


@router.get("/mitigations/{technique_id}")
def get_mitigations(technique_id: str, db: Session = Depends(get_db)):
    """
    Returns MITRE ATT&CK M-series mitigations mapped to a technique.
    Data comes from the STIX bundle loaded by load_attck_data.py.
    Returns empty list (not 404) if technique has no mitigations or
    the STIX data hasn't been loaded yet.
    """
    maps = (
        db.query(TechniqueMitigationMap)
        .filter(TechniqueMitigationMap.technique_id == technique_id)
        .all()
    )
    if not maps:
        return []

    mitigation_ids = [m.mitigation_id for m in maps]
    mitigations = (
        db.query(AttckMitigation)
        .filter(AttckMitigation.mitigation_id.in_(mitigation_ids))
        .all()
    )

    return [
        {
            "mitigation_id": m.mitigation_id,
            "name": m.name,
            "description": (m.description or "")[:500],
        }
        for m in mitigations
    ]
