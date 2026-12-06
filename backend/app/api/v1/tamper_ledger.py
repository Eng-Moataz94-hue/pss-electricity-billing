from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db
from app.policies.rbac import AuthContext, require_permission, scoped_station_ids

router = APIRouter(prefix="/api/v1/tamper-ledger", tags=["tamper-ledger"])


@router.get("/", response_model=list[dict])
def list_ledger(skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200),
                db: Session = Depends(get_db),
                context: AuthContext = Depends(require_permission("alerts.view"))):
    scoped = scoped_station_ids(context)
    sql = ("SELECT ledger_id, station_id, entity_name, entity_id, action_type, "
           "payload_snapshot, previous_hash, current_hash, created_at "
           "FROM tamper_audit_ledger")
    params: dict = {}
    if scoped is not None:
        if not scoped:
            return []
        sql += " WHERE station_id = ANY(:ids)"
        params["ids"] = list(scoped)
    sql += " ORDER BY ledger_id DESC OFFSET :skip LIMIT :limit"
    params.update({"skip": skip, "limit": limit})
    rows = db.execute(text(sql), params).mappings().all()
    return [dict(r) for r in rows]
