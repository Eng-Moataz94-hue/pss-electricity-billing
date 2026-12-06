from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db
from app.policies.rbac import AuthContext, require_permission
from app.schemas.receipt_book import ReceiptBookCreate, ReceiptBookOut
from app.services.receipt_book_service import ReceiptBookService

router = APIRouter(prefix="/api/v1/receipt-books", tags=["receipt-books"])


@router.get("/", response_model=list[ReceiptBookOut])
def list_books(skip: int = 0, limit: int = Query(default=50, le=200),
               station_id: UUID | None = None, db: Session = Depends(get_db),
               context: AuthContext = Depends(require_permission("payments.view"))):
    items, _ = ReceiptBookService(db).list(skip, limit, station_id, context)
    return items


@router.post("/", response_model=ReceiptBookOut, status_code=201)
def create_book(payload: ReceiptBookCreate, db: Session = Depends(get_db),
                context: AuthContext = Depends(require_permission("payments.record"))):
    return ReceiptBookService(db).create(payload, context)
