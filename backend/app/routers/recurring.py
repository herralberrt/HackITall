from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.models.models import RecurringPayment, Transaction, CategoryType, User
from app.services.auth_service import get_current_user

router = APIRouter()


class RecurringCreate(BaseModel):
    description: str
    amount: float
    category: Optional[CategoryType] = CategoryType.utilities
    day_of_month: int = 1


class RecurringOut(BaseModel):
    id: int
    description: str
    amount: float
    category: str
    day_of_month: int
    is_active: bool
    last_processed: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


@router.get("/", response_model=list[RecurringOut])
def list_recurring(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(RecurringPayment)
        .filter(RecurringPayment.user_id == current_user.id)
        .order_by(RecurringPayment.day_of_month)
        .all()
    )


@router.post("/", response_model=RecurringOut)
def create_recurring(
    data: RecurringCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not 1 <= data.day_of_month <= 28:
        raise HTTPException(status_code=400, detail="day_of_month must be between 1 and 28")

    rp = RecurringPayment(
        user_id=current_user.id,
        description=data.description,
        amount=data.amount,
        category=data.category,
        day_of_month=data.day_of_month,
        is_active=True,
    )
    db.add(rp)
    db.commit()
    db.refresh(rp)
    return rp


@router.patch("/{rp_id}/toggle", response_model=RecurringOut)
def toggle_recurring(
    rp_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rp = db.query(RecurringPayment).filter(
        RecurringPayment.id == rp_id,
        RecurringPayment.user_id == current_user.id,
    ).first()
    if not rp:
        raise HTTPException(status_code=404, detail="Recurring payment not found")
    rp.is_active = not rp.is_active
    db.commit()
    db.refresh(rp)
    return rp


@router.delete("/{rp_id}")
def delete_recurring(
    rp_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rp = db.query(RecurringPayment).filter(
        RecurringPayment.id == rp_id,
        RecurringPayment.user_id == current_user.id,
    ).first()
    if not rp:
        raise HTTPException(status_code=404, detail="Recurring payment not found")
    db.delete(rp)
    db.commit()
    return {"status": "deleted"}


@router.post("/process")
def process_due_recurring(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Auto-generate transactions for any active recurring payments due this month.
    Should be called on login / dashboard load. Idempotent — won't create duplicates.
    """
    now = datetime.now(timezone.utc)
    today = now.date()
    created = []

    due_payments = db.query(RecurringPayment).filter(
        RecurringPayment.user_id == current_user.id,
        RecurringPayment.is_active == True,
        RecurringPayment.day_of_month <= today.day,
    ).all()

    for rp in due_payments:
        # Check if already processed this month
        if rp.last_processed:
            lp = rp.last_processed
            if lp.year == today.year and lp.month == today.month:
                continue  # already done this month

        # Create the transaction
        tx_date = datetime(today.year, today.month, rp.day_of_month,
                           8, 0, 0, tzinfo=timezone.utc)
        tx = Transaction(
            user_id=current_user.id,
            amount=rp.amount,
            description=rp.description,
            category=rp.category,
            date=tx_date,
            is_planned=True,
            is_pending=False,
            bundled_savings=0.0,
        )
        db.add(tx)
        rp.last_processed = now
        created.append(rp.description)

    db.commit()
    return {"processed": len(created), "items": created}
